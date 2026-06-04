# 🏭 Documentação do Projeto: Assembly Line Automation

## 📋 Visão Geral
O projeto **Assembly Line** é uma solução de software para automação industrial, desenhado para orquestrar e monitorar uma linha de montagem através de um Controlador Lógico Programável (CLP) da Siemens. Ele atua como uma ponte entre o maquinário físico (ou simulado via Factory I/O e PLCSIM) e aplicações web modernas. 

A arquitetura incorpora conceitos da **Indústria 4.0**, adotando processamento em tempo real (WebSockets), mensageria (Pub/Sub) e Inteligência Artificial (LLMs para interpretação de comandos de produção).

---

## 🏗️ Arquitetura do Sistema e Interação
O projeto utiliza uma arquitetura baseada em eventos, desacoplando a comunicação física do CLP da API Web utilizando o **Redis** como Message Broker.

### Fluxo de Dados (Data Flow):
1. **Leitura (Telemetria):**
   - O `PLC Worker` lê continuamente (polling) os dados dos sensores e atuadores do CLP.
   - Os dados são salvos localmente num banco **SQLite** (histórico) e publicados em tempo real no **Redis** (canal `plc:telemetry`).
   - A `Backend API` subscreve a esse canal e envia os dados via **WebSockets** (`/ws/telemetry`) para as interfaces de utilizador (Frontend).

2. **Escrita (Comandos):**
   - O utilizador (ou IA) faz uma requisição HTTP REST para a `Backend API` (`/api/commands`).
   - A API valida o payload (Pydantic) e publica a mensagem no **Redis** (canal `plc:commands`).
   - O `PLC Worker` escuta este canal e, através do Snap7, injeta o valor nos registradores ou memórias físicas do CLP.

3. **Inteligência Artificial:**
   - O utilizador envia texto em linguagem natural (Ex: *"Produza 5 bases e 10 tampas"*).
   - A rota `/processar` da `Backend API` recebe a instrução e a envia a um modelo local via **Ollama** utilizando **LangChain**.
   - O modelo LLM converte a intenção num JSON estruturado contendo as IDs das peças e quantidades otimizadas, para posterior envio ao CLP.

### 🔄 O Papel do Redis na Arquitetura
O **Redis** atua como o coração da comunicação assíncrona do sistema, desempenhando o papel de *Message Broker* através do padrão **Pub/Sub**. A sua adoção resolve desafios arquiteturais cruciais:
* **Desacoplamento:** O `PLC Worker` e a `Backend API` não conhecem a existência direta um do outro. Eles comunicam exclusivamente através de canais tópicos (`plc:telemetry` e `plc:commands`). Isso permite escalar, atualizar ou reiniciar a API web sem derrubar a conexão de rede crítica com o maquinário físico (CLP).
* **Baixa Latência e Throughput:** Por ser um serviço otimizado em memória RAM, o Redis garante que a volumosa telemetria (lida em frações de segundo pelo Snap7) seja repassada às interfaces web num fluxo instantâneo.
* **Broadcasting (Multicast):** Uma única leitura dos sensores de produção publicada no Redis pode ser consumida simultaneamente por vários interessados da rede (ex: a API para WebSockets, e futuramente um serviço de Data Lake ou de monitoramento de alertas).

---

## 💻 Tecnologias Utilizadas
* **Linguagem Principal:** Python 3.10+
* **Comunicação Industrial:** `python-snap7` (Protocolo Siemens S7)
* **Backend & API:** FastAPI (REST + WebSockets)
* **Message Broker:** Redis (Pub/Sub)
* **Persistência de Dados:** SQLite
* **Inteligência Artificial:** LangChain Core, Ollama (Modelos Locais: Llama/Gemma)
* **Validação de Dados:** Pydantic
* **Testes:** Pytest, pytest-asyncio, Fakeredis, unittest.mock

---

## 📂 Estrutura do Projeto
O projeto foi concebido como um monorepo.

