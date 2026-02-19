import os
import sys

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(current_dir)
if project_root not in sys.path:
    sys.path.append(project_root)

from app.data.database import StockDatabase
from app.services.updater_service import should_run_background_update, updater
from app.ui.portfolio_view import render_portfolio_view
from app.ui.sidebar import render_sidebar
from app.ui.theme import apply_custom_css, render_html_stock_table


@st.cache_resource
def start_background_jobs():
    updater.start()


def _safe_float(value) -> float:
    try:
        if value is None:
            return 0.0
        return float(value)
    except Exception:
        return 0.0


def _fmt_brl(value: float) -> str:
    return f"R$ {value:,.2f}"


def _fmt_percent(value: float) -> str:
    return f"{value:.2%}"


def _normalize_dividend_yield(value) -> float | None:
    parsed = None
    try:
        if value is None:
            return None
        parsed = float(value)
    except Exception:
        return None
    if parsed > 1:
        return parsed / 100.0
    return parsed


def _sanitize_ceilings_for_display(stock_data: dict) -> tuple[float, float, float]:
    price = _safe_float(stock_data.get("price"))
    ceiling = stock_data.get("valuation_ceiling", {}) or {}
    bazin = _safe_float(ceiling.get("bazin"))
    graham = _safe_float(ceiling.get("graham"))
    dy = _normalize_dividend_yield(
        ((stock_data.get("quality_analysis", {}) or {}).get("fundamentals_used", {}) or {}).get("dividend_yield")
    )

    if bazin > 0 and (dy is None or dy <= 0):
        bazin = 0.0

    if bazin > 0 and price > 0:
        implied_dy = (bazin * 0.06) / price
        if implied_dy > 0.30 and (dy is None or abs(implied_dy - dy) > 0.20):
            bazin = 0.0

    available = [v for v in [bazin, graham] if v > 0]
    margin = ((min(available) - price) / price) if (price > 0 and available) else 0.0
    return bazin, graham, margin


def _build_home_df(stocks: dict, charts: dict) -> pd.DataFrame:
    rows = []
    for ticker, data in stocks.items():
        quality = data.get("quality_analysis", {})
        if not quality or not quality.get("success"):
            continue

        strategies = quality.get("strategies", {})
        checklist = strategies.get("checklist", {})
        valuation = strategies.get("valuation", {})
        bazin, graham, margin = _sanitize_ceilings_for_display(data)

        chart_data = charts.get(ticker, [])
        trend = [pt.get("close", 0.0) for pt in chart_data[-30:]] if chart_data else []

        rows.append(
            {
                "Ticker": ticker,
                "CompanyName": data.get("company_name") or ticker,
                "Sector": data.get("sector") or "N/A",
                "Preco": _safe_float(data.get("price")),
                "TetoBazin": bazin,
                "TetoGraham": graham,
                "MargemSeguranca": margin,
                "ChecklistScore": checklist.get("score", 0),
                "ChecklistMax": checklist.get("max_score", 5),
                "ValuationScore": valuation.get("score", 0),
                "ValuationMax": valuation.get("max_score", 4),
                "Trend": trend,
            }
        )

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    return df.sort_values(by="MargemSeguranca", ascending=False)


def _build_history_df(chart_data: list) -> pd.DataFrame:
    if not chart_data:
        return pd.DataFrame()
    history_df = pd.DataFrame(chart_data)
    if history_df.empty or "date" not in history_df.columns:
        return pd.DataFrame()
    history_df["Date"] = pd.to_datetime(history_df["date"], errors="coerce")
    history_df = history_df.dropna(subset=["Date"])
    if history_df.empty:
        return pd.DataFrame()
    history_df = history_df.set_index("Date").sort_index()
    history_df = history_df.rename(columns={"close": "Close", "adj_close": "AdjClose"})
    if "Close" not in history_df.columns:
        return pd.DataFrame()
    return history_df


def _filter_history_by_period(history_df: pd.DataFrame, period_label: str) -> pd.DataFrame:
    if history_df.empty:
        return history_df
    last_date = history_df.index.max()
    if period_label == "5A":
        return history_df[history_df.index >= (last_date - pd.Timedelta(days=365 * 5))]
    return history_df


