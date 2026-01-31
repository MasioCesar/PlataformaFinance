import streamlit as st

def render_sidebar() -> tuple[str, float]:
    st.sidebar.header("Parâmetros")
    
    ticker = st.sidebar.text_input(
        "Ticker", 
        value="BBAS3",
        help="Digite o código da ação (ex: BBAS3). O sufixo .SA é adicionado automaticamente."
    )
    
    desired_yield = st.sidebar.slider(
        "Dividend Yield Desejado (%)",
        min_value=1.0,
        max_value=15.0,
        value=6.0,
        step=0.5
    )
    
    st.sidebar.markdown("---")
    st.sidebar.caption("Plataforma de Investimentos V1")
    st.sidebar.caption("Método Bazin")
    
    return ticker, desired_yield
