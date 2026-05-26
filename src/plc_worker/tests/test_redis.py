import json
import time
from unittest.mock import MagicMock

from src.plc_worker.services.CommandListener import CommandListener
from src.plc_worker.Models.PlcModel import Tag
from src.plc_worker.interfaces.IPlcClient import IPlcClient

class TestRedisAdapter:
    def test_publish_telemetry(self, redis_adapter, fake_redis_server):
        """Testa se o RedisAdapter consegue publicar dados (Leitura do CLP)."""
        # Inscrevemos o próprio teste no servidor falso para vigiar
        pubsub = fake_redis_server.pubsub()
        pubsub.subscribe("plc:telemetry")
        
        dados = {
            "timestamp": "2026-05-25T12:00:00",
            "tags": {"Sen_Bases_At_Entry": True}
        }
        
        # Executa a ação
        sucesso = redis_adapter.publish_data("plc:telemetry", dados)
        
        # Validações
        assert sucesso is True
        
        # O Redis pubsub gera uma mensagem inicial de inscrição, pulamos ela
        msg_inscricao = pubsub.get_message()
        
        # Pegamos a mensagem real
        msg_real = pubsub.get_message()
        assert msg_real is not None
        assert msg_real['type'] == 'message'
        
        payload_recebido = json.loads(msg_real['data'])
        assert payload_recebido["tags"]["Sen_Bases_At_Entry"] is True

    def test_command_listener_triggers_write(self, redis_adapter, fake_redis_server):
        """Testa se uma mensagem no Redis aciona a escrita no CLP (Listener)."""
        
        # 1. Mock do CLP e Configuração
        mock_plc = MagicMock(spec=IPlcClient)
        mock_plc.write_tag.return_value = True # Simula que a escrita deu certo
        
        tags = [Tag('Act_Bases_Start', 'bool', 0x81, byte=0, bit=2)]
        
        # 2. Inicia o CommandListener
        listener = CommandListener(mock_plc, tags)
        
        # 3. O RedisAdapter se inscreve usando o listener como callback
        thread = redis_adapter.subscribe_to_commands("plc:commands", listener.process_command)
        
        # 4. Simulamos a API WEB enviando um comando via Redis
        comando = {"tag": "Act_Bases_Start", "value": True}
        fake_redis_server.publish("plc:commands", json.dumps(comando))
        
        # Pequena pausa para a thread do pubsub ter tempo de processar
        time.sleep(0.1) 
        
        # 5. Validação MÁXIMA: Verifica se o método `write_tag` do CLP físico foi chamado!
        mock_plc.write_tag.assert_called_once()
        tag_passada, valor_passado = mock_plc.write_tag.call_args[0]
        
        assert tag_passada.nome == 'Act_Bases_Start'
        assert valor_passado is True
        
        # Limpeza
        redis_adapter.disconnect()