def _extract_selected_ticker() -> str | None:
    selected = st.query_params.get("selected_ticker")
    if isinstance(selected, list):
        selected = selected[0] if selected else None
    if not selected:
        return None
    return str(selected).upper().replace(".SA", "")


def _build_checklist_rows(fundamentals: dict) -> list[dict]:
    roe = _safe_float(fundamentals.get("roe"))
    margem = _safe_float(fundamentals.get("margem_liquida"))
    div_ebitda = _safe_float(fundamentals.get("divida_liquida_ebitda"))
    lucro_cresc = bool(fundamentals.get("lucro_crescente"))
    receita_cresc = bool(fundamentals.get("receita_crescente"))
    return [
        {"Criterio": "ROE > 15%", "Atendido": roe > 0.15, "Valor": f"{roe:.1%}"},
        {"Criterio": "Margem Liq. > 10%", "Atendido": margem > 0.10, "Valor": f"{margem:.1%}"},
        {"Criterio": "Div/EBITDA < 2", "Atendido": 0 < div_ebitda < 2.0, "Valor": f"{div_ebitda:.2f}x"},
        {"Criterio": "Lucro Crescente", "Atendido": lucro_cresc, "Valor": "Sim" if lucro_cresc else "Nao"},
        {"Criterio": "Receita Crescente", "Atendido": receita_cresc, "Valor": "Sim" if receita_cresc else "Nao"},
    ]


def _build_valuation_rows(fundamentals: dict) -> list[dict]:
    pl = fundamentals.get("pl")
    pvp = fundamentals.get("pvp")
    dy = _normalize_dividend_yield(fundamentals.get("dividend_yield"))
    eve = fundamentals.get("evebitda")

    return [
        {"Criterio": "P/L (3 a 15)", "Atendido": pl is not None and 3 <= _safe_float(pl) <= 15, "Valor": f"{_safe_float(pl):.2f}" if pl is not None else "N/A"},
        {"Criterio": "P/VP (0.5 a 2.0)", "Atendido": pvp is not None and 0.5 <= _safe_float(pvp) <= 2.0, "Valor": f"{_safe_float(pvp):.2f}" if pvp is not None else "N/A"},
        {"Criterio": "Div. Yield > 6%", "Atendido": dy is not None and dy > 0.06, "Valor": f"{dy:.1%}" if dy is not None else "N/A"},
        {"Criterio": "EV/EBITDA < 10", "Atendido": eve is not None and _safe_float(eve) < 10, "Valor": f"{_safe_float(eve):.2f}" if eve is not None else "N/A"},
    ]


def _render_quality_block(stock_data: dict):
    quality = stock_data.get("quality_analysis", {}) or {}
    if not quality or not quality.get("success"):
        st.info("Analise de qualidade indisponivel no momento.")
        return

    strategies = quality.get("strategies", {}) or {}
    fundamentals = quality.get("fundamentals_used", {}) or {}

    checklist = strategies.get("checklist", {}) or {}
    valuation = strategies.get("valuation", {}) or {}

    st.markdown("### Qualidade")

    c1, c2 = st.columns(2)
    with c1:
        st.caption(f"Checklist: {checklist.get('score', 0)}/{checklist.get('max_score', 5)}")
        st.dataframe(pd.DataFrame(_build_checklist_rows(fundamentals)), hide_index=True, use_container_width=True)
    with c2:
        st.caption(f"Valuation: {valuation.get('score', 0)}/{valuation.get('max_score', 4)}")
        st.dataframe(pd.DataFrame(_build_valuation_rows(fundamentals)), hide_index=True, use_container_width=True)


