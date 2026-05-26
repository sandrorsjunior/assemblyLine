from typing import List
import os
from dotenv import load_dotenv

from src.plc_worker.Models.PlcModel import Tag

load_dotenv()
AREA_PA = os.getenv("AREA_PA")

print(f"Área de Memória Configurada (AREA_PA): {AREA_PA}")



def get_configured_tags() -> List[Tag]:
    """Fábrica de configuração de Tags"""
    return [
        # ===== ENTRADAS (SENSORES) =====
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
    ]