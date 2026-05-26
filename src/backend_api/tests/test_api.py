import sys
import os
import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch, MagicMock

# ==========================================
# BULLETPROOF PATH FIX
# ==========================================
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# Importações do projeto
from src.backend_api.main import app

client = TestClient(app)

# ==========================================
# TESTES DE SAÚDE (HEALTH)
# ==========================================
def test_health_check():
    """Garante que a API está a responder e online."""
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "online"

# ==========================================
# TESTES DE COMANDOS REST (POST)
# ==========================================
@patch("src.backend_api.api.routes.redis_client.publish", new_callable=AsyncMock)
def test_send_command_success(mock_publish):
    """Testa o Caminho Feliz: Envio de um comando válido."""
    mock_publish.return_value = 1  # Simula que o Worker recebeu a mensagem
    
    payload = {"tag": "Act_Bases_Start", "value": True}
    response = client.post("/api/commands", json=payload)
    
    assert response.status_code == 200
    json_resp = response.json()
    assert json_resp["status"] == "success"
    assert json_resp["payload"]["value"] is True
    
    mock_publish.assert_called_once_with("plc:commands", '{"tag": "Act_Bases_Start", "value": true}')

@patch("src.backend_api.api.routes.redis_client.publish", new_callable=AsyncMock)
def test_send_command_no_subscribers(mock_publish):
    """Testa o envio quando o PLC Worker está desligado (0 subscritores)."""
    mock_publish.return_value = 0  # 0 significa que ninguém ouviu o canal
    
    payload = {"tag": "Act_Bases_Start", "value": True}
    response = client.post("/api/commands", json=payload)
    
    # A API deve continuar a devolver 200 OK, pois o trabalho dela (publicar) foi feito
    assert response.status_code == 200
    assert response.json()["status"] == "success"

@patch("src.backend_api.api.routes.redis_client.publish", new_callable=AsyncMock)
def test_send_command_redis_failure(mock_publish):
    """Testa se a API lida graciosamente com falhas internas do servidor Redis."""
    # Simula um erro catastrófico de conexão lançando uma Exceção
    mock_publish.side_effect = Exception("Connection to Redis lost!")
    
    payload = {"tag": "Act_Bases_Start", "value": True}
    response = client.post("/api/commands", json=payload)
    
    # Deve devolver 500 Internal Server Error, e não quebrar a aplicação
    assert response.status_code == 500
    assert "Connection to Redis lost!" in response.json()["detail"]

def test_send_command_invalid_schemas():
    """Testa se a segurança/validação da API bloqueia payloads incorretos."""
    # 1. Falta a propriedade 'value'
    response_missing = client.post("/api/commands", json={"tag": "Act_Bases_Start"})
    assert response_missing.status_code == 422 # Unprocessable Entity
    
    # 2. Body completamente vazio
    response_empty = client.post("/api/commands", json={})
    assert response_empty.status_code == 422

# ==========================================
# TESTES DE WEBSOCKETS (TEMPO REAL)
# ==========================================
@patch("src.backend_api.api.websockets.redis_client.pubsub")
def test_telemetry_websocket(mock_pubsub_factory):
    """
    Testa a conexão WebSocket simulando um cliente (Navegador).
    Verifica se a API consegue retransmitir as mensagens do Redis para o cliente.
    """
    # 1. Configurar um PubSub falso
    mock_pubsub = MagicMock()
    
    # 🌟 CORREÇÃO: Transformamos os métodos bloqueantes em AsyncMocks!
    mock_pubsub.subscribe = AsyncMock()
    mock_pubsub.unsubscribe = AsyncMock()
    mock_pubsub.close = AsyncMock()
    
    # Corrotina falsa que vai ser chamada pelo 'await pubsub.get_message()'
    async def mock_get_message(*args, **kwargs):
        # Simula uma mensagem chegando do PLC Worker
        fake_data = '{"tags": {"Display_Lids_Counter": 42}}'
        return {'type': 'message', 'data': fake_data}
        
    mock_pubsub.get_message = mock_get_message
    mock_pubsub_factory.return_value = mock_pubsub

    # 2. Conectar ao WebSocket usando o cliente de testes!
    with client.websocket_connect("/ws/telemetry") as websocket:
        
        # 3. Ler o texto que o servidor nos enviou através da socket
        data = websocket.receive_text()
        
        # 4. Validar se é exatamente o que injetámos no Mock
        payload_recebido = json.loads(data)
        assert "tags" in payload_recebido
        assert payload_recebido["tags"]["Display_Lids_Counter"] == 42

    # Verifica se a API desligou o Redis corretamente ao final da conexão
    mock_pubsub.unsubscribe.assert_called_once_with("plc:telemetry")
    mock_pubsub.close.assert_called_once()