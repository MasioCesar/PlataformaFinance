import logging

from app.data.fundamentals import get_fundamentals_data
from app.domain.checklist_quality import evaluate_checklist
from app.domain.models import Fundamentals
from app.domain.valuation_quality import evaluate_valuation

logger = logging.getLogger(__name__)


def _build_quality_analysis(data: dict) -> dict:
    if not data:
        return {
            "success": False,
            "message": "Dados fundamentalistas nao disponiveis no momento.",
        }

    try:
        f = Fundamentals(
            roe=data.get("roe", 0.0),
            margem_liquida=data.get("margem_liquida", 0.0),
            divida_ebitda=data.get("divida_liquida_ebitda", 0.0),
            lucro_crescente=data.get("lucro_crescente", False),
            receita_crescente=data.get("receita_crescente", False),
            roa=data.get("roa"),
            fluxo_caixa_operacional=data.get("fluxo_caixa_operacional"),
            lucro_liquido=data.get("lucro_liquido"),
            divida_diminuindo=data.get("divida_diminuindo"),
            liquidez_corrente_crescente=data.get("liquidez_corrente_crescente"),
            diluicao=data.get("diluicao"),
            margem_bruta_crescente=data.get("margem_bruta_crescente"),
            giro_ativos_crescente=data.get("giro_ativos_crescente"),
            pl=data.get("pl"),
            pvp=data.get("pvp"),
            dividend_yield=data.get("dividend_yield"),
            evebitda=data.get("evebitda"),
        )

        return {
            "success": True,
            "strategies": {
                "checklist": evaluate_checklist(f),
                "valuation": evaluate_valuation(f),
            },
            "fundamentals_used": data,
        }
    except Exception as exc:
        logger.error("Erro na avaliacao de qualidade: %s", str(exc))
        return {
            "success": False,
            "message": f"Erro interno na avaliacao: {str(exc)}",
        }


def get_company_quality_analysis_from_data(data: dict) -> dict:
    return _build_quality_analysis(data)


def get_company_quality_analysis(ticker: str) -> dict:
    data = get_fundamentals_data(ticker)
    return _build_quality_analysis(data)
