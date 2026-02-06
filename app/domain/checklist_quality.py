from app.domain.models import Fundamentals

def evaluate_checklist(f: Fundamentals) -> dict:
    """
    Estratégia 1: Checklist Fundamentalista
    
    Regras:
    - ROE > 15%
    - Margem Líquida > 10%
    - Dívida / EBITDA < 2
    - Lucro Crescente
    - Receita Crescente
    
    Retorna um dicionário com os detalhes da avaliação.
    """
    if not f.data_valida:
        return {"error": "Dados insuficientes"}
        
    criterios = [
        {"nome": "ROE > 15%", "atendido": f.roe > 0.15, "valor": f"{f.roe:.1%}"},
        {"nome": "Margem Líq. > 10%", "atendido": f.margem_liquida > 0.10, "valor": f"{f.margem_liquida:.1%}"},
        {"nome": "Dív/EBITDA < 2", "atendido": f.divida_ebitda < 2.0, "valor": f"{f.divida_ebitda:.2f}x"},
        {"nome": "Lucro Crescente 5y", "atendido": f.lucro_crescente, "valor": "Sim" if f.lucro_crescente else "Não"},
        {"nome": "Receita Crescente 5y", "atendido": f.receita_crescente, "valor": "Sim" if f.receita_crescente else "Não"},
    ]
    
    score = sum(1 for c in criterios if c["atendido"])
    
    if score == 5:
        classificacao = "Excelente (5/5)"
        cor = "green"
    elif score >= 3:
        classificacao = "Aceitável (3-4/5)"
        cor = "yellow"
    else:
        classificacao = "Fraca (≤2/5)"
        cor = "red"
        
    return {
        "nome": "Checklist Fundamentalista",
        "score": score,
        "max_score": 5,
        "classificacao": classificacao,
        "cor": cor,
        "detalhes": criterios
    }
