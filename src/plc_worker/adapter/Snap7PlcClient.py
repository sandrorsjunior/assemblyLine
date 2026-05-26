import logging
import snap7
import threading
from typing import Optional, Any
from src.plc_worker.interfaces.IPlcClient import IPlcClient
from src.plc_worker.Models.PlcModel import Tag

class Snap7PlcClient(IPlcClient):
    """
    Implementação da comunicação com Siemens via Snap7.
    Garante segurança entre threads e corrige o bug de "Unsupported area" do python-snap7.
    """
    
    def __init__(self, ip: str, rack: int, slot: int):
        self.ip = ip
        self.rack = rack
        self.slot = slot
        self.client = snap7.client.Client()
        self._logger = logging.getLogger("Snap7Client")
        
        # Lock de exclusão mútua para sincronizar as threads
        self._lock = threading.Lock()

    def _get_area_enum(self, area_int: int):
        """
        Converte o inteiro (ex: 131) para o Enum oficial do snap7 (Areas.MK).
        Busca dinamicamente o módulo correto dependendo da versão da biblioteca.
        """
        try:
            # Tenta na estrutura de versões mais recentes (v1.4+)
            from snap7.types import Areas
            return Areas(area_int)
        except ImportError:
            pass
            
        try:
            # Tenta na estrutura de versões intermediárias (v1.3)
            from snap7.type import Areas
            return Areas(area_int)
        except ImportError:
            pass
            
        try:
            # Tenta na estrutura das versões antigas (v1.2-)
            from snap7.snap7types import Areas
            return Areas(area_int)
        except ImportError:
            pass
            
        # Se nenhuma funcionar, devolve o inteiro original com segurança
        return area_int

    def connect(self) -> bool:
        with self._lock:
            try:
                if not self.client.get_connected():
                    self.client.connect(self.ip, self.rack, self.slot)
                    self._logger.info(f"✅ Conectado ao PLC Siemens em {self.ip}")
                return True
            except Exception as e:
                self._logger.error(f"❌ Erro ao conectar ao PLC {self.ip}: {e}")
                return False

    def disconnect(self) -> None:
        with self._lock:
            if self.client.get_connected():
                self.client.disconnect()
                self._logger.info("Desconectado do PLC.")

    def is_connected(self) -> bool:
        with self._lock:
            return self.client.get_connected()

    def read_tag(self, tag: Tag) -> Optional[Any]:
        with self._lock:
            if not self.client.get_connected():
                self._logger.error(f"Erro ao ler tag {tag.nome}: Not connected")
                return None
            
            try:
                # 🌟 Traduz o número para o Enum exigido pela biblioteca
                area_enum = self._get_area_enum(tag.area)
                db_number = tag.db or 0
                
                if tag.tipo == 'bool':
                    data = self.client.read_area(area_enum, db_number, tag.byte, 1)
                    return bool((data[0] >> tag.bit) & 1)
                
                elif tag.tipo == 'dint':
                    data = self.client.read_area(area_enum, db_number, tag.endereco, 4)
                    return int.from_bytes(data, byteorder='big', signed=True)
                
                else:
                    self._logger.warning(f"Tipo de leitura não suportado: {tag.tipo}")
                    return None
            except Exception as e:
                self._logger.error(f"Erro ao ler tag {tag.nome}: {e}")
                return None

    def write_tag(self, tag: Tag, value: Any) -> bool:
        with self._lock:
            if not self.client.get_connected():
                self._logger.error(f"Erro ao escrever tag {tag.nome}: Not connected")
                return False
                
            try:
                # 🌟 Traduz o número para o Enum exigido pela biblioteca
                area_enum = self._get_area_enum(tag.area)
                db_number = tag.db or 0
                
                if tag.tipo == 'bool':
                    data = self.client.read_area(area_enum, db_number, tag.byte, 1)
                    
                    if isinstance(value, str):
                        is_true = value.lower() in ['true', '1', 't', 'y', 'yes']
                    else:
                        is_true = bool(value)
                    
                    if is_true:
                        data[0] = (data[0] | (1 << tag.bit)) & 255
                    else:
                        data[0] = (data[0] & ~(1 << tag.bit)) & 255
                        
                    self.client.write_area(area_enum, db_number, tag.byte, data)
                    self._logger.info(f"✅ Escrita física no PLC efetuada: {tag.nome} -> {is_true}")
                    return True
                    
                elif tag.tipo == 'dint':
                    data = int(value).to_bytes(4, byteorder='big', signed=True)
                    self.client.write_area(area_enum, db_number, tag.endereco, data)
                    self._logger.info(f"✅ Escrita física no PLC efetuada: {tag.nome} -> {value}")
                    return True
                    
                return False
            except Exception as e:
                self._logger.error(f"Erro ao escrever tag {tag.nome}: {e}")
                return False