from src.services.DataCollectorService import DataCollectorService
from src.Models.PlcModel import Tag

class TestDataCollectorService:
    """Suíte de testes responsável por validar a orquestração e regras de negócio."""

    def test_ciclo_leitura_com_sucesso(self, mock_plc, memory_db, sample_tags):
        """Verifica se o serviço consegue ler do CLP simulado e salvar no Banco em Memória."""
        
        # 1. Configura o comportamento do falso CLP
        def mock_read_tag_behavior(tag: Tag):
            if tag.tipo == 'bool':
                return True 
            if tag.tipo == 'dint':
                return 150  
            return None
        
        mock_plc.read_tag.side_effect = mock_read_tag_behavior
        
        # 2. Instancia o serviço
        service = DataCollectorService(
            plc_client=mock_plc, 
            repository=memory_db, 
            tags=sample_tags
        )
        
        # 3. Executa um ciclo interno
        tags_salvas = service._run_collection_cycle()
        
        # 4. Validações
        assert tags_salvas == 2 
        assert mock_plc.read_tag.call_count == 2
        
        conn = memory_db._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT tag_nome, valor FROM ultimos_valores ORDER BY tag_nome")
        resultados = cursor.fetchall()
        
        assert len(resultados) == 2
        assert resultados[0] == ('Contador_Pecas', '150')
        assert resultados[1] == ('Sensor_Entrada', 'True')

    def test_ignora_erros_leitura(self, mock_plc, memory_db, sample_tags):
        """Verifica se o ciclo ignora o salvamento caso a leitura falhe (retorne None)."""
        
        # Simula que a leitura falhou 
        mock_plc.read_tag.return_value = None
        
        service = DataCollectorService(mock_plc, memory_db, sample_tags)
        tags_salvas = service._run_collection_cycle()
        
        # Não deve ter salvo nenhuma tag
        assert tags_salvas == 0
        
        conn = memory_db._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT count(*) FROM ultimos_valores")
        qtd = cursor.fetchone()[0]
        
        assert qtd == 0