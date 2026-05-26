import sys
import os
import pytest
from unittest.mock import AsyncMock

# ==========================================
# FIX DO PYTHONPATH PARA MONOREPO
# ==========================================
# Precisamos subir 3 níveis para chegar à raiz do projeto (assemblyLine/)
# Nível 1: de tests/ para backend_api/
# Nível 2: de backend_api/ para src/
# Nível 3: de src/ para assemblyLine/
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

# ==========================================
# MOCK DE VARIÁVEIS DE AMBIENTE GLOBAIS
# ==========================================
# Previne o erro "Redis URL must specify one of the following schemes"
# Injetamos um URL seguro "fake" ANTES de qualquer ficheiro da API ser importado.
os.environ["REDIS_URL"] = "redis://localhost:6379/0"

# Agora que o caminho está corrigido até a raiz, podemos importar nossos módulos livremente!

@pytest.fixture
def mock_redis_publish():
    """Fixture de mock do Redis para uso global nos testes do backend"""
    return AsyncMock(return_value=1)