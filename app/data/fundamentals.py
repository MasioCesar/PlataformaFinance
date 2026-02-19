from __future__ import annotations

from typing import Any

from app.data.market_data import fetch_yfinance_snapshot


def _safe_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except Exception:
        return None


def _normalize_dividend_yield(value: Any) -> float | None:
    dy = _safe_float(value)
    if dy is None:
        return None
    # yfinance pode retornar DY como razao (0.1138) ou percentual (11.38)
    if dy > 1:
        return dy / 100.0
    return dy


def _statement_as_columns(rows: list[dict]) -> list[dict]:
    if not rows:
        return []

    normalized = []
    for row in rows:
        col_name = str(row.get("index", "")).strip().lower()
        if not col_name:
            continue
        normalized.append({"name": col_name, "values": row})
    return normalized


def _get_statement_value(rows: list[dict], names: list[str], column_candidates: list[str]) -> float | None:
    if not rows:
        return None

    lowered = [n.lower() for n in names]
    columns = _statement_as_columns(rows)
    for row in columns:
        if row["name"] not in lowered:
            continue
        values = row["values"]
        for col in column_candidates:
            if col in values:
                parsed = _safe_float(values.get(col))
                if parsed is not None:
                    return parsed
    return None


def _extract_divida_ebitda(info: dict) -> float:
    total_debt = _safe_float(info.get("totalDebt"))
    ebitda = _safe_float(info.get("ebitda"))
    if total_debt and ebitda and ebitda > 0:
        return total_debt / ebitda
    debt_to_equity = _safe_float(info.get("debtToEquity"))
    if debt_to_equity is not None:
        return debt_to_equity / 100.0
    return 0.0


def _extract_margin_growth(income_stmt_rows: list[dict]) -> bool | None:
    if not income_stmt_rows:
        return None
    col_candidates = [k for k in income_stmt_rows[0].keys() if k != "index"]
    if len(col_candidates) < 2:
        return None
    newest_col, prev_col = col_candidates[0], col_candidates[1]

    gp_now = _get_statement_value(income_stmt_rows, ["gross profit"], [newest_col])
    gp_prev = _get_statement_value(income_stmt_rows, ["gross profit"], [prev_col])
    rev_now = _get_statement_value(income_stmt_rows, ["total revenue"], [newest_col])
    rev_prev = _get_statement_value(income_stmt_rows, ["total revenue"], [prev_col])
    if not gp_now or not gp_prev or not rev_now or not rev_prev:
        return None
    if rev_now <= 0 or rev_prev <= 0:
        return None
    return (gp_now / rev_now) > (gp_prev / rev_prev)


def _extract_current_ratio_growth(balance_rows: list[dict]) -> bool | None:
    if not balance_rows:
        return None
    col_candidates = [k for k in balance_rows[0].keys() if k != "index"]
    if len(col_candidates) < 2:
        return None
    newest_col, prev_col = col_candidates[0], col_candidates[1]

    ca_now = _get_statement_value(balance_rows, ["current assets", "total current assets"], [newest_col])
    ca_prev = _get_statement_value(balance_rows, ["current assets", "total current assets"], [prev_col])
    cl_now = _get_statement_value(balance_rows, ["current liabilities", "total current liabilities"], [newest_col])
    cl_prev = _get_statement_value(balance_rows, ["current liabilities", "total current liabilities"], [prev_col])

    if not ca_now or not ca_prev or not cl_now or not cl_prev:
        return None
    if cl_now <= 0 or cl_prev <= 0:
        return None
    return (ca_now / cl_now) > (ca_prev / cl_prev)


def _extract_debt_decrease(balance_rows: list[dict]) -> bool | None:
    if not balance_rows:
        return None
    col_candidates = [k for k in balance_rows[0].keys() if k != "index"]
    if len(col_candidates) < 2:
        return None
    newest_col, prev_col = col_candidates[0], col_candidates[1]
    debt_now = _get_statement_value(balance_rows, ["total debt", "long term debt"], [newest_col])
    debt_prev = _get_statement_value(balance_rows, ["total debt", "long term debt"], [prev_col])
    if debt_now is None or debt_prev is None:
        return None
    return debt_now < debt_prev


