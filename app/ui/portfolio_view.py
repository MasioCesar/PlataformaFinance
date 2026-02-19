from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from app.data.database import StockDatabase
from app.ui.tx_history_table import render_transaction_history_table

ROOT_DIR = Path(__file__).resolve().parents[2]
SRC_DIR = ROOT_DIR / "src"
if str(SRC_DIR) not in __import__("sys").path:
    __import__("sys").path.append(str(SRC_DIR))

from src.logic import data_manager


def _safe_float(value) -> float:
    try:
        if value is None:
            return 0.0
        return float(value)
    except Exception:
        return 0.0


def _prepare_transactions(df_tx: pd.DataFrame, tx_filter: str = "Todos") -> pd.DataFrame:
    if df_tx.empty:
        return df_tx
    data = df_tx.copy()
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data = data.dropna(subset=["date"]).sort_values("date")
    data["ticker"] = data["ticker"].astype(str).str.upper().str.strip()
    if tx_filter == "Compras":
        data = data[data["type"] == "C"]
    elif tx_filter == "Vendas":
        data = data[data["type"] == "V"]
    return data


def _build_price_series(db: StockDatabase, tickers: list[str]) -> tuple[dict[str, pd.Series], dict[str, float]]:
    series_map: dict[str, pd.Series] = {}
    fallback_prices: dict[str, float] = {}
    for ticker in tickers:
        chart = db.get_chart(ticker) or []
        if chart:
            chart_df = pd.DataFrame(chart)
            if not chart_df.empty and "date" in chart_df.columns and "close" in chart_df.columns:
                chart_df["date"] = pd.to_datetime(chart_df["date"], errors="coerce")
                chart_df = chart_df.dropna(subset=["date"]).sort_values("date")
                if not chart_df.empty:
                    series_map[ticker] = chart_df.set_index("date")["close"].astype(float)
        stock_data = db.get_stock(ticker) or {}
        fallback_prices[ticker] = _safe_float(stock_data.get("price"))
    return series_map, fallback_prices


def _price_at(series_map: dict[str, pd.Series], fallback_prices: dict[str, float], ticker: str, as_of: pd.Timestamp) -> float:
    prices = series_map.get(ticker)
    if prices is not None and not prices.empty:
        previous = prices[prices.index <= as_of]
        if not previous.empty:
            return _safe_float(previous.iloc[-1])
    return _safe_float(fallback_prices.get(ticker))


def _build_dividends_series(db: StockDatabase, tickers: list[str]) -> dict[str, pd.DataFrame]:
    result: dict[str, pd.DataFrame] = {}
    for ticker in tickers:
        stock = db.get_stock(ticker) or {}
        dividends = ((stock.get("yfinance_data") or {}).get("dividends") or [])
        if not dividends:
            continue
        div_df = pd.DataFrame(dividends)
        if div_df.empty or "date" not in div_df.columns or "value" not in div_df.columns:
            continue
        div_df["date"] = pd.to_datetime(div_df["date"], errors="coerce")
        div_df["value"] = pd.to_numeric(div_df["value"], errors="coerce")
        div_df = div_df.dropna(subset=["date", "value"]).sort_values("date")
        if not div_df.empty:
            result[ticker] = div_df
    return result


def _position_qty_until(tx_ticker: pd.DataFrame, as_of: pd.Timestamp) -> float:
    qty = 0.0
    for _, tx in tx_ticker[tx_ticker["date"] <= as_of].iterrows():
        q = _safe_float(tx.get("qty"))
        tx_type = str(tx.get("type", "")).upper()
        if tx_type == "C":
            qty += q
        elif tx_type == "V":
            qty -= q
    return max(qty, 0.0)


def _dividends_received_by_ticker(df_tx: pd.DataFrame, dividends_map: dict[str, pd.DataFrame], as_of: pd.Timestamp) -> dict[str, float]:
    received: dict[str, float] = {}
    for ticker, div_df in dividends_map.items():
        tx_ticker = df_tx[df_tx["ticker"] == ticker]
        if tx_ticker.empty:
            continue
        total = 0.0
        for _, ev in div_df[div_df["date"] <= as_of].iterrows():
            qty = _position_qty_until(tx_ticker, ev["date"])
            if qty > 0:
                total += qty * _safe_float(ev["value"])
        received[ticker] = total
    return received


