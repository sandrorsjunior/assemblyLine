from src.plc_worker.services.DataCollectorService import DataCollectorService
from src.plc_worker.Models.PlcModel import Tag

class TestDataCollectorService:
    """Suíte de testes responsável por validar a orquestração e regras de negócio."""

    # Note que agora adicionamos o `mock_broker` aqui nos argumentos
    def test_ciclo_leitura_com_sucesso(self, mock_plc, memory_db, mock_broker, sample_tags):
        """Verifica se o serviço consegue ler do CLP simulado e salvar no Banco em Memória."""
        
        def mock_read_tag_behavior(tag: Tag):
            if tag.tipo == 'bool':
                return True 
            if tag.tipo == 'dint':
                return 150  
            return None
        
        mock_plc.read_tag.side_effect = mock_read_tag_behavior
        
        # 2. Instancia o serviço com o broker falso
        service = DataCollectorService(
            plc_client=mock_plc, 
            repository=memory_db, 
            broker=mock_broker,     # <--- Nova dependência injetada aqui!
            tags=sample_tags
        )
        
        # 3. Executa um ciclo interno
        tags_salvas = service._run_collection_cycle()
        
        # 4. Validações
        assert tags_salvas == 2 
        assert mock_plc.read_tag.call_count == 2
        assert mock_broker.publish_data.call_count == 1 # Verifica se enviou para o Redis!
        
        conn = memory_db._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT tag_nome, valor FROM ultimos_valores ORDER BY tag_nome")
        resultados = cursor.fetchall()
        
        assert len(resultados) == 2

    # Adicionado o mock_broker também aqui
    def test_ignora_erros_leitura(self, mock_plc, memory_db, mock_broker, sample_tags):
        """Verifica se o ciclo ignora o salvamento caso a leitura falhe (retorne None)."""
        
        mock_plc.read_tag.return_value = None
        
        # Argumentos nomeados ajudam a evitar erros de posição
        service = DataCollectorService(
            plc_client=mock_plc, 
            repository=memory_db, 
            broker=mock_broker, 
            tags=sample_tags
        )
        
        tags_salvas = service._run_collection_cycle()
        
        assert tags_salvas == 0
        
        conn = memory_db._get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT count(*) FROM ultimos_valores")
        qtd = cursor.fetchone()[0]
        
        assert qtd == 0