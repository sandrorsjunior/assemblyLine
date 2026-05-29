from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional


@dataclass
class Tag:
    """Representa a estrutura de uma variável no PLC."""
    nome: str
    tipo: str
    area: int
    db: Optional[int] = None
    byte: Optional[int] = None
    bit: Optional[int] = None
    endereco: Optional[int] = None
    tamanho: Optional[int] = None

    def __str__(self):
        return (f"Tag(nome={self.nome}, tipo={self.tipo}, area={hex(self.area)}, "
                f"db={self.db}, byte={self.byte}, bit={self.bit}, "
                f"endereco={self.endereco}, tamanho={self.tamanho})")

@dataclass
class TagValue:
    """Representa uma leitura/escrita de uma tag no tempo."""
    tag_nome: str
    valor: Any
    tipo: str
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()