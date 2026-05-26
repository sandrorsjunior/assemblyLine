import json
import logging
import redis
from typing import Callable
from src.plc_worker.interfaces.IMessageBroker import IMessageBroker

class RedisAdapter(IMessageBroker):
    """Implementação do Message Broker utilizando Redis."""
    
    def __init__(self, host: str = 'localhost', port: int = 6379, db: int = 0, redis_client=None):
        # Permite injetar um cliente falso (fakeredis) para testes!
        self.client = redis_client or redis.Redis(host=host, port=port, db=db, decode_responses=True)
        self.pubsub = self.client.pubsub()
        self._thread = None
        self._logger = logging.getLogger("RedisAdapter")

    def connect(self) -> bool:
        try:
            self.client.ping()
            self._logger.info("✅ Conectado ao Redis com sucesso!")
            return True
        except redis.ConnectionError as e:
            self._logger.error(f"❌ Falha ao conectar no Redis: {e}")
            return False

    def disconnect(self) -> None:
        if self._thread:
            self._thread.stop()
        self.client.close()
        self._logger.info("Desconectado do Redis.")

    def publish_data(self, channel: str, data: dict) -> bool:
        try:
            payload = json.dumps(data)
            self.client.publish(channel, payload)
            return True
        except Exception as e:
            self._logger.error(f"Erro ao publicar no Redis: {e}")
            return False

    def subscribe_to_commands(self, channel: str, callback: Callable[[dict], None]):
        """Roda a escuta do Redis em uma thread separada para não travar o PLC."""
        def message_handler(message):
            if message and message['type'] == 'message':
                try:
                    data = json.loads(message['data'])
                    callback(data)
                except json.JSONDecodeError:
                    self._logger.error(f"Payload JSON inválido recebido no canal {channel}")

        try:
            self.pubsub.subscribe(**{channel: message_handler})
            # Inicia uma thread em background (sleep_time define o polling)
            self._thread = self.pubsub.run_in_thread(sleep_time=0.01, daemon=True)
            self._logger.info(f"🎧 Inscrito no canal: {channel}")
            return self._thread
        except Exception as e:
            self._logger.error(f"Erro ao assinar canal {channel}: {e}")
            return None