def _build_growth_dataframe(df_tx: pd.DataFrame, db: StockDatabase) -> pd.DataFrame:
    if df_tx.empty:
        return pd.DataFrame()

    tickers = sorted(df_tx["ticker"].dropna().astype(str).unique().tolist())
    series_map, fallback_prices = _build_price_series(db, tickers)
    dividends_map = _build_dividends_series(db, tickers)

    start = df_tx["date"].min().to_period("M")
    end = pd.Timestamp.today().to_period("M")
    months = pd.period_range(start=start, end=end, freq="M")

    rows = []
    prev_div_total = 0.0
    for period in months:
        month_end = period.to_timestamp(how="end")
        upto = df_tx[df_tx["date"] <= month_end]

        holdings: dict[str, float] = {}
        applied = 0.0
        for _, tx in upto.iterrows():
            ticker = str(tx["ticker"]).upper().strip()
            qty = _safe_float(tx.get("qty"))
            price = _safe_float(tx.get("price"))
            costs = _safe_float(tx.get("costs"))
            tx_type = str(tx.get("type", "")).upper()
            if qty <= 0 or price <= 0 or not ticker:
                continue
            if tx_type == "C":
                holdings[ticker] = holdings.get(ticker, 0.0) + qty
                applied += (qty * price) + costs
            elif tx_type == "V":
                holdings[ticker] = max(holdings.get(ticker, 0.0) - qty, 0.0)
                applied -= (qty * price) - costs

        patrimonio = 0.0
        for ticker, qty in holdings.items():
            if qty > 0:
                patrimonio += qty * _price_at(series_map, fallback_prices, ticker, month_end)

        div_total = sum(_dividends_received_by_ticker(df_tx, dividends_map, month_end).values())
        div_month = max(div_total - prev_div_total, 0.0)
        prev_div_total = div_total

        rows.append(
            {
                "date": month_end,
                "label": month_end.strftime("%m/%y"),
                "valor_aplicado": applied,
                "ganho_capital": patrimonio - applied,
                "dividendos_recebidos": div_total,
                "dividendos_mes": div_month,
                "patrimonio": patrimonio,
            }
        )
    return pd.DataFrame(rows)


def _build_positions_dataframe(df_tx: pd.DataFrame, db: StockDatabase) -> pd.DataFrame:
    if df_tx.empty:
        return pd.DataFrame()

    df = df_tx.sort_values("date").copy()
    tickers = sorted(df["ticker"].dropna().astype(str).unique().tolist())
    dividends_map = _build_dividends_series(db, tickers)
    dividends_received = _dividends_received_by_ticker(df, dividends_map, pd.Timestamp.today())

    rows = []
    for ticker, group in df.groupby("ticker"):
        qty = 0.0
        cost_basis = 0.0
        for _, tx in group.iterrows():
            q = _safe_float(tx.get("qty"))
            p = _safe_float(tx.get("price"))
            c = _safe_float(tx.get("costs"))
            tx_type = str(tx.get("type", "")).upper()
            if q <= 0 or p <= 0:
                continue

            if tx_type == "C":
                qty += q
                cost_basis += (q * p) + c
            elif tx_type == "V" and qty > 0:
                sold = min(q, qty)
                avg_before = (cost_basis / qty) if qty > 0 else 0.0
                qty -= sold
                cost_basis -= avg_before * sold
                qty = max(qty, 0.0)
                cost_basis = max(cost_basis, 0.0)

        if qty <= 0:
            continue

        avg_price = (cost_basis / qty) if qty > 0 else 0.0
        stock = db.get_stock(ticker) or {}
        current_price = _safe_float(stock.get("price"))
        bazin = _safe_float(((stock.get("valuation_ceiling") or {}).get("bazin")))
        saldo = qty * current_price
        variacao = ((current_price / avg_price) - 1.0) if avg_price > 0 else 0.0
        div_received = _safe_float(dividends_received.get(ticker, 0.0))
        rentabilidade = ((saldo + div_received - cost_basis) / cost_basis) if cost_basis > 0 else 0.0

        dy = _safe_float((((stock.get("quality_analysis") or {}).get("fundamentals_used") or {}).get("dividend_yield")))
        if dy > 1:
            dy = dy / 100.0
        yoc = ((dy * current_price) / avg_price) if (dy > 0 and avg_price > 0 and current_price > 0) else 0.0

        rows.append(
            {
                "Ativo": ticker,
                "Quantidade": int(qty),
                "Preco Medio": avg_price,
                "Preco Atual": current_price,
                "Preco Teto (Bazin)": bazin,
                "Variacao": variacao,
                "Rentabilidade": rentabilidade,
                "Saldo": saldo,
                "Yield on Cost (YOC)": yoc,
                "Dividendos Recebidos": div_received,
                "_cost_basis": cost_basis,
            }
        )

    out = pd.DataFrame(rows)
    if out.empty:
        return out
    total_saldo = out["Saldo"].sum()
    out["% Carteira"] = out["Saldo"].apply(lambda v: (v / total_saldo) if total_saldo > 0 else 0.0)
    return out.sort_values("Saldo", ascending=False)


