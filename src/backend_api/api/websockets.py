import asyncio
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

# Import atualizado para a nova estrutura
from src.backend_api.services.redis_pubsub import redis_client

router = APIRouter()

@router.websocket("/telemetry")
async def telemetry_endpoint(websocket: WebSocket):
    await websocket.accept()
    
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("plc:telemetry")
    
    try:
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=0.1)
            if message and message['type'] == 'message':
                await websocket.send_text(message['data'])
            
            await asyncio.sleep(0.01)
            
    except WebSocketDisconnect:
        print("Cliente Web desconectado.")
    except Exception as e:
        print(f"Erro no WebSocket: {e}")
    finally:
        await pubsub.unsubscribe("plc:telemetry")
        await pubsub.close()