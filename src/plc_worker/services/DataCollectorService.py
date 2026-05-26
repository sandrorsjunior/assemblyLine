import time
import logging
from datetime import datetime
from typing import List

from src.plc_worker.interfaces.IPlcClient import IPlcClient
from src.plc_worker.interfaces.IDatabaseRepository import IDatabaseRepository
from src.plc_worker.interfaces.IMessageBroker import IMessageBroker
from src.plc_worker.Models.PlcModel import Tag, TagValue

class DataCollectorService:
    """
    Orquestrador responsável pelo loop de coleta (Leitura).
    Agora ele salva no banco E publica no Redis.
    """
    def __init__(self, 
                 plc_client: IPlcClient, 
                 repository: IDatabaseRepository, 
                 broker: IMessageBroker,
                 tags: List[Tag]):
        self.plc_client = plc_client
        self.repository = repository
        self.broker = broker
        self.tags = tags
        self.running = False
        self._logger = logging.getLogger("DataCollector")

    def start(self, interval: float):
        self.repository.initialize()
        
        if not self.plc_client.connect() or not self.broker.connect():
            self._logger.error("Falha ao iniciar dependências. Abortando.")
            return

        self.running = True
        self._logger.info(f"Coletor iniciado. Lendo {len(self.tags)} tags a cada {interval}s.")
        
        try:
            while self.running:
                inicio_ciclo = time.time()
                self._run_collection_cycle()
                
                tempo_decorrido = time.time() - inicio_ciclo
                time.sleep(max(0.0, interval - tempo_decorrido))
        except KeyboardInterrupt:
            self._logger.info("Interrupção manual solicitada.")
        finally:
            self.stop()

    def _run_collection_cycle(self) -> int:
        sucessos = 0
        telemetry_payload = {
            "timestamp": datetime.now().isoformat(),
            "tags": {}
        }

        for tag in self.tags:
            valor = self.plc_client.read_tag(tag)
            if valor is not None:
                # 1. Salva no payload do Redis
                telemetry_payload["tags"][tag.nome] = valor
                
                # 2. Salva no banco SQLite
                tag_value = TagValue(tag_nome=tag.nome, valor=valor, tipo=tag.tipo)
                if self.repository.save_tag_value(tag_value):
                    sucessos += 1

        # 3. Publica todos os dados coletados neste ciclo de uma vez só!
        if telemetry_payload["tags"]:
            self.broker.publish_data("plc:telemetry", telemetry_payload)

        return sucessos

    def stop(self):
        self.running = False
        self.plc_client.disconnect()
        self.broker.disconnect()
        self._logger.info("Coletor finalizado com segurança.")