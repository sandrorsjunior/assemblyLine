import logging
import signal
import sys
import os
from dotenv import load_dotenv

# =====================================================================
# IMPORTS CORRIGIDOS: Caminhos de importação adaptados para o monorepo
# =====================================================================
from src.plc_worker.util.tagFactory import get_configured_tags as get_configured_tags_factory
from src.plc_worker.adapter.Snap7PlcClient import Snap7PlcClient
from src.plc_worker.adapter.SQLiteRepository import SQLiteRepository
from src.plc_worker.adapter.RedisAdapter import RedisAdapter
from src.plc_worker.services.DataCollectorService import DataCollectorService
from src.plc_worker.services.CommandListener import CommandListener
from src.plc_worker.Models.PlcModel import Tag

# =====================================================================
# 1. CONFIGURAÇÃO DO LOGGING (REGISTOS)
# =====================================================================
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("PLC_Worker")

# Carrega as variáveis de ambiente do ficheiro .env
load_dotenv()

PLC_IP = os.getenv('PLC_IP', '192.168.10.62')
PLC_RACK = int(os.getenv('PLC_RACK', 0))
PLC_SLOT = int(os.getenv('PLC_SLOT', 1))

REDIS_HOST = os.getenv('REDIS_HOST', 'localhost')
REDIS_PORT = int(os.getenv('REDIS_PORT', 6379))

DB_PATH = os.getenv('DB_PATH', 'dados_plc.db')
SAMPLE_INTERVAL = float(os.getenv('SAMPLE_INTERVAL', 1.0))

# Função auxiliar para tratar a conversão de Hex(0x81) ou Dec(129) para Inteiro
def parse_area(area_str: str, default: int) -> int:
    val = area_str.strip()
    if not val:
        return default
    return int(val, 16) if val.startswith('0x') else int(val)

# Extrai e converte as áreas corretamente para números inteiros
AREA_PA = int(os.getenv('AREA_PA'), 16)
AREA_MK = int(os.getenv('AREA_MK'), 16)
AREA_PE = int(os.getenv('AREA_PE'), 16)

# =====================================================================
# 2. DEFINIÇÃO DAS TAGS DO CLP
# =====================================================================
def get_configured_tags() -> list[Tag]:
    """Fábrica de configuração de Tags do CLP."""
    return [
        # ===== ENTRADAS (SENSORES) =====

        Tag('camera_0_id', 'dint', AREA_PA, endereco=100, tamanho=4),

        # Sensores Bases
        Tag('Sen_Bases_At_Entry', 'bool', AREA_PA, byte=0, bit=0),
        Tag('Sen_Bases_At_Exit', 'bool', AREA_PA, byte=0, bit=1),
        Tag('Sen_Bases_Center_Busy', 'bool', AREA_PA, byte=0, bit=2),
        Tag('Sen_Bases_Center_Error', 'bool', AREA_PA, byte=0, bit=3),
        
        # Sensores Lids
        Tag('Sen_Lids_At_Entry', 'bool', AREA_PA, byte=1, bit=0),
        Tag('Sen_Lids_At_Exit', 'bool', AREA_PA, byte=1, bit=1),
        Tag('Sen_Lids_Center_Busy', 'bool', AREA_PA, byte=1, bit=2),
        Tag('Sen_Lids_Center_Error', 'bool', AREA_PA, byte=1, bit=3),
        
        # Estado do Factory IO
        Tag('FactoryIO_Paused', 'bool', AREA_PA, byte=0, bit=4),
        Tag('FactoryIO_Reset', 'bool', AREA_PA, byte=0, bit=6),
        Tag('FactoryIO_Running', 'bool', AREA_PA, byte=0, bit=7),
        
        # ===== SAÍDAS (ATUADORES) =====

        Tag('Display_Lids_Counter', 'dint', AREA_PA, byte=100, bit=0),
        Tag('Display_Bases_Counter', 'dint', AREA_PA, byte=104, bit=0),

        # Atuadores Bases
        Tag('Act_Bases_Produce_Lids', 'bool', AREA_PA, byte=0, bit=0),
        Tag('Act_Bases_Reset', 'bool', AREA_PA, byte=0, bit=1),
        Tag('Act_Bases_Start', 'bool', AREA_PA, byte=0, bit=2),
        Tag('Act_Bases_Stop', 'bool', AREA_PA, byte=0, bit=3),
        Tag('Act_Bases_Emitter', 'bool', AREA_PA, byte=0, bit=4),
        Tag('Act_Bases_Exit_Conv_1', 'bool', AREA_PA, byte=0, bit=5),
        Tag('Act_Bases_Exit_Conv_2', 'bool', AREA_PA, byte=0, bit=6),
        Tag('Act_Bases_Raw_Conv', 'bool', AREA_PA, byte=0, bit=7),
        
        # Atuadores Lids
        Tag('Act_Exit_Conveyor', 'bool', AREA_PA, byte=1, bit=0),
        Tag('Act_Lids_Produce_Lids', 'bool', AREA_PA, byte=1, bit=1),
        Tag('Act_Lids_Reset', 'bool', AREA_PA, byte=1, bit=2),
        Tag('Act_Lids_Start', 'bool', AREA_PA, byte=1, bit=3),
        Tag('Act_Lids_Stop', 'bool', AREA_PA, byte=1, bit=4),
        Tag('Act_Lids_Emitter', 'bool', AREA_PA, byte=1, bit=5),
        Tag('Act_Lids_Exit_Conv_1', 'bool', AREA_PA, byte=1, bit=6),
        Tag('Act_Lids_Exit_Conv_2', 'bool', AREA_PA, byte=1, bit=7),
        Tag('Act_Lids_Raw_Conv', 'bool', AREA_PA, byte=2, bit=0),
        Tag('Act_Remover', 'bool', AREA_PA, byte=2, bit=1),
        
        # ===== CONTADORES (DInt - Double Integer) =====
        Tag('Display_Lids_Counter', 'dint', AREA_PA, endereco=100, tamanho=4),
        Tag('Display_Bases_Counter', 'dint', AREA_PA, endereco=104, tamanho=4),

        # ===== MEMÓRIAS DE COMANDO WEB (Merkers) =====
        Tag('on_off', 'bool', AREA_MK, byte=0, bit=1),
        Tag('part_type', 'dint', AREA_MK, endereco=108, tamanho=4),
        Tag('quantite_part_type', 'dint', AREA_MK, endereco=112, tamanho=4),
    ]

