# 🏭 Documentação Completa do Projeto: AssemblyLine

Bem-vindo à documentação oficial do projeto **AssemblyLine**. Este documento foi elaborado para que qualquer pessoa, mesmo sem conhecimento prévio do projeto, entenda como o sistema funciona desde as suas fundações até a sua execução.

---

## 1. Visão Geral do Projeto
O **AssemblyLine** é um sistema de integração industrial concebido para ligar uma linha de montagem física ou simulada (controlada por um **CLP Siemens** - Controlador Lógico Programável) a aplicações modernas (Web/Mobile).

O sistema é dividido em dois grandes componentes que funcionam em conjunto (Monorepo):
1. **`plc_worker` (Backend Industrial):** Um serviço (worker) que comunica diretamente com o CLP via protocolo de rede usando a biblioteca Snap7. Ele lê os sensores, escreve comandos nos atuadores, grava um histórico numa base de dados SQLite e partilha dados em tempo real.
2. **`backend_api` (Backend Web):** Uma API moderna feita em **FastAPI** que serve como ponte entre os utilizadores (Navegadores, Dashboards) e a fábrica. Ela disponibiliza rotas HTTP (REST) para envio de comandos e WebSockets para o consumo de dados em tempo real.

**Middleware de Comunicação:** Os dois componentes nunca se "falam" diretamente. Eles usam o **Redis**, um sistema em memória, para trocar mensagens através do padrão **Pub/Sub** (Publish/Subscribe).

---

## 2. Arquitetura das Classes e Seus Métodos (`plc_worker`)

O worker foi construído seguindo princípios de arquitetura limpa, separando a lógica de negócio dos detalhes técnicos de comunicação.

### 2.1 Modelo de Dados (`Tag`)
Representa uma variável do CLP (Sensor, Atuador, Contador).
- **Propriedades:** 
  - `nome` (str): Nome identificável (ex: 'Act_Bases_Start').
  - `tipo` (str): Tipo de dado ('bool' ou 'dint').
  - `area` (int): Área de memória no CLP (ex: 129 para Entradas/Saídas físicas).
  - `byte` (int), `bit` (int): Posição exata do bit (para booleanos).
  - `endereco` (int), `tamanho` (int): Posição e tamanho (para inteiros DInt).

### 2.2 `Snap7PlcClient` (O Comunicador Físico)
Classe responsável por falar a linguagem do CLP Siemens usando a biblioteca `snap7`. Implementa a interface `IPlcClient`.
- **Atributos:** `ip`, `rack`, `slot`, `client` (instância do snap7), `_lock` (Exclusão Mútua para Threads).
- **Métodos:**
  - `connect() -> bool`: Tenta conectar ao CLP físico. Retorna `True` se sucesso, `False` caso falhe.
  - `disconnect() -> None`: Encerra a conexão com o CLP.
  - `is_connected() -> bool`: Retorna o estado atual da conexão.
  - `read_tag(tag: Tag) -> Optional[Any]`: Recebe um objeto `Tag`, lê diretamente da memória do CLP usando o endereço especificado e retorna o valor (Booleano ou Inteiro). Retorna `None` em caso de erro.
  - `write_tag(tag: Tag, value: Any) -> bool`: Recebe um objeto `Tag` e um novo valor. Altera fisicamente a memória no CLP. Retorna `True` se a escrita foi bem sucedida.

### 2.3 `RedisAdapter` (O Mensageiro)
Classe responsável por conectar e gerenciar o Pub/Sub do Redis.
- **Métodos principais:**
  - `publish_data(channel: str, data: dict) -> bool`: Publica um dicionário de dados (ex: leituras de sensores) num canal do Redis.
  - `subscribe_to_commands(channel: str, callback: Callable)`: Inscreve o worker num canal para ouvir comandos da Web. Quando uma mensagem chega, executa a função `callback` passando os dados recebidos. (O Redis executa isto numa *Thread* separada em background).

### 2.4 `SQLiteRepository` (O Historiador)
Guarda os dados temporalmente em disco de forma persistente.
- **Responsabilidade:** Inserir os dados processados na base de dados (ex: `dados_plc.db`) em tabelas como `ultimos_valores` ou tabelas de histórico.

### 2.5 `DataCollectorService` (O Maestro da Leitura)
Serviço principal que orquestra a leitura periódica dos dados da máquina.
- **Construtor:** Recebe dependências injetadas (`plc_client`, `repository`, `broker`, `tags`).
- **Métodos:**
  - `start(interval: float)`: Inicia um loop contínuo (geralmente na *Main Thread*) de recolha de dados a cada `interval` segundos.
  - `_run_collection_cycle() -> int`: Executa um ciclo de leitura de todas as tags, guarda as alterações no `SQLiteRepository` e empacota os valores para enviar ao Redis via `broker.publish_data`. Retorna a quantidade de tags lidas e salvas.

