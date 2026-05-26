import logging
from typing import List
from src.plc_worker.interfaces.IPlcClient import IPlcClient
from src.plc_worker.Models.PlcModel import Tag

class CommandListener:
    """Serviço responsável por traduzir mensagens Web em comandos PLC."""
    
    def __init__(self, plc_client: IPlcClient, tags_config: List[Tag]):
        self.plc_client = plc_client
        # Transformamos a lista de tags em um dicionário para busca rápida
        self.tags_dict = {tag.nome: tag for tag in tags_config}
        self._logger = logging.getLogger("CommandListener")

    def process_command(self, payload: dict):
        """
        Callback que será chamado pelo RedisAdapter quando chegar mensagem.
        Espera formato: {"tag": "Nome_da_Tag", "value": true/false/123}
        """
        tag_name = payload.get("tag")
        value = payload.get("value")

        if tag_name is None or value is None:
            self._logger.warning(f"⚠️ Comando malformado ignorado: {payload}")
            return

        tag_config = self.tags_dict.get(tag_name)
        if not tag_config:
            self._logger.warning(f"⚠️ Tag '{tag_name}' não existe nas configurações. Comando ignorado.")
            return

        # Executa a escrita no CLP físico!
        sucesso = self.plc_client.write_tag(tag_config, value)
        value_read = self.plc_client.read_tag(tag_config)
        
        if sucesso:
            self._logger.info(f"⚙️ COMANDO EXECUTADO: {tag_name} = {value}")
            self._logger.info(f"🔍 VALOR LIDO APÓS ESCRITA: {tag_name} = {value_read}")
        else:
            self._logger.error(f"❌ Falha ao escrever {value} na tag {tag_name}")