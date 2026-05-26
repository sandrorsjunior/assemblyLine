from pydantic import BaseModel, Field
from typing import Any

class CommandSchema(BaseModel):
    """
    Schema para validação dos dados recebidos do Frontend.
    Garante que a API não aceite comandos malformados antes de enviá-los ao Redis.
    """
    tag: str = Field(..., description="Nome da tag no CLP (ex: Act_Bases_Start)")
    value: Any = Field(..., description="Valor a ser escrito (bool, int, etc)")

    class Config:
        json_schema_extra = {
            "example": {
                "tag": "Act_Bases_Start",
                "value": True
            }
        }