def _filter_period(df_growth: pd.DataFrame, period_option: str) -> pd.DataFrame:
    if df_growth.empty or period_option == "Todo historico":
        return df_growth
    size_map = {"6 meses": 6, "12 meses": 12, "24 meses": 24}
    keep = size_map.get(period_option, len(df_growth))
    return df_growth.tail(keep)


def _render_growth_chart(df_growth: pd.DataFrame):
    if df_growth.empty:
        st.info("Sem dados suficientes para grafico de evolucao da carteira.")
        return

    fig = go.Figure()
    fig.add_bar(
        x=df_growth["label"],
        y=df_growth["valor_aplicado"],
        name="Valor Aplicado",
        marker_color="#16936D",
        hovertemplate="<b>%{x}</b><br>Valor Aplicado: R$ %{y:,.2f}<extra></extra>",
    )
    fig.add_bar(
        x=df_growth["label"],
        y=df_growth["ganho_capital"],
        name="Ganho de Capital",
        marker_color="#72C0A5",
        hovertemplate="<b>%{x}</b><br>Ganho de Capital: R$ %{y:,.2f}<extra></extra>",
    )
    fig.add_scatter(
        x=df_growth["label"],
        y=df_growth["dividendos_recebidos"],
        mode="lines+markers",
        name="Dividendos Acumulados",
        line=dict(color="#F5BF4D", width=2),
        marker=dict(size=6),
        hovertemplate="<b>%{x}</b><br>Dividendos: R$ %{y:,.2f}<extra></extra>",
    )
    fig.update_layout(
        barmode="relative",
        height=420,
        title="Evolucao do Patrimonio",
        xaxis_title="Mes",
        yaxis_title="R$",
        margin=dict(l=10, r=10, t=55, b=10),
    )
    st.plotly_chart(fig, use_container_width=True)

    latest = df_growth.iloc[-1]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Patrimonio", f"R$ {latest['patrimonio']:,.2f}")
    c2.metric("Valor Aplicado", f"R$ {latest['valor_aplicado']:,.2f}")
    c3.metric("Ganho de Capital", f"R$ {latest['ganho_capital']:,.2f}")
    c4.metric("Dividendos Recebidos", f"R$ {latest['dividendos_recebidos']:,.2f}")


def _render_positions_table(df_positions: pd.DataFrame):
    if df_positions.empty:
        st.info("Sem posicoes abertas na carteira.")
        return

    show = df_positions.copy()
    show["Preco Medio"] = show["Preco Medio"].map(lambda x: f"R$ {x:,.2f}")
    show["Preco Atual"] = show["Preco Atual"].map(lambda x: f"R$ {x:,.2f}")
    show["Preco Teto (Bazin)"] = show["Preco Teto (Bazin)"].map(lambda x: "N/A" if x <= 0 else f"R$ {x:,.2f}")
    show["Variacao"] = show["Variacao"].map(lambda x: f"{x:.2%}")
    show["Rentabilidade"] = show["Rentabilidade"].map(lambda x: f"{x:.2%}")
    show["Saldo"] = show["Saldo"].map(lambda x: f"R$ {x:,.2f}")
    show["Yield on Cost (YOC)"] = show["Yield on Cost (YOC)"].map(lambda x: f"{x:.2%}")
    show["Dividendos Recebidos"] = show["Dividendos Recebidos"].map(lambda x: f"R$ {x:,.2f}")
    show["% Carteira"] = show["% Carteira"].map(lambda x: f"{x:.2%}")
    show = show.drop(columns=["_cost_basis"], errors="ignore")
    st.dataframe(show, hide_index=True, use_container_width=True)


