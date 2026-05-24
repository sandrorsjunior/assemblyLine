import snap7
import sqlite3
import time
from datetime import datetime
import signal
import sys

# ==================== CONFIGURAÇÕES ====================
PLC_IP = '192.168.10.62'  # IP do seu PLCSIM Advanced
PLC_RACK = 0
PLC_SLOT = 1

# Configurações do Banco de Dados
DB_PATH = 'dados_plc.db'  # Arquivo SQLite
SAMPLE_INTERVAL = 1.0  # Intervalo em segundos (1 Hz)

# Constantes para as áreas do PLC (compatível com python-snap7 atual)
# Baseado na documentação do snap7:
# 0x81 = PA (Process Image - Entradas/Saídas)
# 0x82 = MK (Merker - Memória)
# 0x84 = DB (Data Block)
# 0x83 = CT (Counter)
# 0x85 = TM (Timer)

AREA_PA = 0x81  # Process Image (Entradas I e Saídas Q)
AREA_MK = 0x82  # Merker (Memória M)

# Endereços das variáveis no PLC (ajuste conforme seu projeto)
TAGS_CONFIG = [
    # ===== ENTRADAS (SENSORES) =====
    # Sensores Bases
    {'nome': 'Sen_Bases_At_Entry', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 0},
    {'nome': 'Sen_Bases_At_Exit', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 1},
    {'nome': 'Sen_Bases_Center_Busy', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 2},
    {'nome': 'Sen_Bases_Center_Error', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 3},
    
    # Sensores Lids
    {'nome': 'Sen_Lids_At_Entry', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 0},
    {'nome': 'Sen_Lids_At_Exit', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 1},
    {'nome': 'Sen_Lids_Center_Busy', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 2},
    {'nome': 'Sen_Lids_Center_Error', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 3},
    
    # Estado do Factory IO
    {'nome': 'FactoryIO_Paused', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 4},
    {'nome': 'FactoryIO_Reset', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 6},
    {'nome': 'FactoryIO_Running', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 7},
    
    # ===== SAÍDAS (ATUADORES) =====
    # Atuadores Bases
    {'nome': 'Act_Bases_Produce_Lids', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 0},
    {'nome': 'Act_Bases_Reset', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 1},
    {'nome': 'Act_Bases_Start', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 2},
    {'nome': 'Act_Bases_Stop', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 3},
    {'nome': 'Act_Bases_Emitter', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 4},
    {'nome': 'Act_Bases_Exit_Conv_1', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 5},
    {'nome': 'Act_Bases_Exit_Conv_2', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 6},
    {'nome': 'Act_Bases_Raw_Conv', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 0, 'bit': 7},
    
    # Atuadores Lids
    {'nome': 'Act_Exit_Conveyor', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 0},
    {'nome': 'Act_Lids_Produce_Lids', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 1},
    {'nome': 'Act_Lids_Reset', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 2},
    {'nome': 'Act_Lids_Start', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 3},
    {'nome': 'Act_Lids_Stop', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 4},
    {'nome': 'Act_Lids_Emitter', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 5},
    {'nome': 'Act_Lids_Exit_Conv_1', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 6},
    {'nome': 'Act_Lids_Exit_Conv_2', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 1, 'bit': 7},
    {'nome': 'Act_Lids_Raw_Conv', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 2, 'bit': 0},
    {'nome': 'Act_Remover', 'tipo': 'bool', 'area': AREA_PA, 'db': None, 'byte': 2, 'bit': 1},
    
    # ===== CONTADORES (DInt - Double Integer) =====
    {'nome': 'Display_Lids_Counter', 'tipo': 'dint', 'area': AREA_PA, 'db': None, 'endereco': 100, 'tamanho': 4},
    {'nome': 'Display_Bases_Counter', 'tipo': 'dint', 'area': AREA_PA, 'db': None, 'endereco': 104, 'tamanho': 4},
]

# ==================== FUNÇÕES ====================

def conectar_plc():
    """Conecta ao PLC Siemens via Snap7"""
    plc_client = snap7.client.Client()
    try:
        plc_client.connect(PLC_IP, PLC_RACK, PLC_SLOT)
        print(f"✅ Conectado ao PLC em {PLC_IP}")
        return plc_client
    except Exception as e:
        print(f"❌ Erro ao conectar ao PLC: {e}")
        return None

