import logging
from typing import Any, Optional

import snap7
from plc_worker.Models.PlcModel import Tag
from plc_worker.interfaces.IPlcClient import IPlcClient

class Snap7PlcClient(IPlcClient):
    """Implementação concreta da comunicação com Siemens via Snap7."""
    
    def __init__(self, ip: str, rack: int, slot: int):
        self.ip = ip
        self.rack = rack
        self.slot = slot
        self.client = snap7.client.Client()
        self._logger = logging.getLogger("Snap7Client")

    def connect(self) -> bool:
        try:
            self.client.connect(self.ip, self.rack, self.slot)
            self._logger.info(f"Conectado ao PLC em {self.ip}")
            return True
        except Exception as e:
            self._logger.error(f"Erro ao conectar ao PLC {self.ip}: {e}")
            return False

    def disconnect(self) -> None:
        if self.client.get_connected():
            self.client.disconnect()
            self._logger.info("Desconectado do PLC.")

    def is_connected(self) -> bool:
        return self.client.get_connected()

    def read_tag(self, tag: Tag) -> Optional[Any]:
        try:
            if tag.tipo == 'bool':
                data = self.client.read_area(tag.area, 0, tag.byte, 1)
                return bool((data[0] >> tag.bit) & 1)
            
            elif tag.tipo == 'dint':
                data = self.client.read_area(tag.area, 0, tag.endereco, 4)
                return int.from_bytes(data, byteorder='big', signed=True)
            
            else:
                self._logger.warning(f"Tipo de leitura não suportado: {tag.tipo}")
                return None
        except Exception as e:
            self._logger.error(f"Erro ao ler tag {tag.nome}: {e}")
            return None

    def write_tag(self, tag: Tag, value: Any) -> bool:
        """
        MÉTODO PARA O FUTURO: Permite que a API Web escreva no PLC.
        """
        try:
            if tag.tipo == 'bool':
                # Ler o byte atual
                data = self.client.read_area(tag.area, 0, tag.byte, 1)
                # Modificar o bit específico
                if value:
                    data[0] = data[0] | (1 << tag.bit)  # Set bit
                else:
                    data[0] = data[0] & ~(1 << tag.bit) # Reset bit
                # Escrever o byte de volta
                self.client.write_area(tag.area, 0, tag.byte, data)
                return True
                
            elif tag.tipo == 'dint':
                # Converte inteiro para 4 bytes
                data = int(value).to_bytes(4, byteorder='big', signed=True)
                self.client.write_area(tag.area, 0, tag.endereco, data)
                return True
                
            return False
        except Exception as e:
            self._logger.error(f"Erro ao escrever tag {tag.nome}: {e}")
            return False
