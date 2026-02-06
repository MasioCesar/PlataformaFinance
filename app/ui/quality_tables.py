import streamlit as st
import pandas as pd

def render_strategy_table(strategy_result: dict, title_override: str = None):
    """
    Renderiza uma tabela para uma estratégia específica.
    """
    if not strategy_result:
        return

    name = title_override or strategy_result.get("nome", "Estratégia")
    score_str = f"{strategy_result.get('score')} / {strategy_result.get('max_score')}"
    classificacao = strategy_result.get("classificacao", "-")
    cor = strategy_result.get("cor", "grey")
    
    # Mapeamento de cor para icon/cor do streamlit
    color_map = {
        "green": "🟢",
        "yellow": "🟡",
        "red": "🔴",
        "grey": "⚪"
    }
    icon = color_map.get(cor, "⚪")

    st.markdown(f"#### {icon} {name}")
    st.caption(f"Score: **{score_str}** | Classificação: **{classificacao}**")
    
    # Preparar DataFrame para exibição
    detalhes = strategy_result.get("detalhes", [])
    if not detalhes:
        st.info("Sem detalhes disponíveis.")
        return
        
    # Transformar em lista de dicts para dataframe
    rows = []
    for d in detalhes:
        # Passar boolean direto para usar CheckboxColumn
        rows.append({
            "Critério": d["nome"],
            "Status": d["atendido"],
            "Valor": d["valor"]
        })
        
    df = pd.DataFrame(rows)
    st.dataframe(
        df, 
        use_container_width=True, 
        hide_index=True,
        column_config={
            "Critério": st.column_config.TextColumn("Critério", width="medium"),
            "Status": st.column_config.CheckboxColumn("Atendido", disabled=True),
            "Valor": st.column_config.TextColumn("Valor Real", width="small")
        }
    )

def render_quality_section(quality_analysis: dict):
    """
    Renderiza a seção completa de qualidade com as 3 tabelas lado a lado.
    """
    st.markdown("### 💎 Análise de Qualidade Empresarial")
    st.markdown("---")
    
    if not quality_analysis or not quality_analysis.get("success"):
        st.warning(quality_analysis.get("message", "Não foi possível carregar a análise de qualidade."))
        return
        
    strategies = quality_analysis.get("strategies", {})
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        render_strategy_table(strategies.get("checklist"))
        
    with col2:
        render_strategy_table(strategies.get("valuation"))
        
    with col3:
        render_strategy_table(strategies.get("piotroski"))
