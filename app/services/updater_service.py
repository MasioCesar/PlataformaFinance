import logging
import math
import time
import argparse
from datetime import datetime, timedelta
from threading import Thread

from app.data.database import StockDatabase
from app.data.fundamentals import get_snapshot_and_fundamentals
from app.data.market_data import fetch_yfinance_quote
from app.data.tickers import B3_TICKERS
from app.services.fundamentals_service import get_company_quality_analysis_from_data

logger = logging.getLogger(__name__)

DISCOVERY_ON_EMPTY_DB_SECONDS = 20 * 60
VERY_STALE_PRICE_SECONDS = 7 * 24 * 3600
VERY_STALE_FULL_SECONDS = 45 * 24 * 3600
UPDATER_LOOP_SLEEP_SECONDS = 300
QUEUE_ITEM_SLEEP_SECONDS = 12


def _safe_float(value) -> float:
    try:
        if value is None:
            return 0.0
        return float(value)
    except Exception:
        return 0.0


def _parse_iso_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except Exception:
        return None


def _is_entry_very_stale(entry: dict, now: datetime | None = None) -> bool:
    ref_now = now or datetime.now()
    last_price_dt = _parse_iso_dt(entry.get("last_price_update"))
    last_full_dt = _parse_iso_dt(entry.get("last_full_update"))

    if last_price_dt is None or last_full_dt is None:
        return True

    price_age = (ref_now - last_price_dt).total_seconds()
    full_age = (ref_now - last_full_dt).total_seconds()
    return price_age > VERY_STALE_PRICE_SECONDS or full_age > VERY_STALE_FULL_SECONDS


def should_run_background_update(db: StockDatabase | None = None) -> bool:
    database = db or StockDatabase()
    all_stocks = database.get_all_stocks()
    if not all_stocks:
        return True
    now = datetime.now()
    return any(_is_entry_very_stale(data, now=now) for data in all_stocks.values())


def _calculate_graham_ceiling(info: dict) -> float:
    eps = _safe_float(info.get("trailingEps") or info.get("forwardEps"))
    book_value = _safe_float(info.get("bookValue"))
    if eps <= 0 or book_value <= 0:
        return 0.0
    return math.sqrt(22.5 * eps * book_value)


def _normalize_dividend_yield(value) -> float | None:
    parsed = _safe_float(value)
    if parsed is None:
        return None
    return (parsed / 100.0) if parsed > 1 else parsed


def _has_recent_dividend(dividends: list[dict], months: int = 18) -> bool:
    if not dividends:
        return False
    cutoff = datetime.now() - timedelta(days=30 * months)
    for item in dividends:
        date_str = item.get("date")
        if not date_str:
            continue
        try:
            dt = datetime.fromisoformat(str(date_str))
        except Exception:
            continue
        if dt >= cutoff:
            return True
    return False


def _average_dividend_last_5_years(snapshot: dict) -> float:
    dividends = snapshot.get("dividends", []) or []
    if not dividends:
        return 0.0

    current_year = datetime.now().year
    allowed_years = set(range(current_year - 4, current_year + 1))

    annual_totals: dict[int, float] = {}
    for item in dividends:
        date_str = item.get("date")
        value = _safe_float(item.get("value"))
        if not date_str or value is None or value <= 0:
            continue
        try:
            year = datetime.fromisoformat(str(date_str)).year
        except Exception:
            continue
        if year not in allowed_years:
            continue
        annual_totals[year] = annual_totals.get(year, 0.0) + value

    if not annual_totals:
        return 0.0

    selected_years = sorted(annual_totals.keys())
    values = [annual_totals[y] for y in selected_years if annual_totals[y] > 0]
    if not values:
        return 0.0
    return sum(values) / len(values)


