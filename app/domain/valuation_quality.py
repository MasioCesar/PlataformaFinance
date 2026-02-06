from app.domain.models import Fundamentals

def evaluate_valuation(f: Fundamentals) -> dict:
    """
    Estratégia 3: Valuation (Preço Justo Relativo)
    
    Critérios:
    - P/L entre 3 e 15 (Barato mas não falido)
    - P/VP entre 0.5 e 2.0 (Desconto ou preço justo)
    - Dividend Yield > 6% (Bom pagador)
    - EV/EBITDA < 10 (Geração de caixa barata)
    """
    # Nota: Precisamos garantir que o modelo Fundamentals tenha esses campos.
    # Atualmente o modelo pode precisar de expansão se não tiver todos.
    # O user pediu para substituir. Vou assumir ou adicionar campos se faltar.
    
    # Verificando se os campos existem ou calculando-os se possível.
    # Assumindo que o scraper (app.data.fundamentals) traz esses dados.
    # Olhando fundamentals_service.py, ele mapeia de um dict 'data'.
    
    # Mockando acesso seguro aos dados extras, pois Fundamentals class pode não ter tudo explícito ainda em models.py
    # Vou checar models.py no próximo passo, mas vou escrever o código defensivo.
    
    pl = getattr(f, 'pl', None)
    pvp = getattr(f, 'pvp', None)
    dy = getattr(f, 'dividend_yield', None)
    evebitda = getattr(f, 'evebitda', None)
    
    criterios = []
    
    # Analise P/L
    passed_pl = False
    val_pl = "N/A"
    if pl is not None:
        passed_pl = 3 <= pl <= 15
        val_pl = f"{pl:.2f}"
    criterios.append({"nome": "P/L (3 a 15)", "atendido": passed_pl, "valor": val_pl})
    
    # Analise P/VP
    passed_pvp = False
    val_pvp = "N/A"
    if pvp is not None:
        passed_pvp = 0.5 <= pvp <= 2.0
        val_pvp = f"{pvp:.2f}"
    criterios.append({"nome": "P/VP (0.5 a 2.0)", "atendido": passed_pvp, "valor": val_pvp})

    # Analise DY
    passed_dy = False
    val_dy = "N/A"
    if dy is not None:
        passed_dy = dy > 0.06
        val_dy = f"{dy:.1%}"
    criterios.append({"nome": "Div. Yield > 6%", "atendido": passed_dy, "valor": val_dy})
    
    # Analise EV/EBITDA
    passed_ev = False
    val_ev = "N/A"
    if evebitda is not None:
        passed_ev = evebitda < 10
        val_ev = f"{evebitda:.2f}"
    criterios.append({"nome": "EV/EBITDA < 10", "atendido": passed_ev, "valor": val_ev})

    score = sum(1 for c in criterios if c["atendido"])
    
    if score == 4:
        classificacao = "Mui. Barata"
        cor = "green"
    elif score >= 2:
        classificacao = "Preço Justo"
        cor = "yellow"
    else:
        classificacao = "Cara"
        cor = "red"
        
    return {
        "nome": "Status de Valuation",
        "score": score,
        "max_score": 4,
        "classificacao": classificacao,
        "cor": cor,
        "detalhes": criterios
    }
