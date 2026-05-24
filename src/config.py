import logging


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger("PlataformaPLC")

PLC_IP = '192.168.10.62'
PLC_RACK = 0
PLC_SLOT = 1
DB_PATH = 'dados_plc.db'
SAMPLE_INTERVAL = 1.0

AREA_PA = 0x81  # Process Image (Entradas/Saídas)
AREA_MK = 0x82  # Merker (Memória)