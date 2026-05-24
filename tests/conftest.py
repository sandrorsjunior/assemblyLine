import pytest
import sys
import os
from unittest.mock import MagicMock

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.adapter.SQLiteRepository import SQLiteRepository
from src.interfaces.IPlcClient import IPlcClient
from src.Models.PlcModel import Tag

# ==========================================
# FIXTURES GLOBAIS
# ==========================================

@pytest.fixture
def memory_db(tmp_path):
    """Cria um banco SQLite temporário no disco, isolado para cada teste e apagado no final."""
    db_file = tmp_path / "test_plc.db"
    repo = SQLiteRepository(str(db_file))
    repo.initialize()
    return repo

@pytest.fixture
def mock_plc():
    """Cria um Mock (simulacro) do CLP. Não precisa de PLCSIM rodando!"""
    plc = MagicMock(spec=IPlcClient)
    plc.connect.return_value = True
    plc.is_connected.return_value = True
    return plc

@pytest.fixture
def sample_tags():
    """Retorna uma lista de tags de exemplo para os testes."""
    return [
        Tag('Sensor_Entrada', 'bool', 0x81, byte=0, bit=0),
        Tag('Contador_Pecas', 'dint', 0x81, endereco=100, tamanho=4)
    ]