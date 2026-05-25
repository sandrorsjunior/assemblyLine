from abc import ABC, abstractmethod
from typing import Callable, Any

class IMessageBroker(ABC):
    """Contrato para comunicação em tempo real (Pub/Sub)."""
    
    @abstractmethod
    def connect(self) -> bool: pass
    
    @abstractmethod
    def disconnect(self) -> None: pass
    
    @abstractmethod
    def publish_data(self, channel: str, data: dict) -> bool:
        """Publica um dicionário de dados (JSON) em um canal."""
        pass
    
    @abstractmethod
    def subscribe_to_commands(self, channel: str, callback: Callable[[dict], None]) -> Any:
        """Escuta um canal e chama o callback ao receber uma mensagem."""
        pass