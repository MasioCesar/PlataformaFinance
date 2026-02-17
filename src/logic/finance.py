
import math

def calculate_average_price(transactions):
    """
    Calculates the weighted average price of the current portfolio position.
    :param transactions: List of dicts with keys 'type' ('C'/'V'), 'qty', 'price', 'costs'
    :return: Average Price (float) or 0.0 if empty/closed
    """
    total_qty = 0
    total_cost = 0.0

    for t in transactions:
        qty = float(t['qty'])
        price = float(t['price'])
        costs = float(t.get('costs', 0.0))
        
        if t['type'] == 'C':
            # Buy: Increases quantity and total cost (including fees)
            total_cost += (qty * price) + costs
            total_qty += qty
        elif t['type'] == 'V':
            # Sell: Decreases quantity, keeps average price constant
            # Formula: New Total Cost = Old Avg Price * New Qty
            if total_qty > 0:
                avg_price = total_cost / total_qty
                total_qty -= qty
                total_cost = avg_price * total_qty
            else:
                # Should not happen in consistent data, but handle safely
                total_qty = 0
                total_cost = 0.0

    if total_qty <= 0:
        return 0.0
    
    return total_cost / total_qty

def calculate_graham_valuation(lpa, vpa):
    """
    Calculates the Graham Fair Value: sqrt(22.5 * LPA * VPA)
    """
    try:
        product = 22.5 * float(lpa) * float(vpa)
        if product < 0:
            return 0.0
        return math.sqrt(product)
    except Exception:
        return 0.0

def calculate_gordon_valuation(dividend_yield_expected, current_price, k=0.06):
    """
    Standard Gordon Model.
    """
    try:
        # Not fully implemented/used in current flow, relying on derived version
        pass
    except:
        return 0.0

def calculate_gordon_valuation_derived(lpa, payout, k=0.06):
    """
    Calculates Gordon Valuation deriving Dividend from LPA * Payout.
    P = (LPA * Payout) / k
    """
    try:
        dividend = float(lpa) * float(payout)
        if k == 0: return 0.0
        return dividend / k
    except:
        return 0.0

def calculate_bazin_valuation(dividend_yield_decimal, k=0.06):
    """
    Calculates Bazin Fair Price based on Dividend Yield.
    Standard Bazin: Price = Dividend / 0.06
    (This is mathematically equivalent to Gordon with g=0).
    If we only have the Yield Ratio (e.g., 0.08), we cannot calculate a Price Target
    without knowing the absolute Dividend amount.
    
    However, if we are passed the DIVIDEND AMOUNT directly in the first argument,
    then Price = DividendAmount / 0.06.
    
    Let's assume the caller passes the Dividend Amount (R$).
    """
    try:
        dividend_amount = float(dividend_yield_decimal)
        if k == 0: return 0.0
        return dividend_amount / k 
    except:
        return 0.0

def get_recommendation(current_price, ceiling_price, avg_price):
    """
    Returns text recommendation based on current price vs ceiling and average price.
    """
    if current_price is None or ceiling_price is None:
        return "N/A"
        
    try:
        current_price = float(current_price)
        ceiling_price = float(ceiling_price)
        avg_price = float(avg_price)
    except:
        return "Erro"

    if ceiling_price <= 0:
        return "⛔ Teto Zero/Inválido"

    if current_price < ceiling_price and current_price < avg_price:
        return "🔥 COMPRA FORTE: Abaixo do teto e baixando PM."
    elif current_price < ceiling_price:
        return "✅ COMPRA: Com margem de segurança."
    else:
        return "✋ AGUARDAR: Acima do teto."