def _render_ticker_header(stock_data: dict, ticker: str):
    company = stock_data.get("company_name") or ticker
    st.markdown(
        f"""
        <div style="border:1px solid #2b3240;border-radius:14px;padding:18px 20px;background:linear-gradient(180deg,#1d2430,#161c25);margin-bottom:12px;">
          <div style="display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;">
            <div style="display:flex;align-items:center;gap:14px;">
              <div style="width:64px;height:64px;border-radius:12px;background:#ff6a00;color:#fff;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:20px;">
                {ticker[:2]}
              </div>
              <div>
                <div style="font-size:40px;line-height:1;font-weight:800;color:#ffffff;">{ticker}</div>
                <div style="font-size:14px;color:#b6c1d5;font-weight:600;">{company}</div>
              </div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _render_kpi_strip(stock_data: dict, history_df: pd.DataFrame):
    quality = stock_data.get("quality_analysis", {}) or {}
    fundamentals = quality.get("fundamentals_used", {}) or {}
    price = _safe_float(stock_data.get("price"))
    first_close = _safe_float(history_df["Close"].iloc[0]) if not history_df.empty else 0.0
    var_12m = ((price / first_close) - 1.0) if first_close > 0 else 0.0

    bazin, graham, margin = _sanitize_ceilings_for_display(stock_data)

    r1_k1, r1_k2, r1_k3, r1_k4 = st.columns(4)
    r1_k1.metric("Cotação", _fmt_brl(price))
    r1_k2.metric("Teto Bazin", _fmt_brl(bazin) if bazin > 0 else "N/A")
    r1_k3.metric("Teto Graham", _fmt_brl(graham) if graham > 0 else "N/A")
    r1_k4.metric("Margem Segurança", _fmt_percent(margin))

    r2_k1, r2_k2, r2_k3, r2_k4 = st.columns(4)
    r2_k1.metric("Variação (12M)", _fmt_percent(var_12m))
    r2_k2.metric("P/L", f"{_safe_float(fundamentals.get('pl')):.2f}" if fundamentals.get("pl") is not None else "N/A")
    r2_k3.metric("P/VP", f"{_safe_float(fundamentals.get('pvp')):.2f}" if fundamentals.get("pvp") is not None else "N/A")
    dy = _normalize_dividend_yield(fundamentals.get("dividend_yield"))
    r2_k4.metric("DY", _fmt_percent(dy) if dy is not None else "N/A")


def _render_price_panel(ticker: str, history_df: pd.DataFrame):
    st.markdown("### COTACAO")
    if history_df.empty:
        st.warning("Sem dados historicos para exibir no grafico.")
        return

    period_label = "5A"
    mode = "Fechamento"

    filtered = _filter_history_by_period(history_df, period_label)
    if filtered.empty:
        st.warning("Sem dados para o periodo selecionado.")
        return

    line_color = "#40E0D0"
    fill_color = "rgba(175, 238, 238, 0.20)"
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=filtered.index,
            y=filtered["Close"],
            mode="lines",
            name=mode,
            line=dict(color=line_color, width=2),
            fill="tozeroy",
            fillcolor=fill_color,
            hovertemplate="%{x|%d/%m/%Y}<br>R$ %{y:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        template="plotly_white",
        height=480,
        margin=dict(l=20, r=20, t=20, b=20),
        xaxis_title="",
        yaxis_title="R$",
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)


def _render_fundamentals_grid(ticker: str, stock_data: dict):
    st.markdown(f"### INDICADORES FUNDAMENTALISTAS {ticker}")
    quality = stock_data.get("quality_analysis", {}) or {}
    fundamentals = quality.get("fundamentals_used", {}) or {}

    cards = [
        ("P/L", fundamentals.get("pl"), "num"),
        ("P/VP", fundamentals.get("pvp"), "num"),
        ("Dividend Yield", _normalize_dividend_yield(fundamentals.get("dividend_yield")), "pct"),
        ("ROE", fundamentals.get("roe"), "pct"),
        ("ROA", fundamentals.get("roa"), "pct"),
        ("Margem Liquida", fundamentals.get("margem_liquida"), "pct"),
        ("Divida/EBITDA", fundamentals.get("divida_liquida_ebitda"), "num"),
        ("EV/EBITDA", fundamentals.get("evebitda"), "num"),
        ("Lucro Crescente", fundamentals.get("lucro_crescente"), "bool"),
        ("Receita Crescente", fundamentals.get("receita_crescente"), "bool"),
    ]

    rows = []
    for name, value, kind in cards:
        if kind == "pct":
            display = _fmt_percent(_safe_float(value)) if value is not None else "N/A"
        elif kind == "num":
            display = f"{_safe_float(value):.2f}" if value is not None else "N/A"
        else:
            display = "Sim" if value is True else ("Nao" if value is False else "N/A")
        rows.append({"Indicador": name, "Valor": display})

    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)


def _render_dividends_panel(stock_data: dict, history_df: pd.DataFrame):
    st.markdown("### HISTORICO DE DIVIDENDOS")
    yfinance_data = stock_data.get("yfinance_data", {}) or {}
    dividends = yfinance_data.get("dividends", []) or []
    if not dividends:
        st.info("Sem historico de dividendos disponivel.")
        return

    div_df = pd.DataFrame(dividends)
    if div_df.empty or "date" not in div_df.columns or "value" not in div_df.columns:
        st.info("Formato de dividendos indisponivel.")
        return
    div_df["date"] = pd.to_datetime(div_df["date"], errors="coerce")
    div_df = div_df.dropna(subset=["date"]).sort_values("date")
    if div_df.empty:
        st.info("Sem dividendos validos para exibir.")
        return

    div_df["year"] = div_df["date"].dt.year
    annual_div = div_df.groupby("year")["value"].sum().reset_index().rename(columns={"value": "annual_dividend"})

    if history_df.empty:
        st.info("Sem historico de preco para calcular DY anual com confianca.")
        return

    price_col = "AdjClose" if "AdjClose" in history_df.columns and history_df["AdjClose"].notna().any() else "Close"
    hist = history_df.copy()
    hist["year"] = hist.index.year
    annual_price = hist.groupby("year")[price_col].mean().reset_index().rename(columns={price_col: "avg_price"})

    annual = annual_div.merge(annual_price, on="year", how="inner")
    annual = annual[(annual["avg_price"] > 0) & (annual["annual_dividend"] >= 0)]
    if annual.empty:
        st.info("Sem base de preco anual valida para calcular DY.")
        return

    annual["dy"] = annual["annual_dividend"] / annual["avg_price"]
    # Remove outliers absurdos de dados antigos/desajustados.
    annual = annual[(annual["dy"] >= 0) & (annual["dy"] <= 3.0)]
    if annual.empty:
        st.info("DY historico indisponivel para este ativo (dados inconsistentes).")
        return

    dy_current = annual["dy"].iloc[-1]
    dy_5y = annual.tail(5)["dy"].mean()

    c1, c2 = st.columns(2)
    c1.metric("DY atual", _fmt_percent(dy_current))
    c2.metric("DY medio 5 anos", _fmt_percent(dy_5y))

    fig = go.Figure()
    fig.add_bar(
        x=annual["year"].astype(int).astype(str),
        y=annual["dy"] * 100.0,
        marker_color="#556582",
        hovertemplate="Ano %{x}<br>DY %{y:.2f}%<extra></extra>",
    )
    fig.update_layout(
        template="plotly_white",
        height=380,
        margin=dict(l=20, r=20, t=20, b=20),
        xaxis_title="Ano",
        yaxis_title="DY (%)",
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)

def main():
    st.set_page_config(
        page_title="Plataforma de Investimento",
        page_icon=":chart_with_upwards_trend:",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    apply_custom_css()

    db = StockDatabase()
    if should_run_background_update(db):
        start_background_jobs()

    nav_mode = render_sidebar()
    if nav_mode == "Home":
        selected_ticker = _extract_selected_ticker()
        if selected_ticker:
            render_details(selected_ticker)
        else:
            render_home()
    elif nav_mode == "Carteira":
        render_portfolio_view()


def render_home():
    st.title("Lista de Acoes")
    st.markdown("Tabela interativa com busca, filtros e clique para abrir o ticker.")

    db = StockDatabase()
    all_stocks = db.get_all_stocks()
    all_charts = db.get_all_charts()

    if not all_stocks:
        st.info("Coletando dados iniciais... aguarde alguns minutos.")
        return

    df = _build_home_df(all_stocks, all_charts)
    if df.empty:
        st.warning("Sem ativos com analise de qualidade no momento.")
        return

    c1, c2, c3, c4 = st.columns([2.0, 2.0, 1.2, 1.2])
    with c1:
        search_text = st.text_input("Buscar ticker/empresa", "").strip().lower()
    with c2:
        sectors = sorted({s for s in df["Sector"].dropna().tolist() if s and s != "N/A"})
        selected_sectors = st.multiselect("Setores", sectors, default=[])
    with c3:
        min_checklist = st.select_slider("Checklist minimo", options=[0, 1, 2, 3, 4, 5], value=0)
    with c4:
        min_valuation = st.select_slider("Valuation minimo", options=[0, 1, 2, 3, 4], value=0)

    d1, d2, d3, d4 = st.columns([2.0, 1.2, 1.2, 1.2])
    min_price_all = float(df["Preco"].min()) if not df.empty else 0.0
    max_price_all = float(df["Preco"].max()) if not df.empty else 0.0
    with d1:
        if min_price_all < max_price_all:
            price_range = st.slider(
                "Faixa de preco (R$)",
                min_value=float(min_price_all),
                max_value=float(max_price_all),
                value=(float(min_price_all), float(max_price_all)),
                step=0.5,
            )
        else:
            price_range = (float(min_price_all), float(max_price_all))
            st.text_input("Faixa de preco (R$)", value=f"{min_price_all:.2f}", disabled=True)
    with d2:
        margin_mode = st.selectbox("Margem", ["Todas", "Positiva", "Negativa"], index=0)
    with d3:
        sort_opt = st.selectbox("Ordenar por", ["Margem", "Ticker", "Preco", "Checklist", "Valuation"], index=0)
    with d4:
        order_mode = st.selectbox("Ordem", ["Decrescente", "Crescente"], index=0)

    filtered = df.copy()
    if search_text:
        filtered = filtered[
            filtered["Ticker"].str.lower().str.contains(search_text)
            | filtered["CompanyName"].str.lower().str.contains(search_text)
        ]
    if selected_sectors:
        filtered = filtered[filtered["Sector"].isin(selected_sectors)]
    filtered = filtered[filtered["ChecklistScore"] >= min_checklist]
    filtered = filtered[filtered["ValuationScore"] >= min_valuation]
    filtered = filtered[(filtered["Preco"] >= price_range[0]) & (filtered["Preco"] <= price_range[1])]

    if margin_mode == "Positiva":
        filtered = filtered[filtered["MargemSeguranca"] > 0]
    elif margin_mode == "Negativa":
        filtered = filtered[filtered["MargemSeguranca"] <= 0]

    ascending = order_mode == "Crescente"
    if sort_opt == "Ticker":
        filtered = filtered.sort_values(by="Ticker", ascending=ascending)
    elif sort_opt == "Preco":
        filtered = filtered.sort_values(by="Preco", ascending=ascending)
    elif sort_opt == "Checklist":
        filtered = filtered.sort_values(by="ChecklistScore", ascending=ascending)
    elif sort_opt == "Valuation":
        filtered = filtered.sort_values(by="ValuationScore", ascending=ascending)
    else:
        filtered = filtered.sort_values(by="MargemSeguranca", ascending=ascending)

    st.caption(f"{len(filtered)} ativo(s) exibido(s)")
    if filtered.empty:
        st.warning("Nenhum ativo atende aos filtros selecionados.")
        return

    render_html_stock_table(filtered)


def render_details(ticker: str):
    db = StockDatabase()
    stock_data = db.get_stock(ticker)
    chart_data = db.get_chart(ticker)

    if not stock_data:
        st.error("Ticker nao encontrado na base local.")
        if st.button("Voltar para lista"):
            st.query_params.clear()
            st.rerun()
        return

    if st.button("Voltar"):
        st.query_params.clear()
        st.rerun()

    history_df = _build_history_df(chart_data)
    bazin, graham, margin = _sanitize_ceilings_for_display(stock_data)

    _render_ticker_header(stock_data, ticker)
    _render_kpi_strip(stock_data, history_df)
    
    st.markdown("---")
    _render_price_panel(ticker, history_df)

    st.markdown("---")
    _render_fundamentals_grid(ticker, stock_data)

    st.markdown("---")
    _render_dividends_panel(stock_data, history_df)

    st.markdown("---")
    _render_quality_block(stock_data)


if __name__ == "__main__":
    main()
