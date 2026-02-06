from app.domain.models import Fundamentals
from app.data.fundamentals import get_fundamentals_data
from app.domain.checklist_quality import evaluate_checklist
from app.domain.valuation_quality import evaluate_valuation
from app.domain.piotroski_quality import evaluate_piotroski
import logging

logger = logging.getLogger(__name__)

def get_company_quality_analysis(ticker: str) -> dict:
    """
    Orquestra a coleta de dados e avaliação de qualidade.
    Retorna o relatório completo das 3 estratégias.
    """
    data = get_fundamentals_data(ticker)
    
    if not data:
        return {
            "success": False,
            "message": "Dados fundamentalistas não disponíveis (Rate limit ou falha no scraping)."
        }
        
    # Construir objeto de domínio
    # Mapeamento seguro com defaults
    try:
        f = Fundamentals(
            roe=data.get("roe", 0.0),
            margem_liquida=data.get("margem_liquida", 0.0),
            divida_ebitda=data.get("divida_liquida_ebitda", 0.0),
            lucro_crescente=data.get("lucro_crescente", False),
            receita_crescente=data.get("receita_crescente", False),
            
            # Opcionais Piotroski
            roa=data.get("roa"), # Se None, continua None
            margem_bruta_crescente=None, # Scraper atual não pega histórico
            liquidez_corrente_crescente=None,
            divida_diminuindo=None,
            giro_ativos_crescente=None,
            fluxo_caixa_operacional=None,
            lucro_liquido=None, # Poderia pegar do P/L * Preço, mas arriscado
            diluicao=None,

            # Opcionais Valuation
            pl=data.get("pl"),
            pvp=data.get("pvp"),
            dividend_yield=data.get("dividend_yield"),
            evebitda=data.get("evebitda")
        )
        
        # Executar Estratégias
        res_checklist = evaluate_checklist(f)
        res_valuation = evaluate_valuation(f)
        res_piotroski = evaluate_piotroski(f)
        
        return {
            "success": True,
            "strategies": {
                "checklist": res_checklist,
                "valuation": res_valuation,
                "piotroski": res_piotroski
            },
            "fundamentals_used": data
        }
        
    except Exception as e:
        logger.error(f"Erro na avaliação de qualidade de {ticker}: {str(e)}")
        return {
            "success": False,
            "message": f"Erro interno na avaliação: {str(e)}"
        }
