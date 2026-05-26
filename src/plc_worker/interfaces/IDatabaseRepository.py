from abc import ABC, abstractmethod
from typing import List

from src.plc_worker.Models.PlcModel import TagValue


class IDatabaseRepository(ABC):
    """Contrato para persistência de dados (SQLite, Postgres, MongoDB, etc)."""
    @abstractmethod
    def initialize(self) -> None: pass
    
    @abstractmethod
    def save_tag_value(self, tag_value: TagValue) -> bool: pass
    
    @abstractmethod
    def get_latest_values(self) -> List[TagValue]: pass