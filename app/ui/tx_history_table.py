
import streamlit as st
import pandas as pd

def render_transaction_history_table(df):
    """
    Renders the transaction history table with custom HTML/CSS to match the 'Premium' look.
    Matches columns: Ativo, Tipo, Tipo Ordem, Qty, Price, Total, Date, Source.
    """
    if df.empty:
        st.info("Nenhuma operação registrada na carteira.")
        return

    # Prepare Data
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date', ascending=False)
    
    # CSS Styles
    st.markdown("""
        <style>
        .tx-table-container {
            width: 100%;
            border-collapse: separate;
            border-spacing: 0 8px;
            margin-top: 20px;
        }
        .tx-row {
            background-color: #1E1E1E;
            border-radius: 8px;
            box-shadow: 0 2px 5px rgba(0,0,0,0.2);
            transition: transform 0.2s;
        }
        .tx-row:hover {
            transform: translateY(-2px);
            background-color: #262626;
        }
        .tx-cell {
            padding: 16px;
            color: #E0E0E0;
            vertical-align: middle;
            font-size: 0.9rem;
            border-top: 1px solid #333;
            border-bottom: 1px solid #333;
        }
        .tx-cell:first-child {
            border-left: 1px solid #333;
            border-top-left-radius: 8px;
            border-bottom-left-radius: 8px;
        }
        .tx-cell:last-child {
            border-right: 1px solid #333;
            border-top-right-radius: 8px;
            border-bottom-right-radius: 8px;
        }
        .col-header {
            color: #888;
            font-size: 0.8rem;
            font-weight: 500;
            padding: 0 16px 8px 16px;
            text-align: left;
        }
        .ticker-badge {
            display: flex;
            align-items: center;
            gap: 10px;
            font-weight: 700;
            font-size: 1rem;
            color: #FFF;
        }
        .ticker-icon {
            width: 32px;
            height: 32px;
            background-color: #4CAF50;
            color: white;
            border-radius: 6px;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 0.8rem;
        }
        .badge {
            padding: 4px 10px;
            border-radius: 12px;
            font-size: 0.75rem;
            font-weight: 600;
            display: inline-block;
        }
        .badge-type {
            background-color: #333;
            color: #AAA;
            border: 1px solid #444;
        }
        .badge-buy {
            background-color: rgba(76, 175, 80, 0.15);
            color: #66BB6A;
            border: 1px solid rgba(76, 175, 80, 0.3);
            display: flex;
            align-items: center;
            gap: 4px;
            width: fit-content;
        }
        .badge-sell {
            background-color: rgba(244, 67, 54, 0.15);
            color: #EF5350;
            border: 1px solid rgba(244, 67, 54, 0.3);
            display: flex;
            align-items: center;
            gap: 4px;
            width: fit-content;
        }
        .badge-source {
            background-color: #333;
            color: #888;
            border-radius: 4px;
            padding: 2px 6px;
            font-size: 0.7rem;
        }
        .text-bold { font-weight: 600; color: #FFF; }
        .text-muted { color: #888; }
        </style>
    """, unsafe_allow_html=True)
    
    headers = ["Ativo", "Tipo de investimento", "Tipo de ordem", "Quantidade", "Preço unitário", "Total", "Data", "Fonte"]
    
    # Construct strictly flattened HTML to avoid Markdown code block interpretation
    html_parts = ['<table class="tx-table-container"><thead><tr>']
    for h in headers:
        html_parts.append(f'<th class="col-header">{h}</th>')
    html_parts.append('</tr></thead><tbody>')
    
    for _, row in df.iterrows():
        ticker = row['ticker']
        tx_type = row['type'] # C or V
        qty = float(row['qty'])
        price = float(row['price'])
        costs = float(row.get('costs', 0))
        date_str = row['date'].strftime('%d/%m/%Y')
        
        total_val = (qty * price) + costs if tx_type == 'C' else (qty * price) - costs
        
        type_badge_cls = "badge-buy" if tx_type == 'C' else "badge-sell"
        type_label = "Compra" if tx_type == 'C' else "Venda"
        type_icon = "🔄"
        
        icon_letter = ticker[0] if ticker else "?"
        
        # Build row as a single line string
        row_str = (
            f'<tr class="tx-row">'
            f'<td class="tx-cell"><div class="ticker-badge"><div class="ticker-icon">{icon_letter}</div><span>{ticker}</span></div></td>'
            f'<td class="tx-cell"><span class="badge badge-type">💲 Ações</span></td>'
            f'<td class="tx-cell"><div class="{type_badge_cls}">{type_icon} {type_label}</div></td>'
            f'<td class="tx-cell text-bold">{int(qty)}</td>'
            f'<td class="tx-cell">R$ {price:.2f}</td>'
            f'<td class="tx-cell text-bold">R$ {total_val:.2f}</td>'
            f'<td class="tx-cell text-muted">{date_str}</td>'
            f'<td class="tx-cell"><span class="badge-source">Manual</span></td>'
            f'</tr>'
        )
        html_parts.append(row_str)
        
    html_parts.append('</tbody></table>')
    
    # Join with no newlines
    final_html = "".join(html_parts)
    
    st.markdown(final_html, unsafe_allow_html=True)
