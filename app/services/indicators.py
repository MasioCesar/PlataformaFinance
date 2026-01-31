from app.utils.formatting import format_currency, format_percentage

def build_kpi_cards(analysis_result: dict) -> list:
    if not analysis_result.get("success"):
        return []
        
    data = analysis_result["data"]
    
    current_price = data["current_price"]
    ceiling_price = data["ceiling_price"]
    margin = data["margin"]
    
    current_fmt = format_currency(current_price)
    ceiling_fmt = format_currency(ceiling_price)
    margin_fmt = format_percentage(margin)
    
    return [
        {
            "label": "Preço Atual",
            "value": current_fmt,
            "delta": None
        },
        {
            "label": "Preço Teto",
            "value": ceiling_fmt,
            "delta": None
        },
        {
            "label": "Margem de Segurança",
            "value": margin_fmt,
            "delta": None,
            "is_positive": margin > 0
        }
    ]
