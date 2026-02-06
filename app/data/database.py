import json
import os
import logging
from datetime import datetime
from threading import Lock

logger = logging.getLogger(__name__)

DB_FILE = "stocks_database.json"
_db_lock = Lock()

class StockDatabase:
    """
    Gerencia o banco de dados JSON de ações (fundamentos e histórico).
    Thread-safe com lock para escritas.
    """
    def __init__(self, db_path=DB_FILE):
        self.db_path = db_path
        self._ensure_db()

    def _ensure_db(self):
        if not os.path.exists(self.db_path):
            with open(self.db_path, 'w') as f:
                json.dump({"updated_at": None, "stocks": {}}, f)

    def load(self):
        with _db_lock:
            try:
                with open(self.db_path, 'r') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {"updated_at": None, "stocks": {}}

    def save_stock(self, ticker: str, data: dict):
        """
        Salva ou atualiza os dados de uma ação.
        merged_data deve conter 'fundamentals', 'chart_data', 'last_update', etc.
        """
        with _db_lock:
            try:
                with open(self.db_path, 'r') as f:
                    db = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                db = {"updated_at": None, "stocks": {}}

            # Atualiza o ticker específico
            db["stocks"][ticker] = data
            db["updated_at"] = datetime.now().isoformat()

            with open(self.db_path, 'w') as f:
                json.dump(db, f, indent=2)

    def get_stock(self, ticker: str):
        db = self.load()
        return db["stocks"].get(ticker)
        
    def get_all_stocks(self):
        db = self.load()
        return db["stocks"]

    def update_stock_fields(self, ticker: str, updates: dict):
        """
        Atualiza apenas campos específicos de uma ação (ex: só o preço).
        """
        with _db_lock:
            try:
                with open(self.db_path, 'r') as f:
                    db = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                db = {"updated_at": None, "stocks": {}}

            if ticker not in db["stocks"]:
                db["stocks"][ticker] = {}
            
            # Merge updates
            db["stocks"][ticker].update(updates)
            
            # Mantém updated_at global
            db["updated_at"] = datetime.now().isoformat()

            with open(self.db_path, 'w') as f:
                json.dump(db, f, indent=2)
