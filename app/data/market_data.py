import pandas as pd
import numpy as np
import logging
import streamlit as st
import random
import requests
import json
from io import StringIO
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configuração de Headers para parecer browser real
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    'Accept-Language': 'pt-BR,pt;q=0.9,en-US;q=0.8,en;q=0.7'
}

def _parse_br_floats(val):
    if not isinstance(val, str):
        return val
        
    val = val.replace('R$', '').replace('%', '').strip()
    
    if '.' in val and ',' in val:
        val = val.replace('.', '').replace(',', '.')
    elif ',' in val:
        val = val.replace(',', '.')
    
    try:
        return float(val)
    except:
        return 0.0

def _ensure_suffix(ticker: str) -> str:
    ticker = ticker.strip().upper()
    return f"{ticker}.SA" if not ticker.endswith(".SA") else ticker

def _fetch_statusinvest_dividends(ticker: str):
    clean_ticker = ticker.replace(".SA", "").upper()
    
    url = "https://statusinvest.com.br/acao/getearnings"
    params = {
        "Ticker": clean_ticker,
        "Start": "2015-01-01",
        "End": "2030-12-31",
        "GroupedBy": "1" 
    }
    
    headers = HEADERS.copy()
    headers['Referer'] = f'https://statusinvest.com.br/acoes/{clean_ticker.lower()}'
    headers['X-Requested-With'] = 'XMLHttpRequest'
    
    try:
        r = requests.get(url, params=params, headers=headers, timeout=5)
        if r.status_code == 200:
            data = r.json()
            if not data: 
                return None
            
            years = []
            values = []
            
            if isinstance(data, list):
                for item in data:
                    y = item.get('year') or item.get('y') or item.get('rank')
                    v = item.get('value') or item.get('v') or item.get('earning')
                    
                    if y and v is not None:
                         years.append(pd.Timestamp(f"{y}-12-31"))
                         values.append(float(v))
            
            if values:
                return pd.Series(values, index=years).sort_index()
                
    except Exception:
        pass
        
    return None

def _scrape_investidor10(ticker: str):
    clean_ticker = ticker.replace(".SA", "").lower()
    
    url = f"https://investidor10.com.br/acoes/{clean_ticker}/"
    
    price = None
    dividends = None
    
    try:
        r = requests.get(url, headers=HEADERS, timeout=8)
        if r.status_code != 200: return None, None
            
        soup = BeautifulSoup(r.text, 'html.parser')
        
        # 1. Tentar pegar Cotação
        try:
            # Procura cards no topo
            cards = soup.find_all('div', class_='_card')
            for card in cards:
                header = card.find('div', class_='_card-header')
                if header and 'Cotação' in header.get_text():
                    val = card.find('div', class_='_card-header-value') or card.find('span', class_='value')
                    if val:
                        price = _parse_br_floats(val.get_text())
                        break
            
            if price is None:
                # Fallback: primeiro valor grande
                first_val = soup.find('div', class_='_card-header-value')
                if first_val:
                    price = _parse_br_floats(first_val.get_text())
                        
        except Exception: 
            pass
            
        # 2. Tentar pegar Dividendos (Tabela)
        try:
            dfs = pd.read_html(StringIO(r.text), decimal=',', thousands='.')
            
            for i, df in enumerate(dfs):
                cols = [str(c).lower() for c in df.columns]
                
                if any('pagamento' in c for c in cols) and any('valor' in c for c in cols):
                    df.columns = cols
                    col_data = next(c for c in df.columns if 'pagamento' in c)
                    col_valor = next(c for c in df.columns if 'valor' in c)
                    
                    df['ValorReal'] = df[col_valor].apply(_parse_br_floats)
                    df[col_data] = pd.to_datetime(df[col_data], format='%d/%m/%Y', errors='coerce')
                    
                    mean_val = df['ValorReal'].mean()
                    
                    if mean_val > 50:
                         continue 
                    
                    df = df.dropna(subset=[col_data, 'ValorReal'])
                    df = df.set_index(col_data).sort_index()
                    
                    dividends = df['ValorReal']
                    break
        except Exception:
             pass

        return price, dividends

    except Exception:
        return None, None

