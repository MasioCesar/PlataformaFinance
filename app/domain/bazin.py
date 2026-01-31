from typing import List

def calculate_average_dpa(dividends: List[float]) -> float:
    if not dividends:
        return 0.0
    return sum(dividends) / len(dividends)

def calculate_ceiling_price(average_dpa: float, desired_yield: float) -> float:
    if desired_yield <= 0:
        return 0.0
    
    yield_decimal = desired_yield / 100.0
    return average_dpa / yield_decimal

def calculate_safety_margin(ceiling_price: float, current_price: float) -> float:
    if current_price <= 0:
        return 0.0
        
    return (ceiling_price - current_price) / current_price
