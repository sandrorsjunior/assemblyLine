from abc import ABC, abstractmethod
from typing import Optional, Any

from src.plc_worker.Models.PlcModel import Tag


class IPlcClient(ABC):
    """Contrato para qualquer cliente PLC (Siemens, Rockwell, Mock, etc)."""
    @abstractmethod
    def connect(self) -> bool: pass
    
    @abstractmethod
    def disconnect(self) -> None: pass
    
    @abstractmethod
    def is_connected(self) -> bool: pass
    
    @abstractmethod
    def read_tag(self, tag: Tag) -> Optional[Any]: pass
    
    @abstractmethod
    def write_tag(self, tag: Tag, value: Any) -> bool: pass