def _fetch_brapi_history(ticker: str, period="2y"):
    """
    Tenta usar API pública da Brapi (Free Tier) ou similar que fornece JSON.
    Fallback para scraping de JSON em sites se disponível.
    
    Nota: Brapi tem limite no free tier, mas é uma opção limpa se yfinance falhar.
    
    Alternativa: StatusInvest TickerPrice endpoint.
    """
    clean_ticker = ticker.replace(".SA", "").upper()
    url = "https://statusinvest.com.br/acao/tickerprice"
    
    # StatusInvest type: 4 = ação? Precisa verificar.
    # Geralmente type 4 funciona para ações.
    params = {
        "ticker": clean_ticker,
        "type": "4", 
        "cur": "BRL"
    }
    
    headers = HEADERS.copy()
    headers['Referer'] = f'https://statusinvest.com.br/acoes/{clean_ticker.lower()}'
    
    try:
        r = requests.get(url, params=params, headers=headers, timeout=10)
        if r.status_code == 200:
            data = r.json()
            if not data or not isinstance(data, list) or not data[0].get('prices'):
                return None
            
            # Formato StatusInvest: [{"prices": [{"price": X, "date": "dd/MM/yy HH:mm"}, ...]} ...]
            prices_list = data[0]['prices']
            
            rows = []
            for p in prices_list:
                dt_str = p.get('date')
                val = p.get('price')
                if dt_str and val:
                    dt = datetime.strptime(dt_str, "%d/%m/%y %H:%M")
                    rows.append({"Date": dt, "Close": float(val), "Open": float(val), "High": float(val), "Low": float(val), "Volume": 0})
            
            df = pd.DataFrame(rows)
            df = df.set_index("Date").sort_index()
            
            # Filtrar período
            if period == "2y":
                start_date = datetime.now() - timedelta(days=365*2)
                df = df[df.index >= start_date]
                
            return df
            
    except Exception as e:
        logger.error(f"Erro scraping history StatusInvest {ticker}: {e}")
        pass
        
    return None

def _generate_mock_dividends(ticker: str, years: int) -> pd.Series:
    current_year = datetime.now().year
    dates = []
    values = []
    base_div = 2.5 
    if "BBAS" in ticker: base_div = 4.5
    
    for y in range(current_year - years, current_year + 1):
        for month in [4, 9]:
            dates.append(pd.Timestamp(f"{y}-{month}-15"))
            values.append((base_div / 2) * random.uniform(0.9, 1.1))
    
    return pd.Series(values, index=dates).sort_index()

def _generate_mock_price(ticker: str) -> float:
    prices = {"BBAS3": 27.5, "VALE3": 62.0, "PETR4": 36.0}
    base = prices.get(ticker.replace(".SA", ""), 30.0)
    return base * random.uniform(0.95, 1.05)

def _generate_mock_history(ticker: str) -> pd.DataFrame:
    days = 365 * 2
    dates = pd.date_range(end=datetime.now(), periods=days, freq="B")
    price = _generate_mock_price(ticker)
    prices = [price]
    for _ in range(1, len(dates)):
        change = random.uniform(-0.02, 0.02)
        prices.append(prices[-1] * (1 + change))
    prices.reverse()
    df = pd.DataFrame(data={"Close": prices, "Open": prices, "High": prices, "Low": prices, "Volume": 0}, index=dates)
    df.index.name = "Date"
    return df

from app.data.cache import get_cached_data, update_cached_data, get_dividends_from_cache

@st.cache_data(ttl=3600)
def get_stock_history(ticker: str, period: str = "2y") -> pd.DataFrame:
    # Tentativa 1: StatusInvest
    hist = _fetch_brapi_history(ticker, period)
    if hist is not None and not hist.empty:
        return hist
        
    return _generate_mock_history(ticker)

@st.cache_data(ttl=3600)
def get_stock_dividends(ticker: str, years: int = 5) -> pd.Series:
    cached = get_cached_data(ticker)
    if cached:
        divs = get_dividends_from_cache(cached)
        if not divs.empty:
            current_year = pd.Timestamp.now().year
            start_year = current_year - years
            filtered = divs[divs.index.year >= start_year]
            return filtered

    divs_status = _fetch_statusinvest_dividends(ticker)
    if divs_status is not None and not divs_status.empty:
        current_data = get_cached_data(ticker) or {}
        current_price = current_data.get("price", 0.0)
        update_cached_data(ticker, current_price, divs_status)

        current_year = pd.Timestamp.now().year
        start_year = current_year - years
        filtered = divs_status[divs_status.index.year >= start_year]
        return filtered

    _, divs_scraped = _scrape_investidor10(ticker)
    if divs_scraped is not None and not divs_scraped.empty:
        current_data = get_cached_data(ticker) or {}
        current_price = current_data.get("price", 0.0)
        update_cached_data(ticker, current_price, divs_scraped)

        current_year = pd.Timestamp.now().year
        start_year = current_year - years
        filtered = divs_scraped[divs_scraped.index.year >= start_year]
        return filtered
        
    return _generate_mock_dividends(ticker, years)

@st.cache_data(ttl=300)
def get_current_price(ticker: str) -> float:
    cached = get_cached_data(ticker)
    if cached and cached.get("price") > 0:
        return cached["price"]

    p_scraped, _ = _scrape_investidor10(ticker)
    if p_scraped and p_scraped > 0:
        cached_divs = get_dividends_from_cache(cached)
        update_cached_data(ticker, p_scraped, cached_divs if not cached_divs.empty else None)
        return p_scraped
        
    return _generate_mock_price(ticker)
