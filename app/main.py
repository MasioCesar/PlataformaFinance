import streamlit as st
import sys
import os

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.append(project_root)

from app.ui.theme import apply_custom_css
from app.ui.sidebar import render_sidebar
from app.ui.dashboard import render_kpis, render_chart
from app.services.price_ceiling import get_bazin_analysis
from app.services.indicators import build_kpi_cards
from app.data.market_data import get_stock_history

def main():
    st.set_page_config(
        page_title="Plataforma de Investimento",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    apply_custom_css()
    
    st.title("📈 Terminal de Análise Fundamentalista")
    st.markdown("### Método Bazin (Preço Teto)")
    st.markdown("---")
    
    ticker, desired_yield = render_sidebar()
    
    if ticker:
        with st.spinner(f"Analisando {ticker}..."):
            analysis_result = get_bazin_analysis(ticker, desired_yield)
            
            if not analysis_result.get("success"):
                st.error(analysis_result.get("message", "Erro desconhecido."))
            else:
                kpi_data = build_kpi_cards(analysis_result)
                render_kpis(kpi_data)
                
                st.markdown("---")
                
                history_df = get_stock_history(ticker, period="2y")
                render_chart(history_df, ticker)
    else:
        st.info("👈 Selecione um ativo na barra lateral para começar.")

if __name__ == "__main__":
    main()