```text
assemblyLine/
├── src/
│   ├── plc_worker/              # Serviço em Background (Conexão direta c/ CLP)
│   │   ├── adapter/             # Implementações de infraestrutura (Redis, Snap7, SQLite)
│   │   ├── interfaces/          # Contratos (Interfaces) p/ Injeção de Dependências
│   │   ├── Models/              # Modelos de domínio (Tag, TagValue)
│   │   ├── services/            # Lógica de Negócio (DataCollector, CommandListener)
│   │   ├── util/                # Utilitários (Fábricas)
│   │   ├── tests/               # Suite de testes unitários do worker
│   │   └── main.py              # Entrypoint do Serviço PLC
│   │
│   ├── backend_api/             # API Web (Interface com Frontends e Usuários)
│   │   ├── api/                 # Rotas da FastAPI (routes, websockets, dependencies)
│   │   ├── models/              # Modelos de dados
│   │   ├── schemas/             # Validações Pydantic (Request/Response)
│   │   ├── services/            # Integrações (LangChain, Redis Pub/Sub)
│   │   ├── tests/               # Suite de testes da API
│   │   └── main.py              # Entrypoint da Aplicação Web
```

---

## 🧩 Descrição dos Módulos e Classes

### 1. Módulo: `plc_worker`
Responsável por manter a sessão ativa com o CLP, garantindo estabilidade na planta fabril.

#### `main.py` (Bootstrap)
Ponto de entrada do trabalhador. Faz o _setup_ inicial conectando ao CLP, inicializando bancos de dados, configurando as tags (variáveis) de memória do Siemens (PA/PE/MK) e registando os _Graceful Shutdowns_ (para desligar o serviço de forma limpa em caso de SIGTERM).

#### `services/DataCollectorService.py`
* **Descrição:** Orquestrador que implementa o loop principal de leitura do CLP.
* **Atributos:** Cliente do CLP (`IPlcClient`), Repositório de Base de Dados (`IDatabaseRepository`), Cliente de Mensageria (`IMessageBroker`) e Lista de `Tag`s.
* **Métodos Principais:**
  * `start(interval)`: Entra em loop bloqueante, mantendo a cadência exata (`time.sleep`) com base no `SAMPLE_INTERVAL`.
  * `_run_collection_cycle()`: Lê o valor de todas as tags, persiste no SQLite (`TagValue`) e constrói um payload aglomerado para enviar ao Redis num único _publish_ no canal `plc:telemetry`.
  * `stop()`: Encerra o loop e desconecta serviços de forma controlada.

#### `services/CommandListener.py`
* **Descrição:** Ouve o canal de subscrição do Redis (`plc:commands`). Quando recebe o JSON de um comando da Web, localiza a `Tag` na memória e invoca o método de escrita do adaptador Snap7.

#### `Models/PlcModel.py`
* `Tag`: Representa o endereço de memória de um ponto no CLP (Ex: byte, bit, endereço de DB, tipo booleano/inteiro).
* `TagValue`: Representa o momento exato de leitura de uma Tag (timestamp, nome, valor).

#### `adapter/*`
* `Snap7PlcClient`: Conecta na porta 102 (S7 Comm), encapsula leitura/escrita em diferentes áreas de memória.
* `RedisAdapter`: Gerencia conexões e métodos `publish` e `subscribe`.
* `SQLiteRepository`: Cuida de queries SQL para inserção bruta de estado da máquina.

---

### 2. Módulo: `backend_api`
Interface de alto nível. Totalmente assíncrona (`async/await`) para suportar alto _throughput_.

#### `api/routes.py`
* **`POST /commands`**: 
  Recebe objetos no formato `CommandSchema` (tag string, value Any). Envia um JSON serializado via Redis para acionar atuadores do CLP de forma instantânea.
* **`POST /processar`**: 
  Endpoint de IA. Recebe uma `MensagemRequest` com ordens vagas do utilizador. Delega o texto ao serviço de LangChain para formatar o output. Retorna os dados em conformidade com o `ProducaoPecasLangChain`.

#### `api/websockets.py` (Mencionado nos testes)
* **`WS /ws/telemetry`**: Mantém conexões contínuas com os _browsers_. Ouve as publicações do Redis e retransmite aos clientes para atualização de _dashboards_ (painéis de UI) sem necessidade de polling via HTTP.

#### `services/prompt_template.py`
* **Descrição:** Armazena e configura o prompt principal do Sistema Especialista (LLM). Utiliza os pacotes `ChatPromptTemplate` e `PydanticOutputParser` da biblioteca LangChain.
* **Lógica:** Força o LLM a operar como um "assistente de planejamento de produção". Obriga o LLM a mapear IDs (16, 32) e decidir sobre a divisão das peças, baseando-se no contexto de chão de fábrica. Garante que o retorno seja exclusivamente um JSON determinístico.