def _calculate_bazin_ceiling(snapshot: dict, desired_yield: float = 0.06) -> float:
    if desired_yield <= 0:
        return 0.0

    current_price = _safe_float(snapshot.get("price"))
    dividends = snapshot.get("dividends", []) or []
    annual_dividend = _average_dividend_last_5_years(snapshot)

    info = snapshot.get("info", {}) or {}
    info_dy = _normalize_dividend_yield(info.get("dividendYield"))
    if annual_dividend <= 0:
        # Fallback para metrica pronta apenas quando houver DY positivo informado.
        if info_dy is not None and info_dy > 0:
            annual_dividend = _safe_float(info.get("dividendRate") or info.get("trailingAnnualDividendRate")) or 0.0
    if annual_dividend <= 0:
        return 0.0

    # Sem pagamento recente, considera ativo nao pagador para Bazin.
    if not _has_recent_dividend(dividends, months=18):
        return 0.0

    if current_price is not None and current_price > 0:
        implied_dy = annual_dividend / current_price
        # Corta outliers absurdos de dividendos historicos desajustados.
        if implied_dy > 0.30 and (info_dy is None or info_dy <= 0 or abs(implied_dy - info_dy) > 0.20):
            return 0.0

    return annual_dividend / desired_yield


def _calculate_margin(current_price: float, bazin_ceiling: float, graham_ceiling: float) -> float:
    if current_price <= 0:
        return 0.0
    available = [v for v in [bazin_ceiling, graham_ceiling] if v > 0]
    if not available:
        return 0.0
    conservative_ceiling = min(available)
    return (conservative_ceiling - current_price) / current_price


def _sanitize_bazin_ceiling(
    bazin_ceiling: float,
    current_price: float,
    dividend_yield: float | None,
    desired_yield: float = 0.06,
) -> float:
    bazin = _safe_float(bazin_ceiling)
    if bazin <= 0:
        return 0.0

    dy = _normalize_dividend_yield(dividend_yield)
    if dy is None or dy <= 0:
        return 0.0

    if current_price > 0 and desired_yield > 0:
        implied_dy = (bazin * desired_yield) / current_price
        if implied_dy > 0.30 and abs(implied_dy - dy) > 0.20:
            return 0.0

    return bazin


