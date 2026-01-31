import streamlit as st

def apply_custom_css():
    st.markdown("""
        <style>
        .stApp {
            background-color: #0E1117;
        }
        h1, h2, h3 {
            font-family: 'Source Code Pro', monospace;
        }
        </style>
    """, unsafe_allow_html=True)