### 2.6 `CommandListener` (O Executor de Ações)
Recebe as intenções dos utilizadores via Web e as transforma em impulsos elétricos no CLP.
- **Construtor:** `__init__(self, plc_client, tags_config)`: Carrega o dicionário de tags válidas e o cliente do CLP.
- **Método:**
  - `process_command(payload: dict) -> None`: Função de *Callback*. Recebe o formato `{"tag": "Nome", "value": true}`. Valida se a tag existe e chama `plc_client.write_tag(tag, value)`.

---

## 3. Dinâmica e Interação entre as Classes

A interação ocorre da seguinte forma quando a aplicação inicializa (`main.py`):
1. A lista de `Tags` é gerada.
2. O `Snap7PlcClient` é instanciado e conecta-se ao IP do CLP.
3. O `RedisAdapter` e o `SQLiteRepository` são conectados.
4. O `CommandListener` é instanciado com o conhecimento do CLP e das Tags.
5. O `RedisAdapter` é instruído a subscrever os comandos, recebendo o método `process_command` do listener como callback.
6. O `DataCollectorService` é iniciado, travando a execução principal (Main Thread) num loop de leitura constante.

---

## 4. Threads, Processos e Segurança (Thread-Safety)

Este sistema é **Multithreaded** (múltiplas linhas de execução ocorrendo ao mesmo tempo), o que cria um grande desafio: "E se dois processos tentarem falar com o CLP ao exato mesmo milissegundo?".

### 4.1 Como as Threads se Dividem
- **Thread Principal (Main Thread):** Executa o loop infinito do `DataCollectorService`. A cada X segundos (ex: 1.0s), ele inunda o CLP com pedidos de leitura para saber o estado da máquina.
- **Thread do Redis (Background Thread):** Quando pedimos ao Redis para subscrever um canal, a biblioteca cria uma thread invisível. Sempre que chega um comando Web (POST /api/commands), o Redis dispara imediatamente o `process_command` nesta segunda thread.

### 4.2 O Papel do Lock (`self._lock` no Snap7Client)
O `Snap7PlcClient` lida com uma porta de rede. Se a Thread Principal estiver no meio de uma leitura de telemetria, e a Thread do Redis tentar forçar uma escrita de atuador na mesma conexão socket, a comunicação com o CLP entra em colapso.

Para resolver isto, usamos o `threading.Lock()`:
- Quando a thread de Leitura entra em `read_tag`, ela **tranca a porta**.
- Se a thread de Comando quiser usar `write_tag`, ela vê que a porta está trancada e **espera na fila**.
- Assim que a leitura acaba, a porta destranca, a escrita entra, tranca a porta, executa, e sai. Isto garante estabilidade absoluta.

---

## 5. Como o Sistema Pub/Sub do Redis Funciona

**Pub/Sub** significa Publicador e Subscritor. É como sintonizar uma rádio. O Redis atua como a antena de rádio.

Temos **2 Canais** (Frequências de rádio) principais:

### Canal 1: `plc:telemetry` (A Máquina a Falar)
- **Publicador:** `plc_worker` (`DataCollectorService`).
- **Subscritor:** `backend_api` (Conexões WebSocket).
- **Fluxo:** O Worker lê o CLP, converte para JSON e publica na "rádio" `plc:telemetry`. A API tem clientes da web conectados via WebSocket. A API sintoniza na "rádio", recebe o JSON e espelha em tempo real para os navegadores.
- **Formato da Mensagem:**
  ```json
  {
    "timestamp": "2026-05-26T14:30:00",
    "tags": {
      "Sen_Bases_At_Entry": true,
      "Display_Lids_Counter": 142
    }
  }
  ```

### Canal 2: `plc:commands` (A Web a Falar)
- **Publicador:** `backend_api` (Rota HTTP POST `/api/commands`).
- **Subscritor:** `plc_worker` (`RedisAdapter` acionando o `CommandListener`).
- **Fluxo:** O utilizador clica num botão no Frontend. O React faz um POST à API. A API valida a requisição, envia o JSON para a "rádio" `plc:commands` e devolve *HTTP 200 OK* ao utilizador. O Worker, sintonizado neste canal, ouve a mensagem e executa a escrita no CLP.
- **Formato da Mensagem:**
  ```json
  {
    "tag": "Act_Bases_Start",
    "value": true
  }
  ```

Este design permite que as duas aplicações caiam ou reiniciem sem afetar diretamente a estabilidade uma da outra (Desacoplamento).

---

## 6. Como Reproduzir e Rodar o Projeto (Passo a Passo)