class BackgroundUpdater:
    def __init__(self):
        self.db = StockDatabase()
        self.running = False
        self.thread = None
        self.last_discovery_time = datetime.min

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = Thread(target=self._loop, daemon=True)
        self.thread.start()
        logger.info("Background updater started (yfinance mode).")

    def _loop(self):
        logger.info("Monitoring %s potential B3 tickers.", len(B3_TICKERS))
        while self.running:
            try:
                self._process_cycle()
            except Exception as exc:
                logger.error("Error in updater loop: %s", exc)
            time.sleep(UPDATER_LOOP_SLEEP_SECONDS)

    def _process_cycle(self):
        all_stocks = self.db.get_all_stocks()
        now = datetime.now()
        actions_done = 0
        max_actions_per_cycle = 1

        if (not all_stocks) and (now - self.last_discovery_time).total_seconds() > DISCOVERY_ON_EMPTY_DB_SECONDS:
            existing_tickers = set(all_stocks.keys())
            potential_tickers = [t for t in B3_TICKERS if t not in existing_tickers]
            if potential_tickers:
                next_ticker = potential_tickers[0]
                logger.info("[DISCOVERY] Fetching full yfinance data for %s", next_ticker)
                self._fetch_full_data(next_ticker)
                self.last_discovery_time = datetime.now()
                actions_done += 1

        for ticker, data in all_stocks.items():
            if actions_done >= max_actions_per_cycle:
                break
            last_price_str = data.get("last_price_update")
            last_price_dt = _parse_iso_dt(last_price_str)
            needs_price = (last_price_dt is None) or (
                (now - last_price_dt).total_seconds() > VERY_STALE_PRICE_SECONDS
            )
            if needs_price:
                self._update_current_price(ticker)
                actions_done += 1
                time.sleep(1.5)
                continue

            last_full_str = data.get("last_full_update")
            last_full_dt = _parse_iso_dt(last_full_str)
            needs_full = (last_full_dt is None) or (
                (now - last_full_dt).total_seconds() > VERY_STALE_FULL_SECONDS
            )
            if needs_full:
                self._fetch_full_data(ticker)
                actions_done += 1
                time.sleep(2)
                continue

    def _build_backfill_queue(self, include_stale: bool = False) -> list[str]:
        all_stocks = self.db.get_all_stocks()
        queue = [t for t in B3_TICKERS if t not in all_stocks]
        if include_stale:
            now = datetime.now()
            stale = [t for t, data in all_stocks.items() if _is_entry_very_stale(data, now=now)]
            for ticker in stale:
                if ticker not in queue:
                    queue.append(ticker)
        return queue

    def _fetch_full_data(self, ticker: str):
        try:
            snapshot, fundamentals = get_snapshot_and_fundamentals(ticker)
            quality = get_company_quality_analysis_from_data(fundamentals)

            info = snapshot.get("info", {}) or {}
            current_price = _safe_float(snapshot.get("price"))
            if current_price <= 0 and not info:
                logger.warning("Skipped full update for %s due to temporary rate limit/no data.", ticker)
                return
            bazin_ceiling = _calculate_bazin_ceiling(snapshot)
            graham_ceiling = _calculate_graham_ceiling(info)
            safety_margin = _calculate_margin(current_price, bazin_ceiling, graham_ceiling)

            now_iso = datetime.now().isoformat()
            final_data = {
                "ticker": ticker,
                "price": current_price,
                "currency": snapshot.get("currency") or "BRL",
                "company_name": snapshot.get("company_name") or ticker,
                "sector": snapshot.get("sector"),
                "industry": snapshot.get("industry"),
                "exchange": snapshot.get("exchange"),
                "market_cap": snapshot.get("market_cap"),
                "shares_outstanding": snapshot.get("shares_outstanding"),
                "yfinance_data": {
                    "yf_ticker": snapshot.get("yf_ticker"),
                    "fast_info": snapshot.get("fast_info", {}),
                    "info": snapshot.get("info", {}),
                    "dividends": snapshot.get("dividends", []),
                    "splits": snapshot.get("splits", []),
                    "statements": snapshot.get("statements", {}),
                },
                "quality_analysis": quality,
                "valuation_ceiling": {
                    "bazin": bazin_ceiling,
                    "graham": graham_ceiling,
                    "safety_margin": safety_margin,
                },
                "last_full_update": now_iso,
                "last_price_update": now_iso,
                "last_update": now_iso,
            }

            chart_data = snapshot.get("price_chart", [])
            self.db.save_stock_bundle(ticker, final_data, chart_data)
            logger.info("Saved full data for %s", ticker)
        except Exception as exc:
            logger.error("Failed to fetch full data for %s: %s", ticker, exc)

    def _update_current_price(self, ticker: str):
        try:
            quote = fetch_yfinance_quote(ticker)
            price = _safe_float(quote.get("price"))
            if price <= 0:
                logger.warning("Could not get price for %s", ticker)
                return

            stock = self.db.get_stock(ticker) or {}
            valuation = stock.get("valuation_ceiling", {})
            fundamentals_used = (stock.get("quality_analysis", {}) or {}).get("fundamentals_used", {}) or {}
            dy = fundamentals_used.get("dividend_yield")
            bazin_ceiling = _sanitize_bazin_ceiling(_safe_float(valuation.get("bazin")), price, dy)
            graham_ceiling = _safe_float(valuation.get("graham"))
            updates = {
                "price": price,
                "valuation_ceiling": {
                    "bazin": bazin_ceiling,
                    "graham": graham_ceiling,
                    "safety_margin": _calculate_margin(price, bazin_ceiling, graham_ceiling),
                },
                "last_price_update": datetime.now().isoformat(),
            }
            self.db.update_stock_fields(ticker, updates)
            logger.info("Updated price for %s: %s", ticker, price)
        except Exception as exc:
            logger.error("Failed price update for %s: %s", ticker, exc)


updater = BackgroundUpdater()


def run_terminal_queue_worker(include_stale: bool = False, pause_seconds: int = QUEUE_ITEM_SLEEP_SECONDS):
    logger.info("Queue worker started. include_stale=%s pause=%ss", include_stale, pause_seconds)
    while True:
        queue = updater._build_backfill_queue(include_stale=include_stale)
        if not queue:
            logger.info("Queue vazia. Todos os tickers alvo estao preenchidos/atualizados.")
            break

        next_ticker = queue[0]
        logger.info("Processando %s (restantes: %s)", next_ticker, len(queue))
        updater._fetch_full_data(next_ticker)
        time.sleep(max(3, pause_seconds))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Worker de preenchimento em fila para JSON local.")
    parser.add_argument("--include-stale", action="store_true", help="Inclui tickers muito desatualizados na fila.")
    parser.add_argument("--pause", type=int, default=QUEUE_ITEM_SLEEP_SECONDS, help="Pausa (segundos) entre tickers.")
    args = parser.parse_args()

    run_terminal_queue_worker(include_stale=args.include_stale, pause_seconds=args.pause)
