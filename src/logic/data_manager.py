
import json
import os
import pandas as pd

# Define paths relative to the execution root or absolute
BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DATA_DIR = os.path.join(BASE_DIR, 'data')
PORTFOLIO_FILE = os.path.join(DATA_DIR, 'my_portfolio.json')
MARKET_FILE = os.path.join(DATA_DIR, 'market_analysis.json')

def _load_json(filepath):
    if not os.path.exists(filepath):
        return []
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []

def _save_json(filepath, data):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def load_portfolio():
    return _load_json(PORTFOLIO_FILE)

def save_portfolio_transaction(transaction):
    """
    Appends a new transaction dict to the portfolio file.
    """
    data = load_portfolio()
    data.append(transaction)
    _save_json(PORTFOLIO_FILE, data)

def load_portfolio_df():
    """
    Returns portfolio transactions as a Pandas DataFrame.
    """
    data = load_portfolio()
    if not data:
        return pd.DataFrame(columns=['date', 'ticker', 'type', 'qty', 'price', 'costs'])
    return pd.DataFrame(data)

def load_market_analysis():
    return _load_json(MARKET_FILE)

def load_market_analysis_dict():
    """
    Returns market analysis as a dict keyed by ticker for easy lookup.
    """
    data = load_market_analysis()
    return {item['ticker']: item for item in data}

def save_market_analysis_data(analysis_data):
    """
    Upserts market analysis data for a specific ticker.
    analysis_data: dict containing 'ticker', 'LPA', 'VPA', etc.
    """
    data = load_market_analysis()
    # Remove existing entry for this ticker if exists
    ticker = analysis_data['ticker']
    data = [item for item in data if item['ticker'] != ticker]
    
    # Append new data
    data.append(analysis_data)
    _save_json(MARKET_FILE, data)
