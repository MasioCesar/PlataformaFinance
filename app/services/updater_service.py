import time
import logging
import pandas as pd
from datetime import datetime, timedelta
from threading import Thread

from app.data.database import StockDatabase
from app.services.fundamentals_service import get_company_quality_analysis
from app.data.market_data import get_current_price, get_stock_history, _scrape_investidor10
from app.data.tickers import B3_TICKERS

logger = logging.getLogger(__name__)

# Configurações de Tempo
TIME_BETWEEN_DISCOVERY = 30    # 30 segundos para buscar nova ação
TIME_BETWEEN_PRICE_UPDATES = 12 * 3600 # 12 horas
TIME_BETWEEN_FULL_UPDATES = 14 * 24 * 3600 # 2 semanas

class BackgroundUpdater:
    def __init__(self):
        self.db = StockDatabase()
        self.running = False
        self.thread = None
        
        # Controle de tempo para descoberta
        self.last_discovery_time = datetime.min

    def start(self):
        if self.running:
            return
        self.running = True
        self.thread = Thread(target=self._loop, daemon=True)
        self.thread.start()
        logger.info("Background Updater started with Smart Scheduling.")

    def _loop(self):
        logger.info(f"Monitorando {len(B3_TICKERS)} ações potenciais.")
        while self.running:
            try:
                self._process_cycle()
            except Exception as e:
                logger.error(f"Error in updater loop: {e}")
            
            # Verifica a cada 10 segundos o que fazer
            time.sleep(10) 

    def _process_cycle(self):
        all_stocks = self.db.get_all_stocks()
        now = datetime.now()
        
        # 1. Prioridade: Descobrir Nova Ação (a cada 2 min)
        if (now - self.last_discovery_time).total_seconds() > TIME_BETWEEN_DISCOVERY:
            # Encontrar tickers que estão na lista B3 mas não no DB
            existing_tickers = set(all_stocks.keys())
            potential_tickers = [t for t in B3_TICKERS if t not in existing_tickers]
            
            if potential_tickers:
                next_ticker = potential_tickers[0]
                logger.info(f"[DISCOVERY] Found new ticker {next_ticker}. Fetching full data...")
                self._fetch_full_data(next_ticker)
                self.last_discovery_time = datetime.now()
                return # Fez uma ação pesada, retorna para esperar próx ciclo
            
        # 2. Manutenção de Ações Existentes
        # Percorre DB e vê quem precisa de update de preço ou full
        for ticker, data in all_stocks.items():
            
            # Checar Update de Preço (12h)
            last_price_str = data.get("last_price_update")
            needs_price = False
            if not last_price_str:
                needs_price = True
            else:
                last_price_dt = datetime.fromisoformat(last_price_str)
                if (now - last_price_dt).total_seconds() > TIME_BETWEEN_PRICE_UPDATES:
                    needs_price = True
            
            if needs_price:
                logger.info(f"[UPDATE PRICE] {ticker} needs price update.")
                self._update_current_price(ticker)
                # Pequeno sleep para não flodar log se tiver muitos
                time.sleep(1)
                continue # Faz um por ciclo para não travar tudo
            
            # Checar Update Completo (2 Semanas)
            last_full_str = data.get("last_full_update")
            needs_full = False
            if not last_full_str:
                needs_full = True # Se não tem data, assume que precisa (migração)
            else:
                last_full_dt = datetime.fromisoformat(last_full_str)
                if (now - last_full_dt).total_seconds() > TIME_BETWEEN_FULL_UPDATES:
                    needs_full = True
                    
            if needs_full:
                 # Evitar update full logo após discovery (mesmo ticker)
                 # Se acabou de ser descoberto (last_full_update existe e é recente), não cai aqui.
                 logger.info(f"[UPDATE FULL] {ticker} expired (2 weeks). Refetching all.")
                 self._fetch_full_data(ticker)
                 time.sleep(2)
                 continue

    def _fetch_full_data(self, ticker: str):
        try:
            # 1. Qualidade e Fundamentos
            quality = get_company_quality_analysis(ticker)
            
            # 2. Histórico e Preço
            price, _ = _scrape_investidor10(ticker)
            if not price:
                 price = get_current_price(ticker)
                 
            history_df = get_stock_history(ticker, period="2y")
            
            chart_data = []
            if not history_df.empty:
                history_df = history_df.reset_index()
                for _, row in history_df.iterrows():
                    dt_str = row["Date"].strftime("%Y-%m-%d") if hasattr(row["Date"], "strftime") else str(row["Date"])
                    chart_data.append({
                        "date": dt_str,
                        "close": float(row["Close"]),
                        "open": float(row["Open"]),
                        "high": float(row["High"]),
                        "low": float(row["Low"]),
                        "volume": int(row["Volume"])
                    })

            now_iso = datetime.now().isoformat()
            
            final_data = {
                "ticker": ticker,
                "price": float(price) if price else 0.0,
                "quality_analysis": quality,
                "chart_data": chart_data,
                
                # Timestamps de Controle
                "last_full_update": now_iso,
                "last_price_update": now_iso,
                "last_update": now_iso # Mantém compatibilidade
            }
            
            self.db.save_stock(ticker, final_data)
            logger.info(f"Saved full data for {ticker}.")
            
        except Exception as e:
            logger.error(f"Failed to fetch full data for {ticker}: {e}")

    def _update_current_price(self, ticker: str):
        try:
            price, _ = _scrape_investidor10(ticker)
            if not price:
                 price = get_current_price(ticker)
            
            if price and price > 0:
                updates = {
                    "price": float(price),
                    "last_price_update": datetime.now().isoformat()
                }
                self.db.update_stock_fields(ticker, updates)
                logger.info(f"Updated price for {ticker}: {price}")
            else:
                logger.warning(f"Could not get price for {ticker} update.")
                
        except Exception as e:
            logger.error(f"Failed partial price update {ticker}: {e}")

# Instância global
updater = BackgroundUpdater()