def _render_launches_tab(df_portfolio: pd.DataFrame):
    with st.expander("Novo Lancamento", expanded=True):
        col1, col2, col3 = st.columns(3)
        with col1:
            date_input = st.date_input("Data", value=date.today())
            ticker_input = st.text_input("Ticker (ex: BBSE3)", key="ticker_p").upper()
        with col2:
            type_input = st.selectbox("Tipo", ["C", "V"], format_func=lambda x: "Compra" if x == "C" else "Venda")
            qty_input = st.number_input("Quantidade", min_value=1, step=1, value=100)
        with col3:
            price_input = st.number_input("Preco Unitario", min_value=0.01, format="%.2f")
            costs_input = st.number_input("Taxas/Custos", min_value=0.0, format="%.2f", value=0.0)

        if st.button("Salvar Lancamento"):
            if ticker_input and price_input > 0:
                data_manager.save_portfolio_transaction(
                    {
                        "date": str(date_input),
                        "ticker": ticker_input,
                        "type": type_input,
                        "qty": qty_input,
                        "price": price_input,
                        "costs": costs_input,
                    }
                )
                st.success(f"Operacao de {type_input} em {ticker_input} salva com sucesso.")
                st.rerun()
            else:
                st.error("Preencha ticker e preco corretamente.")

    st.subheader("Historico de Lancamentos")
    render_transaction_history_table(df_portfolio)


def render_portfolio_view():
    st.header("Minha Carteira")
    st.markdown("Visao da carteira em abas no estilo plataforma de acompanhamento.")

    db = StockDatabase()
    df_portfolio = _prepare_transactions(data_manager.load_portfolio_df(), tx_filter="Todos")

    tabs = st.tabs(["Resumo", "Proventos", "Metas", "Analise", "Lancamentos"])

    with tabs[0]:
        st.subheader("Evolucao do Patrimonio")
        if df_portfolio.empty:
            st.info("Sem operacoes registradas para montar graficos.")
        else:
            c1, c2 = st.columns(2)
            with c1:
                period_option = st.selectbox("Periodo", ["6 meses", "12 meses", "24 meses", "Todo historico"], index=1)
            with c2:
                tx_filter = st.selectbox("Tipo de operacao", ["Todos", "Compras", "Vendas"], index=0)
            tx_df = _prepare_transactions(df_portfolio, tx_filter=tx_filter)
            growth_df = _build_growth_dataframe(tx_df, db)
            growth_df = _filter_period(growth_df, period_option=period_option)
            _render_growth_chart(growth_df)
        st.divider()
        st.subheader("Posicoes da Carteira")
        df_positions = _build_positions_dataframe(df_portfolio, db)
        _render_positions_table(df_positions)
        

    with tabs[1]:
        st.subheader("Proventos")
        if df_portfolio.empty:
            st.info("Sem operacoes registradas para calcular proventos.")
        else:
            tickers = sorted(df_portfolio["ticker"].dropna().astype(str).unique().tolist())
            div_map = _build_dividends_series(db, tickers)
            by_ticker = _dividends_received_by_ticker(df_portfolio, div_map, pd.Timestamp.today())
            if not by_ticker:
                st.info("Sem dividendos recebidos ate o momento.")
            else:
                df_prov = pd.DataFrame([{"Ativo": k, "Dividendos Recebidos": v} for k, v in by_ticker.items()]).sort_values(
                    "Dividendos Recebidos", ascending=False
                )
                total = df_prov["Dividendos Recebidos"].sum()
                st.metric("Total em Dividendos", f"R$ {total:,.2f}")
                df_prov["Dividendos Recebidos"] = df_prov["Dividendos Recebidos"].map(lambda x: f"R$ {x:,.2f}")
                st.dataframe(df_prov, hide_index=True, use_container_width=True)

    with tabs[2]:
        st.subheader("Metas")
        st.info("Modulo de metas em construcao.")

    with tabs[3]:
        st.subheader("Analise")
        st.info("Modulo de analise em construcao.")

    with tabs[4]:
        _render_launches_tab(df_portfolio)
