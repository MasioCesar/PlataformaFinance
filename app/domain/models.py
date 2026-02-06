from dataclasses import dataclass
from typing import Optional

@dataclass
class Fundamentals:
    """
    Representa os dados fundamentalistas de uma empresa para análise de qualidade.
    """
    roe: float
    margem_liquida: float
    divida_ebitda: float
    lucro_crescente: bool
    receita_crescente: bool
    
    # Campos adicionais para Piotroski e análises futuras
    roa: Optional[float] = None
    fluxo_caixa_operacional: Optional[float] = None
    lucro_liquido: Optional[float] = None
    divida_diminuindo: Optional[bool] = None
    liquidez_corrente_crescente: Optional[bool] = None
    diluicao: Optional[bool] = None
    margem_bruta_crescente: Optional[bool] = None
    giro_ativos_crescente: Optional[bool] = None

    # Campos para Valuation Quality
    pl: Optional[float] = None
    pvp: Optional[float] = None
    dividend_yield: Optional[float] = None
    evebitda: Optional[float] = None
    
    # Campo auxiliar para evitar erros em casos de dados faltantes
    data_valida: bool = True
