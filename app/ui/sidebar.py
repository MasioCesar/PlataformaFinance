
import streamlit as st

def render_sidebar() -> str:
    st.sidebar.title("Navegação")
    view_mode = st.sidebar.radio(
        "Ir para",
        ["Home", "Carteira", "Estrategista"],
        index=0
    )
    
    st.sidebar.divider()
    st.sidebar.caption("Plataforma de Investimentos V1 + Antigravity")
    
    return view_mode
