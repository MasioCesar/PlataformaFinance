import json
import os
import logging
from datetime import datetime
from threading import Lock

logger = logging.getLogger(__name__)

STOCKS_DB_FILE = "stocks_database.json"
CHARTS_DB_FILE = "stocks_price_chart.json"
_db_lock = Lock()

class StockDatabase:
    """
    Gerencia dois bancos JSON:
    - stocks_database.json: dados completos da acao e analises
    - stocks_price_chart.json: series historicas para grafico
    Thread-safe com lock para escritas.
    """
    def __init__(self, stocks_path: str = STOCKS_DB_FILE, charts_path: str = CHARTS_DB_FILE):
        self.stocks_path = stocks_path
        self.charts_path = charts_path
        self._ensure_db_files()

    def _ensure_db_files(self):
        if not os.path.exists(self.stocks_path):
            with open(self.stocks_path, 'w', encoding='utf-8') as f:
                json.dump({"updated_at": None, "stocks": {}}, f)
        if not os.path.exists(self.charts_path):
            with open(self.charts_path, 'w', encoding='utf-8') as f:
                json.dump({"updated_at": None, "charts": {}}, f)

    def _load_stocks_db(self):
        with _db_lock:
            try:
                with open(self.stocks_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {"updated_at": None, "stocks": {}}

    def _load_charts_db(self):
        with _db_lock:
            try:
                with open(self.charts_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except json.JSONDecodeError:
                return {"updated_at": None, "charts": {}}

    def load(self):
        return self._load_stocks_db()

    def save_stock(self, ticker: str, data: dict):
        with _db_lock:
            try:
                with open(self.stocks_path, 'r', encoding='utf-8') as f:
                    db = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                db = {"updated_at": None, "stocks": {}}

            # Atualiza o ticker específico
            db["stocks"][ticker] = data
            db["updated_at"] = datetime.now().isoformat()

            with open(self.stocks_path, 'w', encoding='utf-8') as f:
                json.dump(db, f, indent=2, ensure_ascii=False)

    def save_chart(self, ticker: str, chart_data: list):
        with _db_lock:
            try:
                with open(self.charts_path, 'r', encoding='utf-8') as f:
                    db = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                db = {"updated_at": None, "charts": {}}

            db["charts"][ticker] = chart_data
            db["updated_at"] = datetime.now().isoformat()

            with open(self.charts_path, 'w', encoding='utf-8') as f:
                json.dump(db, f, indent=2, ensure_ascii=False)

    def save_stock_bundle(self, ticker: str, stock_data: dict, chart_data: list):
        self.save_stock(ticker, stock_data)
        self.save_chart(ticker, chart_data)

    def get_stock(self, ticker: str):
        db = self._load_stocks_db()
        return db["stocks"].get(ticker)

    def get_chart(self, ticker: str):
        db = self._load_charts_db()
        return db["charts"].get(ticker, [])

    def get_all_stocks(self):
        db = self._load_stocks_db()
        return db["stocks"]

    def get_all_charts(self):
        db = self._load_charts_db()
        return db["charts"]

    def update_stock_fields(self, ticker: str, updates: dict):
        with _db_lock:
            try:
                with open(self.stocks_path, 'r', encoding='utf-8') as f:
                    db = json.load(f)
            except (FileNotFoundError, json.JSONDecodeError):
                db = {"updated_at": None, "stocks": {}}

            if ticker not in db["stocks"]:
                db["stocks"][ticker] = {}
            
            # Merge updates
            db["stocks"][ticker].update(updates)
            
            # Mantém updated_at global
            db["updated_at"] = datetime.now().isoformat()

            with open(self.stocks_path, 'w', encoding='utf-8') as f:
                json.dump(db, f, indent=2, ensure_ascii=False)
