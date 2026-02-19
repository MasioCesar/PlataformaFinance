from app.domain.models import Fundamentals

MAX_SCORE = 5


def _classify(score: int) -> tuple[str, str]:
    if score == MAX_SCORE:
        return "Excelente (5/5)", "green"
    if score >= 3:
        return "Aceitavel (3-4/5)", "yellow"
    return "Fraca (<=2/5)", "red"


def evaluate_checklist(f: Fundamentals) -> dict:
    if not f.data_valida:
        return {"error": "Dados insuficientes"}

    criterios = [
        {"nome": "ROE > 15%", "atendido": f.roe > 0.15, "valor": f"{f.roe:.1%}"},
        {"nome": "Margem Liq. > 10%", "atendido": f.margem_liquida > 0.10, "valor": f"{f.margem_liquida:.1%}"},
        {"nome": "Div/EBITDA < 2", "atendido": f.divida_ebitda < 2.0, "valor": f"{f.divida_ebitda:.2f}x"},
        {"nome": "Lucro Crescente 5y", "atendido": f.lucro_crescente, "valor": "Sim" if f.lucro_crescente else "Nao"},
        {"nome": "Receita Crescente 5y", "atendido": f.receita_crescente, "valor": "Sim" if f.receita_crescente else "Nao"},
    ]

    score = sum(1 for c in criterios if c["atendido"])
    classificacao, cor = _classify(score)
    return {
        "nome": "Checklist Fundamentalista",
        "score": score,
        "max_score": MAX_SCORE,
        "classificacao": classificacao,
        "cor": cor,
        "detalhes": criterios,
    }
