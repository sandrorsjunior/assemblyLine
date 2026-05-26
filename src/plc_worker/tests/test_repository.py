from src.plc_worker.Models.PlcModel import TagValue

class TestSQLiteRepository:
    """Suíte de testes responsável por validar a persistência de dados."""

    def test_salva_e_le_dados(self, memory_db):
        """Testa se o repositório salva corretamente nas tabelas de histórico e últimos valores."""
        # 1. Prepara o dado
        tv = TagValue('Sensor_Entrada', True, 'bool')
        
        # 2. Executa a ação de salvar
        sucesso = memory_db.save_tag_value(tv)
        assert sucesso is True
        
        # 3. Verifica se realmente foi para o banco de dados
        conn = memory_db._get_connection()
        cursor = conn.cursor()
        
        # Verifica tabela de histórico
        cursor.execute("SELECT tag_nome, valor FROM dados_historicos WHERE tag_nome='Sensor_Entrada'")
        row_historico = cursor.fetchone()
        assert row_historico is not None
        assert row_historico[0] == 'Sensor_Entrada'
        assert row_historico[1] == 'True'
        
        # Verifica tabela de últimos valores
        cursor.execute("SELECT valor FROM ultimos_valores WHERE tag_nome='Sensor_Entrada'")
        row_ultimo = cursor.fetchone()
        assert row_ultimo[0] == 'True'