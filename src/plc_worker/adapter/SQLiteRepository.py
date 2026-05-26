import logging
import sqlite3
from typing import List

from src.plc_worker.Models.PlcModel import TagValue
from src.plc_worker.interfaces.IDatabaseRepository import IDatabaseRepository


class SQLiteRepository(IDatabaseRepository):
    """Implementação concreta do repositório usando SQLite."""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._logger = logging.getLogger("SQLiteRepo")

    def _get_connection(self):
        return sqlite3.connect(self.db_path)

    def initialize(self) -> None:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS dados_historicos (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        tag_nome TEXT NOT NULL,
                        valor TEXT NOT NULL,
                        tipo TEXT NOT NULL
                    )
                ''')
                cursor.execute('''
                    CREATE TABLE IF NOT EXISTS ultimos_valores (
                        tag_nome TEXT PRIMARY KEY,
                        valor TEXT NOT NULL,
                        timestamp TEXT NOT NULL,
                        tipo TEXT NOT NULL
                    )
                ''')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON dados_historicos(timestamp)')
                cursor.execute('CREATE INDEX IF NOT EXISTS idx_tag_nome ON dados_historicos(tag_nome)')
                conn.commit()
            self._logger.info("Banco de dados inicializado com sucesso.")
        except Exception as e:
            self._logger.error(f"Erro ao inicializar banco: {e}")

    def save_tag_value(self, tag_value: TagValue) -> bool:
        try:
            with self._get_connection() as conn:
                cursor = conn.cursor()
                ts_iso = tag_value.timestamp.isoformat()
                val_str = str(tag_value.valor)
                
                cursor.execute('''
                    INSERT INTO dados_historicos (timestamp, tag_nome, valor, tipo)
                    VALUES (?, ?, ?, ?)
                ''', (ts_iso, tag_value.tag_nome, val_str, tag_value.tipo))
                
                cursor.execute('''
                    INSERT OR REPLACE INTO ultimos_valores (tag_nome, valor, timestamp, tipo)
                    VALUES (?, ?, ?, ?)
                ''', (tag_value.tag_nome, val_str, ts_iso, tag_value.tipo))
                conn.commit()
            return True
        except Exception as e:
            self._logger.error(f"Erro ao salvar {tag_value.tag_nome}: {e}")
            return False

    def get_latest_values(self) -> List[TagValue]:
        # Implementação para o Front-end/Web Platform consultar o estado atual
        return []