def _extract_asset_turnover_growth(income_rows: list[dict], balance_rows: list[dict]) -> bool | None:
    if not income_rows or not balance_rows:
        return None
    inc_cols = [k for k in income_rows[0].keys() if k != "index"]
    bal_cols = [k for k in balance_rows[0].keys() if k != "index"]
    if len(inc_cols) < 2 or len(bal_cols) < 2:
        return None

    rev_now = _get_statement_value(income_rows, ["total revenue"], [inc_cols[0]])
    rev_prev = _get_statement_value(income_rows, ["total revenue"], [inc_cols[1]])
    assets_now = _get_statement_value(balance_rows, ["total assets"], [bal_cols[0]])
    assets_prev = _get_statement_value(balance_rows, ["total assets"], [bal_cols[1]])
    if not rev_now or not rev_prev or not assets_now or not assets_prev:
        return None
    if assets_now <= 0 or assets_prev <= 0:
        return None
    return (rev_now / assets_now) > (rev_prev / assets_prev)


def _extract_fundamentals_from_snapshot(snapshot: dict) -> dict:
    info = snapshot.get("info", {}) or {}
    statements = snapshot.get("statements", {}) or {}
    income_rows = statements.get("income_stmt_annual", []) or []
    balance_rows = statements.get("balance_sheet_annual", []) or []
    cashflow_rows = statements.get("cashflow_annual", []) or []

    operating_cash_flow = _get_statement_value(
        cashflow_rows,
        ["operating cash flow", "cash flow from continuing operating activities"],
        [k for k in (cashflow_rows[0].keys() if cashflow_rows else []) if k != "index"],
    )
    net_income = _get_statement_value(
        income_rows,
        ["net income", "net income common stockholders"],
        [k for k in (income_rows[0].keys() if income_rows else []) if k != "index"],
    )

    shares_outstanding = _safe_float(info.get("sharesOutstanding"))
    implied_shares_outstanding = _safe_float(info.get("impliedSharesOutstanding"))
    diluted = None
    if shares_outstanding and implied_shares_outstanding:
        diluted = implied_shares_outstanding > shares_outstanding

    return {
        "roe": _safe_float(info.get("returnOnEquity")) or 0.0,
        "margem_liquida": _safe_float(info.get("profitMargins")) or 0.0,
        "divida_liquida_ebitda": _extract_divida_ebitda(info),
        "lucro_crescente": (_safe_float(info.get("earningsGrowth")) or 0.0) > 0,
        "receita_crescente": (_safe_float(info.get("revenueGrowth")) or 0.0) > 0,
        "roa": _safe_float(info.get("returnOnAssets")),
        "fluxo_caixa_operacional": operating_cash_flow,
        "lucro_liquido": net_income,
        "divida_diminuindo": _extract_debt_decrease(balance_rows),
        "liquidez_corrente_crescente": _extract_current_ratio_growth(balance_rows),
        "diluicao": diluted,
        "margem_bruta_crescente": _extract_margin_growth(income_rows),
        "giro_ativos_crescente": _extract_asset_turnover_growth(income_rows, balance_rows),
        "pl": _safe_float(info.get("trailingPE")) or _safe_float(info.get("forwardPE")),
        "pvp": _safe_float(info.get("priceToBook")),
        "dividend_yield": _normalize_dividend_yield(info.get("dividendYield")),
        "evebitda": _safe_float(info.get("enterpriseToEbitda")),
    }


def get_fundamentals_data(ticker: str) -> dict:
    snapshot = fetch_yfinance_snapshot(ticker)
    return _extract_fundamentals_from_snapshot(snapshot)


def get_snapshot_and_fundamentals(ticker: str) -> tuple[dict, dict]:
    snapshot = fetch_yfinance_snapshot(ticker)
    return snapshot, _extract_fundamentals_from_snapshot(snapshot)