Para que um programador externo consiga clonar e iniciar o projeto, ele deverá seguir as instruções abaixo:

### Pré-Requisitos
1. **Python 3.10+** instalado.
2. **Docker** (para rodar o servidor Redis facilmente).
3. **TIA Portal e S7-PLCSIM** (Opcional, mas necessário para teste físico/simulado completo. Requer ativação do "Permit access with PUT/GET communication" nas propriedades de proteção da CPU do CLP).
4. **Factory I/O** (Opcional, atua como a representação 3D da fábrica caso deseje visualização física simulada).

### Passo 1: Iniciar o Servidor Redis
Abra um terminal e inicie uma instância do Redis na porta padrão 6379 via Docker:
```bash
docker run -d --name redis-stack-server -p 6379:6379 redis/redis-stack-server:latest
```

### Passo 2: Configurar o Ambiente Virtual
Na raiz do projeto (`assemblyLine/`):
```bash
python -m venv venv

# No Linux/Mac:
source venv/bin/activate
# No Windows:
.\venv\Scripts\activate

pip install -r requirements.txt
```
*(Nota: certifique-se de que módulos como `fastapi`, `uvicorn`, `redis`, `python-snap7` e `pytest` estão presentes nos requisitos).*

### Passo 3: Configurar as Variáveis de Ambiente (.env)
Crie um arquivo `.env` na pasta raiz ou em `/src/plc_worker/` com as seguintes variáveis:
```ini
# .env
PLC_IP=192.168.10.62     # IP do seu CLP Real ou Simulado
PLC_RACK=0
PLC_SLOT=1               # Slot geralmente é 1 para S7-1200/1500, ou 2 para S7-300
REDIS_HOST=localhost
REDIS_PORT=6379
REDIS_URL=redis://localhost:6379/0
DB_PATH=dados_plc.db
SAMPLE_INTERVAL=1.0      # Tempo de ciclo de leitura em segundos
```

### Passo 4: Executar o Worker (Comunicação CLP)
Em um terminal (com o `venv` ativado), inicie o script de integração com o CLP:
```bash
# Garanta que o PYTHONPATH engloba a pasta raiz do projeto
export PYTHONPATH=$(pwd)

python src/plc_worker/main.py
```
Você deverá ver logs informando a conexão bem-sucedida ao Redis e ao CLP.

### Passo 5: Executar a API Web (Backend)
Em um **segundo** terminal (também com o `venv` ativado), inicie a API do FastAPI:
```bash
export PYTHONPATH=$(pwd)

uvicorn src.backend_api.main:app --reload --host 0.0.0.0 --port 8000
```
A API estará agora acessível em `http://localhost:8000`. Você pode ver a documentação interativa (Swagger UI) em `http://localhost:8000/docs`.

---

## 7. Como Testar as Funcionalidades Manuais

Com tudo rodando, você pode usar ferramentas como cURL ou Postman, ou usar diretamente o Swagger UI da API Web.

**1. Enviar Comando (Rodar a esteira, por exemplo):**
```bash
curl -X POST "http://localhost:8000/api/commands" \
     -H "Content-Type: application/json" \
     -d '{"tag": "Act_Bases_Start", "value": true}'
```
*Resultado esperado:* A API devolve HTTP 200. O Worker lê do Redis, o `CommandListener` valida a Tag e o `Snap7PlcClient` muda a memória `Area 129, Byte 0, Bit 2` (Q0.2) no CLP para Verdadeiro.

**2. Assistir à Telemetria via Websocket:**
Você pode criar uma página HTML simples, ou usar um plugin de WebSocket no Postman/Insomnia, conectando-se a:
`ws://localhost:8000/ws/telemetry`

*Resultado esperado:* A cada 1 segundo (conforme o seu `SAMPLE_INTERVAL`), você receberá pacotes JSON da API contendo os valores atualizados das peças e dos botões/sensores industriais.

---

## 8. Estratégias de Falha Tolerante Incorporadas
- **Perda de conexão ao Redis:** A API responde a chamadas POST com *500 Internal Server Error* amigável sem derrubar o servidor HTTP (visto nos testes).
- **Perda do CLP:** Protegido por blocos try-except no `Snap7PlcClient`. Retorna falso ou ignorando a gravação de banco de dados se a leitura falhar (como visto nos testes do `DataCollectorService`).
- **Segurança de Dados:** Schemas inválidos enviados à API devolvem *422 Unprocessable Entity* e nunca chegam a impactar o Worker. Tag Inexistente é simplesmente ignorada com um log de alerta no `CommandListener`.

---
*Este documento tem como objetivo servir como a "Bíblia" de arquitetura do projeto. Para mais pormenores na implementação, consulte o código-fonte que está amplamente documentado com docstrings e comentários inline.*