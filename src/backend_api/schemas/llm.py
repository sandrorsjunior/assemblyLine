"""Schemas Pydantic para validação de dados"""

from typing import Optional
from pydantic import BaseModel, Field, validator


class MensagemRequest(BaseModel):
    """Modelo de requisição para processamento de mensagem"""
    mensagem: str = Field(..., description="Mensagem do cliente", min_length=1)
    contexto_adicional: Optional[str] = Field(None, description="Contexto adicional opcional")
    
    @validator('mensagem')
    def validar_mensagem(cls, v):
        if not v.strip():
            raise ValueError('Mensagem não pode estar vazia')
        return v.strip()


class ProducaoPecasResponse(BaseModel):
    """Resposta estruturada do plano de produção"""
    primeira_peca_id: int = Field(..., description="ID da primeira peça")
    quantidade_primeira_peca: int = Field(..., ge=1, description="Quantidade da primeira peça")
    segunda_peca_id: int = Field(..., description="ID da segunda peça")
    quantidade_segunda_peca: int = Field(..., ge=1, description="Quantidade da segunda peça")
    
    class Config:
        json_schema_extra = {
            "example": {
                "primeira_peca_id": 16,
                "quantidade_primeira_peca": 50,
                "segunda_peca_id": 32,
                "quantidade_segunda_peca": 30
            }
        }


class ProcessamentoResponse(BaseModel):
    """Resposta da API após processamento"""
    status: str = Field(..., description="Status da operação")
    output: ProducaoPecasResponse = Field(..., description="Plano de produção")
    mensagem_original: str = Field(..., description="Mensagem original do cliente")
    
    class Config:
        json_schema_extra = {
            "example": {
                "status": "sucesso",
                "output": {
                    "primeira_peca_id": 16,
                    "quantidade_primeira_peca": 50,
                    "segunda_peca_id": 32,
                    "quantidade_segunda_peca": 30
                },
                "mensagem_original": "Precisamos fabricar 50 engrenagens e 30 suportes"
            }
        }


class HealthResponse(BaseModel):
    """Resposta do health check"""
    status: str
    ollama_status: str
    modelo: str
    versao: str