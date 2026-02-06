import json
import os
import pandas as pd
from datetime import datetime, timedelta

CACHE_FILE = "market_cache.json"
CACHE_VALIDITY_DAYS = 3

def load_cache() -> dict:
    if not os.path.exists(CACHE_FILE):
        return {}
    
    try:
        with open(CACHE_FILE, 'r') as f:
            return json.load(f)
    except:
        return {}

def save_cache(cache_data: dict):
    try:
        with open(CACHE_FILE, 'w') as f:
            json.dump(cache_data, f, indent=4)
    except:
        pass

def get_cached_data(ticker: str) -> dict:
    cache = load_cache()
    if ticker not in cache:
        return None
        
    data = cache[ticker]
    last_updated_str = data.get("last_updated")
    
    # Se tiver fundamentals recente mas price velho, ainda queremos os dados?
    # Por enquanto mantemos a lógica original: se o "last_updated" (geral) for muito velho, retorna None.
    # O ideal seria verificar validade por campo, mas vamos manter simples.
    
    if not last_updated_str:
        return None
        
    last_updated = datetime.fromisoformat(last_updated_str)
    if datetime.now() - last_updated > timedelta(days=CACHE_VALIDITY_DAYS):
        return None
        
    return data

def update_cached_data(ticker: str, price: float, dividends_series: pd.Series):
    """
    Updates price and dividends, overwriting these specific fields but preserving others if possible?
    Current implementation overwrites EVERYTHING.
    Refactoring to preserve other keys (like fundamentals).
    """
    cache = load_cache()
    
    # Serializa Série de Dividendos para Lista de Dicts
    dividends_list = []
    if dividends_series is not None and not dividends_series.empty:
        for date, value in dividends_series.items():
            dividends_list.append({
                "date": date.strftime("%Y-%m-%d"),
                "value": float(value)
            })
    
    # Preserve existing data if any
    existing = cache.get(ticker, {})
    
    existing["last_updated"] = datetime.now().isoformat()
    existing["price"] = price
    existing["dividends"] = dividends_list
    
    cache[ticker] = existing
    save_cache(cache)

def update_cached_data_full(ticker: str, updates: dict):
    """
    Merges 'updates' dict into the existing cache entry for 'ticker'.
    This allows updating only 'fundamentals' without touching 'price' or 'dividends'.
    """
    cache = load_cache()
    
    if ticker not in cache:
        cache[ticker] = {}
        
    # Merge
    cache[ticker].update(updates)
    
    save_cache(cache)

def get_dividends_from_cache(data: dict) -> pd.Series:
    if not data or "dividends" not in data:
        return pd.Series(dtype=float)
        
    div_list = data["dividends"]
    dates = []
    values = []
    
    for item in div_list:
        dates.append(pd.Timestamp(item["date"]))
        values.append(item["value"])
        
    return pd.Series(values, index=dates).sort_index()
