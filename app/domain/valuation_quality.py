from app.domain.models import Fundamentals

MAX_SCORE = 4


def _classify(score: int) -> tuple[str, str]:
    if score == MAX_SCORE:
        return "Mui. Barata", "green"
    if score >= 2:
        return "Preco Justo", "yellow"
    return "Cara", "red"


def evaluate_valuation(f: Fundamentals) -> dict:
    pl = getattr(f, "pl", None)
    pvp = getattr(f, "pvp", None)
    dy = getattr(f, "dividend_yield", None)
    evebitda = getattr(f, "evebitda", None)

    criterios = [
        {
            "nome": "P/L (3 a 15)",
            "atendido": pl is not None and 3 <= pl <= 15,
            "valor": f"{pl:.2f}" if pl is not None else "N/A",
        },
        {
            "nome": "P/VP (0.5 a 2.0)",
            "atendido": pvp is not None and 0.5 <= pvp <= 2.0,
            "valor": f"{pvp:.2f}" if pvp is not None else "N/A",
        },
        {
            "nome": "Div. Yield > 6%",
            "atendido": dy is not None and dy > 0.06,
            "valor": f"{dy:.1%}" if dy is not None else "N/A",
        },
        {
            "nome": "EV/EBITDA < 10",
            "atendido": evebitda is not None and evebitda < 10,
            "valor": f"{evebitda:.2f}" if evebitda is not None else "N/A",
        },
    ]

    score = sum(1 for c in criterios if c["atendido"])
    classificacao, cor = _classify(score)
    return {
        "nome": "Status de Valuation",
        "score": score,
        "max_score": MAX_SCORE,
        "classificacao": classificacao,
        "cor": cor,
        "detalhes": criterios,
    }
