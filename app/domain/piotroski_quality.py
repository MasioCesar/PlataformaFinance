from app.domain.models import Fundamentals
from typing import Optional

def _safe_check(val: Optional[bool]) -> bool:
    return val is True

def evaluate_piotroski(f: Fundamentals) -> dict:
    """
    Estratégia 3: Piotroski F-Score (0-9 pontos)
    
    Rentabilidade:
    1. ROA positivo
    2. CFO (Fluxo Caixa Op) positivo
    3. ROA atual > ROA anterior (proxy: lucro crescente/margem crescente se não tiver histórico exato) — *Adaptado: usaremos lucro_crescente como proxy simples ou dados específicos se disponíveis*
       Nota: O F-Score original compara com o ano anterior. Aqui usaremos os flags disponíveis na dataclass.
       Vamos assumir que os campos opcionais foram preenchidos corretamente pelo service layer.
    4. CFO > Lucro Líquido (Accruals)
    
    Alavancagem/Liquidez:
    5. Dívida diminuindo (Long Term Debt < ano anterior)
    6. Liquidez Corrente aumentando
    7. Sem emissão de novas ações (Diluição = False)
    
    Eficiência Operacional:
    8. Margem Bruta aumentando
    9. Giro do Ativo aumentando
    """
    if not f.data_valida:
        return {"error": "Dados insuficientes"}
        
    # Validar se temos os dados opcionais necessários. Se forem None, consideramos 0 (conservador) ou tratamos.
    # O user pediu para tratar de forma segura (None).
    
    pontos = 0
    detalhes = []
    
    # 1. ROA Positivo
    cond1 = (f.roa is not None and f.roa > 0)
    pontos += 1 if cond1 else 0
    detalhes.append({"nome": "ROA Positivo", "atendido": cond1, "valor": f"{f.roa:.1%}" if f.roa is not None else "N/A"})
    
    # 2. CFO Positivo
    cond2 = (f.fluxo_caixa_operacional is not None and f.fluxo_caixa_operacional > 0)
    pontos += 1 if cond2 else 0
    detalhes.append({"nome": "CFO Positivo", "atendido": cond2, "valor": f"R$ {f.fluxo_caixa_operacional:,.0f}" if f.fluxo_caixa_operacional is not None else "N/A"})
    
    # 3. ROA > ROA Anterior (Aqui usaremos lucro_crescente como proxy parcial se roa_crescente não existir, mas o modelo tem flags específicos)
    # Como não temos 'roa_crescente' no modelo, vamos depender do Service calcular isso ou usar 'lucro_crescente' como fallback fraco?
    # O modelo tem 'lucro_crescente'. Vamos usar isso se não tivermos a comparação exata de ROA no service.
    # CORREÇÃO: O ideal é o service preencher isso. Vamos assumir que 'lucro_crescente' é um proxy aceitável para este MVP se não tivermos o dado exato.
    # Mas espere, Piotroski é estrito. Vamos verificar o que temos.
    # Temos: lucro_crescente (bool).
    cond3 = f.lucro_crescente # Simplificação aceitável para MVP, ou o service poderia comparar ROA_t vs ROA_t-1
    pontos += 1 if cond3 else 0
    detalhes.append({"nome": "Qualidade do Lucro (ROA/Lucro Cresc)", "atendido": cond3, "valor": "Sim" if cond3 else "Não"})

    # 4. CFO > Lucro Líquido
    if f.fluxo_caixa_operacional is not None and f.lucro_liquido is not None:
        cond4 = f.fluxo_caixa_operacional > f.lucro_liquido
        val_str = f"CFO/LL: {f.fluxo_caixa_operacional/f.lucro_liquido:.1f}" if f.lucro_liquido != 0 else "N/A"
    else:
        cond4 = False
        val_str = "N/A"
    pontos += 1 if cond4 else 0
    detalhes.append({"nome": "Accruals (CFO > Lucro Líq)", "atendido": cond4, "valor": val_str})
    
    # 5. Dívida Diminuindo
    cond5 = _safe_check(f.divida_diminuindo)
    pontos += 1 if cond5 else 0
    detalhes.append({"nome": "Dívida Longo Prazo < Ano Anterior", "atendido": cond5, "valor": "Sim" if cond5 else "Não"})
    
    # 6. Liquidez Corrente Crescente
    cond6 = _safe_check(f.liquidez_corrente_crescente)
    pontos += 1 if cond6 else 0
    detalhes.append({"nome": "Liquidez Corr. > Ano Anterior", "atendido": cond6, "valor": "Sim" if cond6 else "Não"})
    
    # 7. Sem Diluição (Não emitiu ações)
    # diluicao = True significa que emitiu ações (ruim). Queremos diluicao = False.
    cond7 = (f.diluicao is False) # Se for None, é False (não pontua)
    pontos += 1 if cond7 else 0
    detalhes.append({"nome": "Sem Diluição (Não emitiu ações)", "atendido": cond7, "valor": "Sim" if cond7 else "Não/N/A"})
    
    # 8. Margem Bruta Crescente
    cond8 = _safe_check(f.margem_bruta_crescente)
    pontos += 1 if cond8 else 0
    detalhes.append({"nome": "Margem Bruta > Ano Anterior", "atendido": cond8, "valor": "Sim" if cond8 else "Não"})
    
    # 9. Giro Ativos Crescente
    cond9 = _safe_check(f.giro_ativos_crescente)
    pontos += 1 if cond9 else 0
    detalhes.append({"nome": "Giro Ativos > Ano Anterior", "atendido": cond9, "valor": "Sim" if cond9 else "Não"})
    
    # Classificação
    if pontos >= 8:
        classificacao = "Excelente"
        cor = "green"
    elif pontos >= 5:
        classificacao = "Boa"
        cor = "yellow"
    else:
        classificacao = "Ruim"
        cor = "red"
        
    return {
        "nome": "Piotroski F-Score",
        "score": pontos,
        "max_score": 9,
        "classificacao": f"{classificacao} ({pontos}/9)",
        "cor": cor,
        "detalhes": detalhes
    }
