"""Dependências para as rotas da API"""

from typing import Optional
from fastapi import HTTPException, status
from src.backend_api.services.message_processor import message_processor
from src.backend_api.schemas.llm import MensagemRequest


async def validate_message_request(request: MensagemRequest) -> MensagemRequest:
    """Valida requisição antes do processamento"""
    if not request.mensagem or not request.mensagem.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mensagem não pode estar vazia"
        )
    
    if len(request.mensagem) > 5000:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Mensagem muito longa (máximo 5000 caracteres)"
        )
    
    return request


async def get_processor(method: str = "langchain"):
    """Obtém método de processamento apropriado"""
    if method == "langchain":
        return message_processor.process_with_langchain
    elif method == "direct":
        return message_processor.process_direct
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Método de processamento inválido: {method}"
        )