import json
from fastapi import APIRouter, HTTPException

# Imports atualizados para a nova estrutura
from src.backend_api.schemas.plc import CommandSchema
from src.backend_api.services.redis_pubsub import redis_client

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