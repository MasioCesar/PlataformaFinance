import streamlit as st
import plotly.graph_objects as go
import pandas as pd

def render_kpis(kpi_data: list):
    if not kpi_data:
        return
        
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(label=kpi_data[0]["label"], value=kpi_data[0]["value"])
        
    with col2:
        st.metric(label=kpi_data[1]["label"], value=kpi_data[1]["value"])
        
    with col3:
        margin_item = kpi_data[2]
        value = margin_item["value"]
        is_positive = margin_item["is_positive"]
        
        st.metric(
            label=margin_item["label"], 
            value=value, 
            delta="Seguro" if is_positive else "Arriscado",
            delta_color="normal" if is_positive else "inverse" 
        )

def render_chart(history_df: pd.DataFrame, ticker: str):
    if history_df.empty:
        st.warning("Sem dados históricos para exibir no gráfico.")
        return
        
    fig = go.Figure()
    
    fig.add_trace(go.Scatter(
        x=history_df.index,
        y=history_df['Close'],
        mode='lines',
        name='Fechamento',
        line=dict(color='#00D4FF', width=2)
    ))
    
    fig.update_layout(
        title=f"Evolução de Preço - {ticker}",
        template="plotly_dark",
        xaxis_title="Data",
        yaxis_title="Preço (R$)",
        height=500,
        margin=dict(l=20, r=20, t=50, b=20),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)"
    )
    
    st.plotly_chart(fig, use_container_width=True)