def inicializar_banco():
    """Cria o banco SQLite e as tabelas se não existirem"""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Tabela principal para logs históricos
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS dados_historicos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            tag_nome TEXT NOT NULL,
            valor TEXT NOT NULL,
            tipo TEXT NOT NULL
        )
    ''')
    
    # Tabela para último valor de cada tag (para consulta rápida)
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS ultimos_valores (
            tag_nome TEXT PRIMARY KEY,
            valor TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            tipo TEXT NOT NULL
        )
    ''')
    
    # Índices para melhor performance
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON dados_historicos(timestamp)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_tag_nome ON dados_historicos(tag_nome)')
    
    conn.commit()
    conn.close()
    print("✅ Banco de dados inicializado com sucesso")

def ler_bool_plc(plc, byte, bit):
    """Lê um bit específico do PLC (entrada ou saída)"""
    try:
        # Lê 1 byte da área de processo (PA)
        data = plc.read_area(AREA_PA, 0, byte, 1)
        # Obtém o bit específico
        valor = (data[0] >> bit) & 1
        return bool(valor)
    except Exception as e:
        print(f"⚠️ Erro ao ler bool no byte {byte}, bit {bit}: {e}")
        return None

def ler_dint_plc(plc, endereco):
    """Lê um DInt (Double Integer) do PLC na área de saída"""
    try:
        # Lê 4 bytes da área de processo
        data = plc.read_area(AREA_PA, 0, endereco, 4)
        # Converte para inteiro de 32 bits (big-endian)
        valor = int.from_bytes(data, byteorder='big', signed=True)
        return valor
    except Exception as e:
        print(f"⚠️ Erro ao ler DInt no endereço {endereco}: {e}")
        return None

def ler_variavel_plc(plc, tag_config):
    """Lê uma variável específica do PLC baseado na configuração"""
    try:
        # Leitura para variáveis bool (entradas e saídas)
        if tag_config['tipo'] == 'bool':
            return ler_bool_plc(plc, tag_config['byte'], tag_config['bit'])
        
        # Leitura para DInt (Double Integer - contadores)
        elif tag_config['tipo'] == 'dint':
            return ler_dint_plc(plc, tag_config['endereco'])
        
        else:
            print(f"⚠️ Tipo não suportado: {tag_config['tipo']}")
            return None
        
    except Exception as e:
        print(f"⚠️ Erro ao ler {tag_config['nome']}: {e}")
        return None

