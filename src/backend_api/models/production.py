"""Modelo de produção para structured output"""

from pydantic import BaseModel, Field


class ProducaoPecasLangChain(BaseModel):
    """Modelo para uso com LangChain structured output"""
    primeira_peca_id: int = Field(
        description="ID da primeira peça que deve ser fabricada"
    )
    quantidade_primeira_peca: int = Field(
        description="Quantidade de peças a serem fabricadas da primeira peça",
        ge=1
    )
    segunda_peca_id: int = Field(
        description="ID da segunda peça que deve ser fabricada"
    )
    quantidade_segunda_peca: int = Field(
        description="Quantidade de peças a serem fabricadas da segunda peça",
        ge=1
    )