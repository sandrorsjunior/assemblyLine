import redis.asyncio as redis
import os

# 1. Pega o valor (seja do .env, do export do terminal, ou o padrão)
raw_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
# 2. BULLETPROOFING: Remove espaços vazios ou aspas duplas/simples acidentais
REDIS_URL = raw_url.strip(" '\"")

# 3. Agora é 100% seguro tentar a conexão
redis_client = redis.from_url(REDIS_URL, decode_responses=True)

async def get_redis():
    """Função utilitária (Dependency) para injetar o Redis nas rotas se necessário."""
    return redis_client