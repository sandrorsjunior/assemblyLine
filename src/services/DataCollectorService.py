from src.interfaces.IDatabaseRepository import IDatabaseRepository
from src.interfaces.IPlcClient import IPlcClient
from src.Models.PlcModel import Tag, TagValue
from src.util.tagFactory import get_configured_tags
from typing import List
import logging
import time


class DataCollectorService:
    """
    Orquestrador responsável pelo loop de coleta.
    Recebe suas dependências via Injeção de Dependência (DI).
    """
    def __init__(self, plc_client: IPlcClient, repository: IDatabaseRepository, tags: List[Tag]):
        self.plc_client = plc_client
        self.repository = repository
        self.tags = tags
        self.running = False
        self._logger = logging.getLogger("DataCollector")

    def start(self, interval: float):
        self.repository.initialize()
        
        if not self.plc_client.connect():
            self._logger.error("Falha ao iniciar. PLC inacessível.")
            return

        self.running = True
        self._logger.info(f"Coletor iniciado. Lendo {len(self.tags)} tags a cada {interval}s.")
        
        contador_ciclos = 0
        try:
            while self.running:
                inicio_ciclo = time.time()
                sucessos = self._run_collection_cycle()
                
                contador_ciclos += 1
                if contador_ciclos % 10 == 0:
                    self._logger.info(f"Status do Ciclo: {sucessos}/{len(self.tags)} tags lidas com sucesso.")
                
                tempo_decorrido = time.time() - inicio_ciclo
                time.sleep(max(0.0, interval - tempo_decorrido))
        except KeyboardInterrupt:
            self._logger.info("Interrupção manual solicitada.")
        finally:
            self.stop()

    def _run_collection_cycle(self) -> int:
        sucessos = 0
        for tag in self.tags:
            valor = self.plc_client.read_tag(tag)
            if valor is not None:
                tag_value = TagValue(tag_nome=tag.nome, valor=valor, tipo=tag.tipo)
                if self.repository.save_tag_value(tag_value):
                    sucessos += 1
        return sucessos

    def stop(self):
        self.running = False
        self.plc_client.disconnect()
        self._logger.info("Coletor finalizado com segurança.")