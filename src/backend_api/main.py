from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Os imports agora refletem a tua árvore exata: src -> backend_api -> api
from src.backend_api.api.routes import router as api_router
from src.backend_api.api.websockets import router as ws_router

app = FastAPI(
    title="Plataforma PLC - Backend API",
    description="API ultra-rápida para comunicação entre React (Frontend) e Redis",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix="/api", tags=["Comandos REST"])
app.include_router(ws_router, prefix="/ws", tags=["Telemetria Tempo Real"])

@app.get("/", tags=["Health"])
def health_check():
    return {
        "status": "online", 
        "message": "A API Backend do PLC está a funcionar perfeitamente!"
    }