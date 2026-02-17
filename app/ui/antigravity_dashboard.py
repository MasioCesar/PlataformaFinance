
import streamlit as st
import pandas as pd
from src.logic import finance, data_manager
from app.data.database import StockDatabase

def render_antigravity_dashboard():
    st.header("🧠 Estrategista Antigravity")
    st.markdown("Análise cruzada: Carteira vs Fundamentos (Database).")
    
    if st.button("🔄 Atualizar Análise"):
        st.rerun()

    # Loads
    df_tx = data_manager.load_portfolio_df()
    db = StockDatabase()
    
    if df_tx.empty:
        st.warning("Sua carteira está vazia. Adicione operações na aba 'Carteira' para ver a análise.")
        return

    tickers = df_tx['ticker'].unique()
    dashboard_data = []
    
    for ticker in tickers:
        # 1. Average Price (Manual Portfolio)
        txs = df_tx[df_tx['ticker'] == ticker].to_dict('records')
        pm = finance.calculate_average_price(txs)
        
        # 2. Fundamentals (From StockDatabase)
        stock_data = db.get_stock(ticker)
        
        lpa = 0.0
        vpa = 0.0
        payout = 0.0 
        dy_exp = 0.06 
        current_price = 0.0
        
        if stock_data:
            current_price = stock_data.get('price', 0.0)
            
            qa = stock_data.get('quality_analysis', {})
            funds = qa.get('fundamentals_used', {})
            
            pl = funds.get('pl', 0.0)
            pvp = funds.get('pvp', 0.0)
            dy_found = funds.get('dividend_yield', 0.0)
            
            if pl > 0 and current_price > 0:
                lpa = current_price / pl
            
            if pvp > 0 and current_price > 0:
                vpa = current_price / pvp
                
            if dy_found > 0:
                dy_exp = dy_found
                
            if lpa > 0:
                payout = (current_price * dy_exp) / lpa
            
        # 3. Calculations
        graham = finance.calculate_graham_valuation(lpa, vpa)
        
        # Gordon (Derived) & Bazin
        # Dividend Estimate = LPA * Payout (or Price * Yield)
        dividend_est = lpa * payout if lpa > 0 else 0.0
        
        gordon = finance.calculate_gordon_valuation_derived(lpa, payout, k=0.06)
        
        # Bazin: Price = Dividend / 0.06
        bazin = finance.calculate_bazin_valuation(dividend_est, k=0.06)
        
        # 4. Recommendation
        rec = finance.get_recommendation(current_price, graham, pm)
        
        # Data Quality Warning
        warning_flag = ""
        if current_price == 0: warning_flag += " ⚠️ Preço N/A"
        if lpa == 0: warning_flag += " ⚠️ Falta Fundament."
        
        dashboard_data.append({
            "Ticker": ticker,
            "Preço Atual": current_price,
            "Preço Médio": pm,
            "Teto Graham": graham,
            "Teto Gordon": gordon,
            "Teto Bazin (6%)": bazin,
            "Recomendação": rec + warning_flag,
            "LPA (Est.)": lpa,
            "VPA (Est.)": vpa
        })

    df_dash = pd.DataFrame(dashboard_data)
    
    if not df_dash.empty:
        st.dataframe(
            df_dash.style.format({
                "Preço Atual": "R$ {:.2f}",
                "Preço Médio": "R$ {:.2f}",
                "Teto Graham": "R$ {:.2f}",
                "Teto Gordon": "R$ {:.2f}",
                "Teto Bazin (6%)": "R$ {:.2f}",
                "LPA (Est.)": "{:.2f}",
                "VPA (Est.)": "{:.2f}"
            }).map(lambda x: "color: lightgreen" if "COMPRA" in str(x) else "color: orange" if "AGUARDAR" in str(x) else "color: white", subset=["Recomendação"]),
            use_container_width=True
        )
        st.caption("Nota: LPA e VPA estimados. Bazin e Gordon usam Dividendo estimado (LPA * Payout).")
