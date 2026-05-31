import json
from fastapi import APIRouter, Depends, HTTPException, status

# Imports atualizados para a nova estrutura
from src.backend_api.schemas.plc import CommandSchema
from src.backend_api.services.redis_pubsub import redis_client

# Imports para processamento de mensagens
from src.backend_api.schemas.llm import (
    MensagemRequest, 
    ProcessamentoResponse
)
from src.backend_api.api.dependencies import validate_message_request
from src.backend_api.services.message_processor import message_processor



router = APIRouter()

@router.post("/commands", summary="Envia um comando para o CLP")
async def send_command(command: CommandSchema):
    try:
        payload = json.dumps(command.model_dump())
        subscribers = await redis_client.publish("plc:commands", payload)
        
        if subscribers == 0:
            print("⚠️ Aviso: Nenhum Worker parece estar inscrito no canal 'plc:commands'.")
            
        return {
            "status": "success", 
            "message": f"Comando enviado para a tag {command.tag}",
            "payload": command.model_dump()
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Erro ao publicar no Redis: {str(e)}")
    
    






@router.post(
    "/processar",
    response_model=ProcessamentoResponse,
    status_code=status.HTTP_200_OK,
    summary="Processar mensagem com LangChain",
    description="Processa uma mensagem usando LangChain com structured output"
)
async def processar_mensagem_langchain(
    request: MensagemRequest = Depends(validate_message_request)
):
    """
    Endpoint para processar mensagem usando LangChain
    
    - **mensagem**: Texto da mensagem do cliente
    - **contexto_adicional**: Informações contextuais (opcional)
    """
    try:
        output = await message_processor.process_with_langchain(
            request.mensagem,
            request.contexto_adicional or ""
        )
        
        return ProcessamentoResponse(
            status="sucesso",
            output=output,
            mensagem_original=request.mensagem
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Erro ao processar mensagem: {str(e)}"
        )