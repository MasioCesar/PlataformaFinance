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
    
    if not last_updated_str:
        return None
        
    last_updated = datetime.fromisoformat(last_updated_str)
    if datetime.now() - last_updated > timedelta(days=CACHE_VALIDITY_DAYS):
        return None
        
    return data

def update_cached_data(ticker: str, price: float, dividends_series: pd.Series):
    cache = load_cache()
    
    # Serializa Série de Dividendos para Lista de Dicts
    dividends_list = []
    if dividends_series is not None and not dividends_series.empty:
        for date, value in dividends_series.items():
            dividends_list.append({
                "date": date.strftime("%Y-%m-%d"),
                "value": float(value)
            })
            
    cache[ticker] = {
        "last_updated": datetime.now().isoformat(),
        "price": price,
        "dividends": dividends_list
    }
    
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
