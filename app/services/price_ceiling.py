from app.data.market_data import get_stock_dividends, get_current_price
from app.domain.bazin import calculate_average_dpa, calculate_ceiling_price, calculate_safety_margin

def get_bazin_analysis(ticker: str, desired_yield: float) -> dict:
    dividends_series = get_stock_dividends(ticker, years=5)
    
    if dividends_series.empty:
        return {
            "success": False,
            "message": "Não foi possível obter dividendos no momento (fonte externa instável).",
            "data": {}
        }
        
    dpa_by_year = dividends_series.groupby(dividends_series.index.year).sum()
    dpa_values = dpa_by_year.values.tolist()
    
    avg_dpa = calculate_average_dpa(dpa_values)
    ceiling_price = calculate_ceiling_price(avg_dpa, desired_yield)
    current_price = get_current_price(ticker)
    margin = calculate_safety_margin(ceiling_price, current_price)
    
    return {
        "success": True,
        "ticker": ticker,
        "data": {
            "current_price": current_price,
            "avg_dpa": avg_dpa,
            "ceiling_price": ceiling_price,
            "margin": margin,
            "dividends_history": dividends_series
        }
    }
