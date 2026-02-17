
import streamlit as st
import pandas as pd
from datetime import date
import sys
import os

# Ensure src is in path for imports
current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(os.path.dirname(current_dir))) 

from src.logic import data_manager
from app.ui.tx_history_table import render_transaction_history_table

def render_portfolio_view():
    st.header("📂 Minha Carteira")
    st.markdown("Registre suas operações de compra e venda.")
    
    # Input Form
    with st.expander("📝 Nova Operação", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            date_input = st.date_input("Data", value=date.today())
            ticker_input = st.text_input("Ticker (ex: BBSE3)", key="ticker_p").upper()
        with col2:
            type_input = st.selectbox("Tipo", ["C", "V"], format_func=lambda x: "Compra" if x == "C" else "Venda")
            qty_input = st.number_input("Quantidade", min_value=1, step=1, value=100)
        with col3:
            price_input = st.number_input("Preço Unitário", min_value=0.01, format="%.2f")
            costs_input = st.number_input("Taxas/Custos", min_value=0.0, format="%.2f", value=0.0)

        if st.button("💾 Salvar Lançamento"):
            if ticker_input and price_input > 0:
                transaction = {
                    "date": str(date_input),
                    "ticker": ticker_input,
                    "type": type_input,
                    "qty": qty_input,
                    "price": price_input,
                    "costs": costs_input
                }
                data_manager.save_portfolio_transaction(transaction)
                st.success(f"Operação de {type_input} em {ticker_input} salva com sucesso!")
                st.rerun()
            else:
                st.error("Preencha o ticker e o preço corretamente.")

    st.divider()
    
    # History Table
    st.subheader("📜 Histórico de Transações")
    df_portfolio = data_manager.load_portfolio_df()
    render_transaction_history_table(df_portfolio)
