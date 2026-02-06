import streamlit as st
import pandas as pd

def apply_custom_css():
    st.markdown("""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');

        /* General Font Settings */
        html, body, [class*="css"] {
            font-family: 'Inter', sans-serif;
        }
        
        h1, h2, h3 {
            font-family: 'Inter', sans-serif;
            font-weight: 600;
        }

        /* Stock Table Styles */
        .stock-table-container {
            margin-top: 10px;
            display: flex;
            flex-direction: column;
            gap: 12px;
        }

        .stock-row {
            display: grid;
            grid-template-columns: 1fr 1fr 1fr 1.5fr; /* Ticker, Price, Score, Trend */
            align-items: center;
            background-color: #1E1E1E; /* Dark background matching Streamlit dark theme */
            border-radius: 8px;
            padding: 16px 20px;
            cursor: pointer;
            transition: transform 0.2s, background-color 0.2s, box-shadow 0.2s;
            text-decoration: none;
            color: inherit;
            border: 1px solid #333;
        }

        .stock-row:hover {
            background-color: #2D2D2D;
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            border-color: #555;
        }

        .stock-cell {
            display: flex;
            flex-direction: column;
        }

        .stock-ticker {
            font-size: 1.1rem;
            font-weight: 700;
            color: #FAFAFA;
        }

        .stock-price {
            font-size: 1rem;
            color: #E0E0E0;
            font-weight: 500;
        }

        .stock-label {
            font-size: 0.75rem;
            color: #888;
            margin-bottom: 2px;
        }

        /* Score Bar */
        .score-container {
            width: 80%;
            height: 6px;
            background-color: #444;
            border-radius: 3px;
            overflow: hidden;
            margin-top: 4px;
        }

        .score-fill {
            height: 100%;
            background: linear-gradient(90deg, #4CAF50, #81C784);
            border-radius: 3px;
        }
        
        .score-value {
             font-size: 0.9rem;
             font-weight: 600;
             color: #4CAF50;
        }

        /* Sparkline SVG */
        .sparkline {
            width: 100%;
            height: 40px;
        }

        .sparkline path {
            fill: none;
            stroke: #2196F3;
            stroke-width: 2;
            stroke-linecap: round;
        }
        
        /* Link reset */
        a.stock-link {
            text-decoration: none;
            color: inherit;
            display: block;
        }
        
        a.stock-link:hover {
            text-decoration: none;
        }

        </style>
    """, unsafe_allow_html=True)



def generate_sparkline(data):
    """Generates an SVG sparkline from a list of numbers."""
    if not data or len(data) < 2:
        return ""
    
    width = 100
    height = 40
    min_val = min(data)
    max_val = max(data)
    range_val = max_val - min_val if max_val != min_val else 1
    
    points = []
    for i, val in enumerate(data):
        x = (i / (len(data) - 1)) * width
        y = height - ((val - min_val) / range_val) * height
        points.append(f"{x},{y}")
        
    polyline_points = " ".join(points)
    color = "#4CAF50" if data[-1] >= data[0] else "#F44336"
    
    # Return minified SVG string
    return f'<svg class="sparkline" viewBox="0 -5 {width} {height+10}" xmlns="http://www.w3.org/2000/svg"><path d="M {polyline_points}" stroke="{color}" fill="none" stroke-width="2" /></svg>'

def render_html_stock_table(df, max_score=10):
    """
    Renders the custom HTML stock list.
    """
    if df.empty:
        st.info("Nenhum dado disponível.")
        return

    html_parts = ['<div class="stock-table-container">']
    
    for _, row in df.iterrows():
        ticker = row['Ticker']
        price = row['Valor']
        score = row['Score']
        trend_data = row['Trend']
        
        score_pct = (score / max_score) * 100
        score_pct = min(100, max(0, score_pct))
        
        sparkline_svg = generate_sparkline(trend_data)
        link_url = f"./?selected_ticker={ticker}"

        # Minified HTML construction
        card = (
            f'<a href="{link_url}" target="_self" class="stock-link">'
            f'<div class="stock-row">'
            f'<div class="stock-cell"><span class="stock-ticker">{ticker}</span><span class="stock-label">ATIVO</span></div>'
            f'<div class="stock-cell"><span class="stock-price">R$ {price:.2f}</span><span class="stock-label">PREÇO</span></div>'
            f'<div class="stock-cell"><div class="score-value">{score}/{max_score}</div>'
            f'<div class="score-container"><div class="score-fill" style="width: {score_pct}%;"></div></div>'
            f'<span class="stock-label">QUALIDADE</span></div>'
            f'<div class="stock-cell">{sparkline_svg}</div>'
            f'</div></a>'
        )
        html_parts.append(card)

    html_parts.append('</div>')
    
    # Join everything with no newlines
    final_html = "".join(html_parts)
    
    st.markdown(final_html, unsafe_allow_html=True)


