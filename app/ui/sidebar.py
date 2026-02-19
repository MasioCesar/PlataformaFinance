import streamlit as st

NAV_ITEMS = ("Home", "Carteira")


def render_sidebar() -> str:
    st.sidebar.title("Navegacao")
    view_mode = st.sidebar.radio("Ir para", NAV_ITEMS, index=0)
    st.sidebar.divider()
    st.sidebar.caption("Plataforma de Investimentos V1")
    return view_mode