def salvar_no_banco(tag_nome, valor, tipo):
    """Salva o valor lido no SQLite"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        timestamp = datetime.now().isoformat()
        valor_str = str(valor)
        
        # Inserir no histórico
        cursor.execute('''
            INSERT INTO dados_historicos (timestamp, tag_nome, valor, tipo)
            VALUES (?, ?, ?, ?)
        ''', (timestamp, tag_nome, valor_str, tipo))
        
        # Atualizar último valor
        cursor.execute('''
            INSERT OR REPLACE INTO ultimos_valores (tag_nome, valor, timestamp, tipo)
            VALUES (?, ?, ?, ?)
        ''', (tag_nome, valor_str, timestamp, tipo))
        
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"❌ Erro ao salvar {tag_nome} no banco: {e}")
        return False

def consultar_ultimos_valores():
    """Função utilitária para consultar os últimos valores salvos"""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute('SELECT tag_nome, valor, timestamp FROM ultimos_valores ORDER BY tag_nome')
        resultados = cursor.fetchall()
        conn.close()
        return resultados
    except Exception as e:
        print(f"Erro ao consultar: {e}")
        return []

def mostrar_status_inicial():
    """Mostra o status da conexão com o PLC e testa leitura"""
    print("\n🔍 Testando comunicação com o PLC...")
    try:
        # Tenta uma conexão de teste
        test_plc = snap7.client.Client()
        test_plc.connect(PLC_IP, PLC_RACK, PLC_SLOT)
        
        if test_plc.get_connected():
            print("✅ Comunicação com o PLC estabelecida!")
            
            # Tenta ler o primeiro byte das entradas
            data = test_plc.read_area(AREA_PA, 0, 0, 10)
            print(f"✅ Leitura de teste bem-sucedida (primeiros bytes: {list(data[:5])})")
            
            test_plc.disconnect()
            return True
        else:
            print("❌ Falha na comunicação")
            return False
    except Exception as e:
        print(f"❌ Erro no teste de comunicação: {e}")
        return False

def main():
    """Função principal com loop de coleta"""
    print("="*50)
    print("🚀 Iniciando Coletor de Dados PLC -> SQLite")
    print("="*50)
    
    # Teste inicial de comunicação
    if not mostrar_status_inicial():
        print("\n⚠️ Problemas na comunicação. Verifique:")
        print("  1. PLCSIM Advanced está rodando?")
        print("  2. O IP está correto?")
        print("  3. A opção 'Permitir PUT/GET' está ativada no TIA?")
        resposta = input("\nDeseja tentar mesmo assim? (s/N): ")
        if resposta.lower() != 's':
            return
    
    # Inicializar banco
    inicializar_banco()
    
    # Conectar ao PLC
    plc = conectar_plc()
    if plc is None:
        print("❌ Não foi possível conectar ao PLC. Verifique o IP e se o PLCSIM está rodando.")
        return
    
    # Handler para finalização graciosa
    def signal_handler(sig, frame):
        print("\n🛑 Finalizando coleta...")
        if plc:
            plc.disconnect()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    # Loop principal
    contador = 0
    print(f"\n📊 Coletando dados a cada {SAMPLE_INTERVAL} segundo(s)...")
    print("Pressione Ctrl+C para parar\n")
    
    try:
        while True:
            inicio_ciclo = time.time()
            dados_coletados = 0
            
            # Ler todas as tags configuradas
            for tag in TAGS_CONFIG:
                valor = ler_variavel_plc(plc, tag)
                if valor is not None:
                    if salvar_no_banco(tag['nome'], valor, tag['tipo']):
                        dados_coletados += 1
            
            # Mostrar status a cada 10 ciclos
            contador += 1
            if contador % 10 == 0:
                # Mostra alguns valores de exemplo
                print(f"\n[{datetime.now().strftime('%H:%M:%S')}] ✅ {dados_coletados}/{len(TAGS_CONFIG)} tags salvas")
                
                # Mostra os contadores atuais
                conn = sqlite3.connect(DB_PATH)
                cursor = conn.cursor()
                cursor.execute('SELECT tag_nome, valor FROM ultimos_valores WHERE tag_nome LIKE "Display_%"')
                contadores = cursor.fetchall()
                conn.close()
                
                for nome, valor in contadores:
                    print(f"   📊 {nome}: {valor}")
            
            # Calcular tempo de espera (garantir intervalo fixo)
            tempo_ciclo = time.time() - inicio_ciclo
            tempo_espera = max(0, SAMPLE_INTERVAL - tempo_ciclo)
            time.sleep(tempo_espera)
            
    except KeyboardInterrupt:
        print("\n⏹️ Coleta interrompida pelo usuário")
    except Exception as e:
        print(f"❌ Erro inesperado: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if plc:
            plc.disconnect()
        print("👋 Desconectado do PLC")

# ==================== FUNÇÕES DE CONSULTA ====================

def consultar_historico(tag_nome=None, horas=1):
    """Função auxiliar para consultar histórico (opcional)"""
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if tag_nome:
            cursor.execute('''
                SELECT timestamp, valor FROM dados_historicos 
                WHERE tag_nome = ? AND julianday('now') - julianday(timestamp) <= ?
                ORDER BY timestamp DESC
                LIMIT 1000
            ''', (tag_nome, horas/24.0))
        else:
            cursor.execute('''
                SELECT tag_nome, timestamp, valor FROM dados_historicos 
                WHERE julianday('now') - julianday(timestamp) <= ?
                ORDER BY timestamp DESC
                LIMIT 1000
            ''', (horas/24.0,))
        
        resultados = cursor.fetchall()
        conn.close()
        return resultados
    except Exception as e:
        print(f"Erro na consulta: {e}")
        return []

# ==================== EXECUÇÃO ====================
if __name__ == "__main__":
    main()
    
    # Exemplo de como consultar dados após a coleta
    # print("\n📈 Últimos valores salvos:")
    # for tag, valor, timestamp in consultar_ultimos_valores():
    #     print(f"  {tag}: {valor} (atualizado em {timestamp})")