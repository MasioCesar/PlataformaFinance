import logging
import random
import time
from datetime import datetime
from threading import Lock
from typing import Any, Callable

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)

_request_lock = Lock()
_last_request_at = 0.0
_min_interval_seconds = 3.0
_rate_limited_until = 0.0
_rate_limited_failures = 0


def _ensure_suffix(ticker: str) -> str:
    ticker = ticker.strip().upper()
    return ticker if ticker.endswith(".SA") else f"{ticker}.SA"


def _rate_limited_call(fn: Callable[[], Any], retries: int = 3) -> Any:
    global _last_request_at, _rate_limited_until, _rate_limited_failures
    for attempt in range(1, retries + 1):
        try:
            with _request_lock:
                now = time.time()
                if now < _rate_limited_until:
                    return None
                elapsed = time.time() - _last_request_at
                wait_seconds = _min_interval_seconds - elapsed
                if wait_seconds > 0:
                    time.sleep(wait_seconds)
                result = fn()
                _last_request_at = time.time()
                _rate_limited_failures = 0
            return result
        except Exception as exc:
            message = str(exc).lower()
            if "too many requests" in message or "rate limited" in message or "429" in message:
                _rate_limited_failures += 1
                cooldown = min(900, 60 * _rate_limited_failures)
                _rate_limited_until = time.time() + cooldown
                logger.warning("yfinance rate limited; cooling down for %ss", cooldown)
                return None
            if attempt == retries:
                logger.warning("yfinance failed after %s attempts: %s", retries, exc)
                return None
            backoff = (attempt * 1.3) + random.uniform(0.3, 0.9)
            time.sleep(backoff)
    return None


def _safe_float(value: Any) -> float | None:
    try:
        if value is None or pd.isna(value):
            return None
        return float(value)
    except Exception:
        return None


def _normalize_dataframe(df: pd.DataFrame, max_rows: int | None = None) -> list[dict]:
    if df is None or df.empty:
        return []

    data = df.copy()
    if max_rows:
        data = data.tail(max_rows)
    data = data.reset_index()

    records: list[dict] = []
    for _, row in data.iterrows():
        record = {}
        for col, value in row.items():
            key = str(col)
            if isinstance(value, pd.Timestamp):
                record[key] = value.strftime("%Y-%m-%d")
            elif hasattr(value, "item"):
                try:
                    record[key] = value.item()
                except Exception:
                    record[key] = str(value)
            elif pd.isna(value):
                record[key] = None
            else:
                record[key] = value
        records.append(record)
    return records


def _series_to_records(series: pd.Series) -> list[dict]:
    if series is None or series.empty:
        return []
    result = []
    for idx, val in series.items():
        if pd.isna(val):
            continue
        if isinstance(idx, pd.Timestamp):
            dt = idx.strftime("%Y-%m-%d")
        else:
            dt = str(idx)
        result.append({"date": dt, "value": float(val)})
    return result


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_json_safe(v) for v in value]
    if isinstance(value, tuple):
        return [_json_safe(v) for v in value]
    if isinstance(value, pd.Timestamp):
        return value.isoformat()
    if hasattr(value, "item"):
        try:
            return value.item()
        except Exception:
            return str(value)
    try:
        if pd.isna(value):
            return None
    except Exception:
        pass
    return value


def _history_to_chart_records(history_df: pd.DataFrame) -> list[dict]:
    if history_df is None or history_df.empty:
        return []

    expected_cols = ["Open", "High", "Low", "Close", "Adj Close", "Volume"]
    for col in expected_cols:
        if col not in history_df.columns:
            history_df[col] = None

    records = []
    for date_idx, row in history_df.iterrows():
        date_value = date_idx.strftime("%Y-%m-%d") if isinstance(date_idx, pd.Timestamp) else str(date_idx)
        records.append(
            {
                "date": date_value,
                "open": _safe_float(row.get("Open")) or 0.0,
                "high": _safe_float(row.get("High")) or 0.0,
                "low": _safe_float(row.get("Low")) or 0.0,
                "close": _safe_float(row.get("Close")) or 0.0,
                "adj_close": _safe_float(row.get("Adj Close")) or 0.0,
                "volume": int((_safe_float(row.get("Volume")) or 0)),
            }
        )
    return records