#### `schemas/plc.py` e `schemas/llm.py`
* Validam dados da interface utilizando `Pydantic`.
* Impedem payloads sem valor associado no caso de comandos do CLP, garantindo respostas 422 Unprocessable Entity logo na porta de entrada da API.

---

## 🛡️ Robustez e Qualidade (Testes)
O sistema foi construído visando estabilidade, atestado pelo ecossistema de testes (`conftest.py`, `test_redis.py`, `test_api.py`).
* **Mocks:** Injeções do `fakeredis` e `MagicMock` permitem testar toda a lógica da planta sem possuir um CLP Siemens real operando, nem mesmo um banco de dados local.
* **Testes de Resiliência:** Rotinas testam explicitamente o comportamento do Backend caso a comunicação com o Redis seja perdida (esperando Status 500 elegante e não queda do serviço).
* **WebSocket Tests:** O sistema simula interações reais de navegadores Web validando os túneis de WebSocket.
* **LLM Local Tests (`model_test.py`):** Script profilático que garante que o servidor do Ollama está a responder, validando memória das placas, resposta das inferências JSON e disponibilidade do LLM.

---

## 🐳 Containerização e Orquestração (Docker Compose)
Para simplificar a configuração de ambientes de desenvolvimento e garantir reprodutibilidade (tanto em *dev* quanto no chão de fábrica), o projeto adota o **Docker Compose**.

O orquestrador gerencia de forma unificada as partes constituintes do ecossistema:
* **Subida de Infraestrutura:** Inicia automaticamente a imagem do `redis:alpine` antes da subida dos workers, assegurando a estabilidade da topologia.
* **Isolamento de Serviços (Microservices-like):** Permite isolar a `Backend API` (exposta na porta 8000) do `PLC Worker` (que roda em background). Isso resolve conflitos de dependências (ex: a biblioteca `python-snap7` requer binários C++ do sistema operacional, algo fácil de padronizar numa imagem Docker).
* **Rede Interna (Networking):** Estabelece uma rede virtual unificada do Docker. O Backend e o Worker referenciam o Redis de forma limpa pelo hostname interno (`redis`), eliminando a necessidade de referências a IPs voláteis da máquina hospedeira.
* **Persistência em Volumes:** O ficheiro SQLite (`dados_plc.db`) e outras definições vitais são mapeados em um *Volume* persistente no host local, prevenindo a perda do histórico de produção quando os containers necessitarem ser reiniciados ou atualizados.

Para iniciar toda a arquitetura de uma vez só:
```bash
docker-compose up -d --build
```

---

## 🛠️ Instalação e Setup Local (com `uv`)

Para configurar o ambiente de desenvolvimento localmente, recomendamos o uso do **uv**, um gerenciador de pacotes e ambientes Python extremamente rápido escrito em Rust.

**Passo a passo:**

1. **Clonar o Repositório:**
   ```bash
   git clone <URL_DO_SEU_REPOSITORIO>
   cd assemblyLine
   ```

2. **Instalar o `uv` (caso ainda não possua):**
   ```bash
   curl -LsSf https://astral.sh/uv/install.sh | sh
   # Ou via pip tradicional: pip install uv
   ```

3. **Criar o Ambiente Virtual e Instalar as Dependências:**
   ```bash
   uv venv
   source .venv/bin/activate  # No Windows use: .venv\Scripts\activate
   uv pip install -r requirements.txt
   ```
---

## 🚀 Fluxo de Trabalho (Como Executar)
1. Levantar serviços de Infra (Redis) e habilitar o PLCSIM (porta 102).
2. Assegurar as variáveis locais no arquivo `.env` (Ex: `PLC_IP`, `REDIS_HOST`, `OLLAMA_MODEL`).
3. Subir o `PLC_Worker` executando o módulo principal (este ficará em escuta):
   ```bash
   uv run python -m src.plc_worker.main
   ```
4. Executar o FastAPI da `Backend_API` através do servidor uvicorn (recomenda-se abrir outro terminal):
   ```bash
   uv run uvicorn src.backend_api.main:app --reload
   ```
5. Realizar testes via ferramentas como cURL ou Swagger UI integrado do FastAPI (acessando `http://localhost:8000/docs`).