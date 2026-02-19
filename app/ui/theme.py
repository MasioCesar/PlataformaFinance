import streamlit as st


def apply_custom_css():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Manrope:wght@500;600;700;800&display=swap');

        :root {
            --bg-card: #181b21;
            --bg-card-soft: #20242d;
            --bg-header: #222834;
            --line: #303847;
            --txt: #f3f5fa;
            --txt-soft: #aeb7c9;
            --green: #52d08f;
            --red: #ff6d6d;
            --blue: #58a6ff;
            --amber: #f5bf4d;
        }

        html, body, [class*="css"] {
            font-family: 'Manrope', sans-serif;
        }

        .stock-table-wrap {
            background: radial-gradient(circle at 20% -20%, #263147 0%, rgba(26,31,40,0.2) 30%), #111418;
            border: 1px solid var(--line);
            border-radius: 14px;
            padding: 14px;
            box-shadow: 0 12px 30px rgba(0, 0, 0, 0.35);
        }

        .stock-table-container {
            display: flex;
            flex-direction: column;
            gap: 8px;
        }

        a.stock-link {
            text-decoration: none;
            color: inherit;
        }

        .stock-row {
            display: grid;
            grid-template-columns: 1.15fr 0.85fr 0.85fr 0.85fr 0.8fr 0.7fr 0.7fr 1.05fr;
            align-items: center;
            border-radius: 10px;
            border: 1px solid var(--line);
            padding: 11px 13px;
            gap: 10px;
            transition: all 0.18s ease;
        }

        .stock-row-header {
            background: var(--bg-header);
            font-size: 0.74rem;
            font-weight: 800;
            color: var(--txt-soft);
            letter-spacing: 0.04em;
            text-transform: uppercase;
            position: sticky;
            top: 0;
            z-index: 2;
        }

        .stock-row-data {
            background: linear-gradient(180deg, var(--bg-card) 0%, #151820 100%);
        }

        .stock-row-data:hover {
            transform: translateY(-1px);
            background: linear-gradient(180deg, var(--bg-card-soft) 0%, #1a1f29 100%);
            border-color: #45536b;
            box-shadow: 0 8px 18px rgba(0, 0, 0, 0.32);
        }

        .stock-cell {
            color: var(--txt);
            font-size: 0.89rem;
            white-space: nowrap;
            overflow: hidden;
            text-overflow: ellipsis;
        }

        .cell-ticker {
            display: flex;
            flex-direction: column;
            gap: 2px;
        }

        .ticker-name {
            font-weight: 800;
            font-size: 0.98rem;
            color: #ffffff;
        }

        .ticker-sector {
            color: var(--txt-soft);
            font-size: 0.74rem;
            font-weight: 600;
        }

        .pill {
            display: inline-block;
            padding: 3px 7px;
            border-radius: 999px;
            font-size: 0.72rem;
            font-weight: 800;
            border: 1px solid transparent;
        }

        .pill-checklist {
            background: rgba(88, 166, 255, 0.13);
            border-color: rgba(88, 166, 255, 0.35);
            color: #9ecbff;
        }

        .pill-valuation {
            background: rgba(245, 191, 77, 0.13);
            border-color: rgba(245, 191, 77, 0.35);
            color: #ffd98f;
        }

        .positive {
            color: var(--green);
            font-weight: 800;
        }

        .negative {
            color: var(--red);
            font-weight: 800;
        }

        .sparkline {
            width: 100%;
            height: 32px;
        }

        @media (max-width: 1280px) {
            .stock-row {
                grid-template-columns: 1fr 1fr;
            }
            .stock-row-header {
                display: none;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def generate_sparkline(data):
    if not data or len(data) < 2:
        return ""

    width = 110
    height = 32
    min_val = min(data)
    max_val = max(data)
    range_val = max_val - min_val if max_val != min_val else 1

    points = []
    for i, val in enumerate(data):
        x = (i / (len(data) - 1)) * width
        y = height - ((val - min_val) / range_val) * height
        points.append(f"{x},{y}")

    polyline_points = " ".join(points)
    color = "#52d08f" if data[-1] >= data[0] else "#ff6d6d"
    return (
        f'<svg class="sparkline" viewBox="0 -2 {width} {height+6}" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M {polyline_points}" stroke="{color}" fill="none" stroke-width="2" stroke-linecap="round" /></svg>'
    )


def render_html_stock_table(df):
    if df.empty:
        st.info("Nenhum dado disponivel ainda.")
        return

    html = ['<div class="stock-table-wrap"><div class="stock-table-container">']

    html.append(
        '<div class="stock-row stock-row-header">'
        '<div class="stock-cell">Ativo</div>'
        '<div class="stock-cell">Preco</div>'
        '<div class="stock-cell">Teto Bazin</div>'
        '<div class="stock-cell">Teto Graham</div>'
        '<div class="stock-cell">Margem</div>'
        '<div class="stock-cell">Checklist</div>'
        '<div class="stock-cell">Valuation</div>'
        '<div class="stock-cell">Mini Grafico</div>'
        "</div>"
    )

    for _, row in df.iterrows():
        ticker = row["Ticker"]
        company = row.get("CompanyName", ticker)
        sector = row.get("Sector", "N/A")

        checklist_text = f"{int(row['ChecklistScore'])}/{int(row['ChecklistMax'])}"
        valuation_text = f"{int(row['ValuationScore'])}/{int(row['ValuationMax'])}"
        margin = float(row["MargemSeguranca"])
        margin_class = "positive" if margin >= 0 else "negative"
        sparkline_svg = generate_sparkline(row["Trend"])

        html.append(
            f'<a href="./?selected_ticker={ticker}" target="_self" class="stock-link">'
            f'<div class="stock-row stock-row-data">'
            f'<div class="stock-cell cell-ticker"><span class="ticker-name">{ticker} - {company}</span><span class="ticker-sector">{sector}</span></div>'
            f'<div class="stock-cell">R$ {float(row["Preco"]):.2f}</div>'
            f'<div class="stock-cell">R$ {float(row["TetoBazin"]):.2f}</div>'
            f'<div class="stock-cell">R$ {float(row["TetoGraham"]):.2f}</div>'
            f'<div class="stock-cell {margin_class}">{margin:.1%}</div>'
            f'<div class="stock-cell"><span class="pill pill-checklist">{checklist_text}</span></div>'
            f'<div class="stock-cell"><span class="pill pill-valuation">{valuation_text}</span></div>'
            f'<div class="stock-cell">{sparkline_svg}</div>'
            "</div>"
            "</a>"
        )

    html.append("</div></div>")
    st.markdown("".join(html), unsafe_allow_html=True)
