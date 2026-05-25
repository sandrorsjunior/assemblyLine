import os

import logging
from plc_worker.adapter.Snap7PlcClient import Snap7PlcClient
from plc_worker.services.DataCollectorService import DataCollectorService
from plc_worker.src.utils import get_configured_tags
from plc_worker.adapter.SQLiteRepository import SQLiteRepository
import signal
import sys

PLC_IP = os.getenv("PLC_IP")
PLC_RACK = int(os.getenv("PLC_RACK"))
PLC_SLOT = int(os.getenv("PLC_SLOT"))
DB_PATH = os.getenv("DB_PATH")
SAMPLE_INTERVAL = float(os.getenv("SAMPLE_INTERVAL"))





logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("PlataformaPLC")


def main():
    logger.info("="*50)
    logger.info("Iniciando Sistema de Integração OT/IT")
    logger.info("="*50)
    
    # Configuração de Graceful Shutdown para containers/serviços
    def handle_sigterm(*args):
        logger.info("Sinal de terminação recebido.")
        sys.exit(0)
    signal.signal(signal.SIGTERM, handle_sigterm)

    # 1. Instanciar dependências (Infraestrutura)
    plc = Snap7PlcClient(PLC_IP, PLC_RACK, PLC_SLOT)
    db = SQLiteRepository(DB_PATH)
    tags = get_configured_tags()
    
    # 2. Injetar dependências no Serviço (Injeção de Dependência)
    collector = DataCollectorService(plc_client=plc, repository=db, tags=tags)
    
    # 3. Iniciar o processo
    collector.start(interval=SAMPLE_INTERVAL)

if __name__ == "__main__":
    main()