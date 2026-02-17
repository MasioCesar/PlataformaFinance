import streamlit as st
import sys
import os
import pandas as pd

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.append(project_root)

from app.ui.theme import apply_custom_css, render_html_stock_table
from app.ui.sidebar import render_sidebar
from app.ui.dashboard import render_kpis, render_chart
from app.services.price_ceiling import get_bazin_analysis
from app.services.indicators import build_kpi_cards
from app.data.market_data import get_stock_history
from app.services.updater_service import updater
from app.data.database import StockDatabase
from app.services.fundamentals_service import get_company_quality_analysis
from app.ui.quality_tables import render_quality_section

# Antigravity Views
from app.ui.portfolio_view import render_portfolio_view
from app.ui.antigravity_dashboard import render_antigravity_dashboard

@st.cache_resource
def start_background_jobs():
    updater.start()

def get_ranking_df(stocks: dict, strategy_key: str):
    rows = []
    for ticker, data in stocks.items():
        quality = data.get("quality_analysis", {})
        if not quality or not quality.get("success"):
            continue
        
        strat = quality.get("strategies", {}).get(strategy_key, {})
        if not strat:
            continue
            
        # Extrair dados para Sparkline (Últimos 30 dias)
        chart_data = data.get("chart_data", [])
        trend = []
        if chart_data and len(chart_data) > 30:
            # Pegar os últimos 30 fechamentos
            trend = [pt["close"] for pt in chart_data[-30:]]
            
        rows.append({
            "Ticker": ticker,
            "Trend": trend,
            "Score": strat.get("score", 0),
            "Valor": data.get("price", 0.0)
        })
    
    df = pd.DataFrame(rows)
    if not df.empty:
        df = df.sort_values(by="Score", ascending=False)
    return df

def main():
    st.set_page_config(
        page_title="Plataforma de Investimento",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    apply_custom_css()
    start_background_jobs()
    
    # Navigation Layer
    nav_mode = render_sidebar()

    if nav_mode == "Home":
        # Existing Home logic
        if "view" not in st.session_state:
            st.session_state.view = "home"
        if "selected_ticker" not in st.session_state:
            st.session_state.selected_ticker = None
            
        # Check query params for navigation (from HTML table clicks)
        if "selected_ticker" in st.query_params:
            ticker_param = st.query_params["selected_ticker"]
            if ticker_param:
                st.session_state.selected_ticker = ticker_param
                st.session_state.view = "details"

        # Exibir a Home ou Detalhes
        if st.session_state.view == "home":
            render_home()
        else:
            render_details()
            
    elif nav_mode == "Carteira":
        render_portfolio_view()
        
    elif nav_mode == "Estrategista":
        render_antigravity_dashboard()

def render_home():
    st.title("📊 Monitor de Qualidade")
    st.markdown("Monitoramento em tempo real dos melhores ativos da B3.")
    
    db = StockDatabase()
    all_stocks = db.get_all_stocks()
    
    if not all_stocks:
        st.info("⏳ Coletando dados... Aguarde.")
        return
        
    st.markdown("---")
    
    c1, c2, c3 = st.columns(3)
    
    with c1:
        st.subheader("✅ Checklist")
        df_checklist = get_ranking_df(all_stocks, "checklist")
        render_html_stock_table(df_checklist, max_score=5)

    with c2:
        st.subheader("🔍 Valuation")
        df_valuation = get_ranking_df(all_stocks, "valuation")
        render_html_stock_table(df_valuation, max_score=4)

    with c3:
        st.subheader("♟️ Piotroski")
        df_piotroski = get_ranking_df(all_stocks, "piotroski")
        render_html_stock_table(df_piotroski, max_score=9)

# def check_selection(event, df):
#     if event and event.selection["rows"]:
#         idx = event.selection["rows"][0]
#         ticker = df.iloc[idx]["Ticker"]
#         st.session_state.selected_ticker = ticker
#         st.session_state.view = "details"
#         st.rerun()

def render_details():
    ticker = st.session_state.selected_ticker
    
    c_back, c_title = st.columns([1, 10])
    with c_back:
        if st.button("⬅ Início"):
            st.session_state.view = "home"
            st.query_params.clear()
            st.rerun()
            
    with c_title:
        st.title(f"📈 Análise: {ticker}")

    if not ticker:
        st.error("Nenhum ativo selecionado.")
        return

    # Tenta pegar dados do DB primeiro para ser rápido
    db = StockDatabase()
    stock_data = db.get_stock(ticker)
    
    # 1. Seção de Qualidade (Tabelas Individuais)
    if stock_data and stock_data.get("quality_analysis"):
        render_quality_section(stock_data["quality_analysis"])
    else:
        # Fallback: Calcular on-the-fly se não tiver no DB (ex: primeira vez selectionado via sidebar se implementado)
        qa = get_company_quality_analysis(ticker)
        render_quality_section(qa)

    st.markdown("---")
    
    col_title, col_input = st.columns([3, 1])
    with col_title:
        st.markdown("### Método Bazin & Gráficos")
    with col_input:
        desired_yield = st.number_input(
            "Yield Desejado (%)", 
            min_value=1.0, 
            max_value=15.0, 
            value=6.0, 
            step=0.5,
            format="%.1f"
        )

    # Renderizar lógica antiga do Bazin com yield dinâmico
    analysis_result = get_bazin_analysis(ticker, desired_yield)
    
    if not analysis_result.get("success"):
        st.error(analysis_result.get("message"))
    else:
        kpi_data = build_kpi_cards(analysis_result)
        render_kpis(kpi_data)
        
        st.markdown("---")
        
        # Histórico (Chart)
        # Tenta pegar do DB, senão busca
        history_df = pd.DataFrame()
        if stock_data and stock_data.get("chart_data"):
             # Reconstrói DF do JSON
             data_list = stock_data["chart_data"]
             if data_list:
                 history_df = pd.DataFrame(data_list)
                 if "date" in history_df.columns:
                     history_df["Date"] = pd.to_datetime(history_df["date"])
                     history_df = history_df.set_index("Date").sort_index()
                     history_df = history_df.rename(columns={"close": "Close"})
        
        if history_df.empty:
            history_df = get_stock_history(ticker, period="2y")
            
        render_chart(history_df, ticker)

if __name__ == "__main__":
    main()