# =====================================================================
# 3. INICIALIZAÇÃO DO SERVIÇO (BOOTSTRAP)
# =====================================================================
def main():
    logger.info("="*50)
    logger.info("🚀 Iniciando PLC Worker (Conectando CLP ao Redis e SQLite)")
    logger.info("="*50)
    
    # 3.1 Instanciar o cliente do CLP (Snap7)
    plc_client = Snap7PlcClient(PLC_IP, PLC_RACK, PLC_SLOT)
    
    # 🌟 PROTEÇÃO CONTRA FALHAS: Verifica conexão ao CLP antes de iniciar
    if not plc_client.connect():
        logger.error(f"❌ Erro Crítico: Não foi possível conectar ao CLP no IP {PLC_IP}.")
        logger.error("Verifique se o PLCSIM está ativo, se responde a ping e se 'PUT/GET' está ativado no TIA Portal.")
        sys.exit(1)
    
    logger.info(f"✅ Conectado com sucesso ao CLP Siemens no IP {PLC_IP}!")

    # 3.2 Instanciar base de dados SQLite e conector do Redis
    db_repo = SQLiteRepository(DB_PATH)
    redis_broker = RedisAdapter(host=REDIS_HOST, port=REDIS_PORT)
    
    # Aqui deixei a sua fábrica direta como pediu
    tags = get_configured_tags()

    # 3.3 Configurar o Listener de Comandos (Escrita de tags)
    command_listener = CommandListener(plc_client, tags)

    # 3.4 Conectar e subscrever ao canal de comandos do Redis
    if redis_broker.connect():
        logger.info("✅ Conectado ao Redis com sucesso!")
        redis_broker.subscribe_to_commands("plc:commands", command_listener.process_command)
    else:
        logger.error("❌ Falha Crítica: Servidor Redis inacessível.")
        sys.exit(1)

    # 3.5 Inicializar o Coletor de Dados (Leitura periódica)
    collector = DataCollectorService(
        plc_client=plc_client, 
        repository=db_repo, 
        broker=redis_broker,
        tags=tags
    )

    # Configuração de Graceful Shutdown (Desligar de forma segura com Ctrl+C)
    def handle_sigterm(*args):
        logger.info("🛑 Sinal de terminação recebido. Desligando serviços de forma segura...")
        collector.stop()
        redis_broker.disconnect()
        sys.exit(0)
        
    signal.signal(signal.SIGTERM, handle_sigterm)
    signal.signal(signal.SIGINT, handle_sigterm)

    # Inicia o loop de recolha na thread principal
    collector.start(interval=SAMPLE_INTERVAL)

if __name__ == "__main__":
    main()