def fetch_yfinance_snapshot(ticker: str, history_period: str = "2y") -> dict:
    symbol = ticker.replace(".SA", "").upper()
    yf_symbol = _ensure_suffix(symbol)
    yf_ticker = yf.Ticker(yf_symbol)

    fast_info_raw = _rate_limited_call(lambda: yf_ticker.fast_info) or {}
    info_raw = _rate_limited_call(lambda: yf_ticker.info) or {}
    history_df = _rate_limited_call(lambda: yf_ticker.history(period=history_period, auto_adjust=False, actions=False))
    dividends_series = _rate_limited_call(lambda: yf_ticker.dividends)
    splits_series = _rate_limited_call(lambda: yf_ticker.splits)

    income_stmt = _rate_limited_call(lambda: yf_ticker.income_stmt)
    quarterly_income_stmt = _rate_limited_call(lambda: yf_ticker.quarterly_income_stmt)
    balance_sheet = _rate_limited_call(lambda: yf_ticker.balance_sheet)
    quarterly_balance_sheet = _rate_limited_call(lambda: yf_ticker.quarterly_balance_sheet)
    cashflow = _rate_limited_call(lambda: yf_ticker.cashflow)
    quarterly_cashflow = _rate_limited_call(lambda: yf_ticker.quarterly_cashflow)
    earnings_dates = _rate_limited_call(lambda: yf_ticker.earnings_dates)
    recommendations = _rate_limited_call(lambda: yf_ticker.recommendations)

    current_price = _safe_float(fast_info_raw.get("lastPrice")) or _safe_float(info_raw.get("currentPrice")) or 0.0

    return {
        "ticker": symbol,
        "yf_ticker": yf_symbol,
        "fetched_at": datetime.now().isoformat(),
        "price": current_price,
        "currency": info_raw.get("currency") or "BRL",
        "company_name": info_raw.get("longName") or info_raw.get("shortName") or symbol,
        "sector": info_raw.get("sector"),
        "industry": info_raw.get("industry"),
        "exchange": info_raw.get("exchange"),
        "market_cap": _safe_float(info_raw.get("marketCap")),
        "shares_outstanding": _safe_float(info_raw.get("sharesOutstanding")),
        "fast_info": _json_safe(dict(fast_info_raw)),
        "info": _json_safe(info_raw),
        "dividends": _series_to_records(dividends_series if isinstance(dividends_series, pd.Series) else pd.Series(dtype=float)),
        "splits": _series_to_records(splits_series if isinstance(splits_series, pd.Series) else pd.Series(dtype=float)),
        "statements": {
            "income_stmt_annual": _normalize_dataframe(income_stmt if isinstance(income_stmt, pd.DataFrame) else pd.DataFrame()),
            "income_stmt_quarterly": _normalize_dataframe(
                quarterly_income_stmt if isinstance(quarterly_income_stmt, pd.DataFrame) else pd.DataFrame()
            ),
            "balance_sheet_annual": _normalize_dataframe(balance_sheet if isinstance(balance_sheet, pd.DataFrame) else pd.DataFrame()),
            "balance_sheet_quarterly": _normalize_dataframe(
                quarterly_balance_sheet if isinstance(quarterly_balance_sheet, pd.DataFrame) else pd.DataFrame()
            ),
            "cashflow_annual": _normalize_dataframe(cashflow if isinstance(cashflow, pd.DataFrame) else pd.DataFrame()),
            "cashflow_quarterly": _normalize_dataframe(
                quarterly_cashflow if isinstance(quarterly_cashflow, pd.DataFrame) else pd.DataFrame()
            ),
            "earnings_dates": _normalize_dataframe(earnings_dates if isinstance(earnings_dates, pd.DataFrame) else pd.DataFrame(), max_rows=30),
            "recommendations": _normalize_dataframe(
                recommendations if isinstance(recommendations, pd.DataFrame) else pd.DataFrame(),
                max_rows=50,
            ),
        },
        "price_chart": _history_to_chart_records(history_df if isinstance(history_df, pd.DataFrame) else pd.DataFrame()),
    }


def fetch_yfinance_quote(ticker: str) -> dict:
    symbol = ticker.replace(".SA", "").upper()
    yf_symbol = _ensure_suffix(symbol)
    yf_ticker = yf.Ticker(yf_symbol)

    fast_info_raw = _rate_limited_call(lambda: yf_ticker.fast_info) or {}
    current_price = _safe_float(fast_info_raw.get("lastPrice")) or 0.0

    return {
        "ticker": symbol,
        "yf_ticker": yf_symbol,
        "price": current_price,
        "currency": "BRL",
    }
