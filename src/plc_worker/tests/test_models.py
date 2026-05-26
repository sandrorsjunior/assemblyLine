from datetime import datetime
from src.plc_worker.Models.PlcModel import TagValue

class TestPlcModels:
    """Suíte de testes responsável por validar a lógica de Domínio/Modelos."""

    def test_tag_value_auto_timestamp(self):
        """Testa se o Model TagValue gera um timestamp automaticamente caso não seja fornecido."""
        tv = TagValue(tag_nome='Sensor_Teste', valor=True, tipo='bool')
        
        assert tv.timestamp is not None
        assert isinstance(tv.timestamp, datetime)
        assert tv.tag_nome == 'Sensor_Teste'