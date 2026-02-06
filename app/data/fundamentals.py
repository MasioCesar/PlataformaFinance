import requests
import pandas as pd
import logging
import time
import os
import json
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from app.data.cache import get_cached_data, update_cached_data_full

logger = logging.getLogger(__name__)

# Arquivo para controle de rate limit entre processos/requisições
RATE_LIMIT_FILE = "scrape_limit.json"

def _check_rate_limit() -> bool:
    """Retorna True se puder fazer requisição, False se deve esperar."""
    if not os.path.exists(RATE_LIMIT_FILE):
        return True
        
    try:
        with open(RATE_LIMIT_FILE, 'r') as f:
            data = json.load(f)
            last_scrape = datetime.fromisoformat(data["last_scrape"])
            # Permitir 1 request a cada 120s (2 min)
            if datetime.now() - last_scrape < timedelta(seconds=120):
                return False
    except Exception:
        return True # Se erro arquivo corrompido, permite (e sobrescreve)
        
    return True

def _update_rate_limit():
    """Atualiza o timestamp da última requisição."""
    with open(RATE_LIMIT_FILE, 'w') as f:
        json.dump({"last_scrape": datetime.now().isoformat()}, f)

def _parse_percentage(text):
    try:
        if not text or text == '-': return 0.0
        return float(text.replace('%', '').replace('.', '').replace(',', '.')) / 100
    except:
        return 0.0

def _parse_float(text):
    try:
        if not text or text == '-': return 0.0
        return float(text.replace('.', '').replace(',', '.'))
    except:
        return 0.0

def get_fundamentals_data(ticker: str):
    """
    Busca dados fundamentalistas. Prioriza Cache. 
    Se cache antigo/inexistente, tenta scraping respeitando rate limit.
    """
    print(f"[DEBUG] get_fundamentals_data chamado para {ticker}")
    cached = get_cached_data(ticker)
    
    # Se temos dados "fundamentals" no cache e não são muito velhos (ex: 24h), usa cache
    # Para simplificar, se existir 'fundamentals', usamos. O refresh é manual ou se não existir.
    if cached and "fundamentals" in cached:
        print(f"[DEBUG] Dados encontrados no cache para {ticker}")
        return cached["fundamentals"]
        
    print(f"[DEBUG] Cache nao encontrado ou incompleto para {ticker}. Verificando rate limit...")
    # Se não tem cache, tenta scraping
    # if not _check_rate_limit():
    #     print(f"[DEBUG] Rate limit atingido para {ticker}. Abortando.")
    #     logger.warning(f"Rate limit atingido. Retornando dados parciais ou vazios para {ticker}")
    #     return None
        
    print(f"[DEBUG] Iniciando scraping de fundamentos para {ticker}...")
    _update_rate_limit()
    
    fundamentals = scrape_investidor10_fundamentals(ticker)
    
    if fundamentals:
        print(f"[DEBUG] Scraping com sucesso. Atualizando cache...")
        # Atualiza o cache de forma segura usando o helper
        updates = {
            "fundamentals": fundamentals,
            "last_updated_fundamentals": datetime.now().isoformat()
        }
        update_cached_data_full(ticker, updates)
        print(f"[DEBUG] Cache atualizado.")
    else:
        print(f"[DEBUG] Scraping retornou vazio ou None.")
            
    return fundamentals

def scrape_investidor10_fundamentals(ticker: str):
    clean_ticker = ticker.replace(".SA", "").lower()
    url = f"https://investidor10.com.br/acoes/{clean_ticker}/"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    }
    
    try:
        r = requests.get(url, headers=headers, timeout=10)
        if r.status_code != 200:
            return None
            
        soup = BeautifulSoup(r.text, 'html.parser')
        
        data = {}
        
        # 1. Tabela de indicadores (ROE, Margens, P/L, P/VP, etc)
        # Geralmente em _card-body ou similar. Investidor10 tem cards com values.
        
        # Mapeamento de texto do site para chaves
        map_keys = {
            "P/L": "pl",
            "P/VP": "pvp",
            "ROE": "roe",
            "ROA": "roa",  # Nem sempre tem fácil, mas vamos procurar
            "MARGEM LÍQUIDA": "margem_liquida",
            "MARG. LÍQUIDA": "margem_liquida",
            "DÍV. LÍQUIDA / EBITDA": "divida_liquida_ebitda",
            "DIV. LÍQ. / EBITDA": "divida_liquida_ebitda",
            "MARGEM BRUTA": "margem_bruta",
            "LIQUIDEZ CORRENTE": "liquidez_corrente",
            "CAGR LUCROS 5 ANOS": "cagr_lucro_5y",
            "CAGR RECEITAS 5 ANOS": "cagr_receita_5y",
            "EV / EBITDA": "evebitda",
            "EV/EBITDA": "evebitda",
            "DIVIDEND YIELD": "dividend_yield",
            "DY": "dividend_yield"
        }
        
        # Procurar blocos de indicadores
        # No Investidor10, geralmente: <div class="_card-header">...<span>TÍTULO</span></div> ... <div class="_card-body"><span>VALOR</span></div>
        # Ou estrutura similar em grade.
        
        # 1. Parsing de Cards (ex: P/L, DY, P/VP no topo)
        cards = soup.find_all('div', class_=['_card', 'card']) 
        for card in cards:
            header_span = card.find('div', class_='_card-header').find('span') if card.find('div', class_='_card-header') else None
            body_span = card.find('div', class_='_card-body').find('span') if card.find('div', class_='_card-body') else None
            
            if header_span and body_span:
                title = header_span.get_text(strip=True).upper()
                val_text = body_span.get_text(strip=True)
                
                for k, v in map_keys.items():
                    if k in title:
                        if "%" in val_text:
                            data[v] = _parse_percentage(val_text)
                        else:
                            data[v] = _parse_float(val_text)
                        break

        # 2. Parsing de Tabela de Indicadores (div.cell)
        cells = soup.find_all('div', class_='cell')
        for cell in cells:
            # O título está no primeiro span direto ou dentro de um wrapper.
            # No HTML observado: <span class="d-flex...">TÍTULO <i...></i></span>
            
            # Vamos pegar todo o texto do cell excluindo a div.value
            val_div = cell.find('div', class_='value')
            if not val_div: 
                continue
                
            val_span = val_div.find('span')
            if not val_span:
                continue
            
            val_text = val_span.get_text(strip=True)
            
            # Para o título, pegamos o texto do span que NÃO É o value
            # Uma forma segura é pegar o texto do primeiro span do cell
            first_span = cell.find('span')
            if first_span:
                # Remove o texto do tooltip se houver (geralmente dentro de i, mas get_text pega tudo)
                # O título é geralmente o texto antes do ícone.
                # Simplificação: verificar se map_keys está contido no texto cru do span
                full_text = first_span.get_text(" ", strip=True).upper()
                
                for k, v in map_keys.items():
                    if k in full_text:
                        if "%" in val_text:
                            data[v] = _parse_percentage(val_text)
                        else:
                            data[v] = _parse_float(val_text)
                        break
                        
        # Se não achou 'cagr_lucro_5y', tenta deduzir crescimento de tabela de histórico se acessível
        # Mas vamos confiar no resumo por enquanto.
        
        # Normalização de Chaves
        # O modelo Fundamentals espera: 
        # roe, margem_liquida, divida_ebitda (usaremos liq/ebitda), lucro_crescente (bool), receita_crescente (bool)
        
        # Definindo derivados
        data["lucro_crescente"] = data.get("cagr_lucro_5y", 0) > 0
        data["receita_crescente"] = data.get("cagr_receita_5y", 0) > 0
        
        # Campos Piotroski extras (tentativa)
        # roa (ja pegamos se tiver)
        # fluxo_caixa_operacional (dificil s/ tabela fluxo, vamos deixar None se nao achar)
        # lucro_liquido (idem)
        # divida_diminuindo (precisa historico)
        # margem_bruta_crescente (precisa historico)
        
        # Para Piotroski completo precisamos de histórico.
        # LIMITAÇÃO: Com scraping simples da home da ação, pegamos o snapshot atual (TTM).
        # Para comparar com ano anterior (Piotroski), precisamos da aba "Resultados" ou "Histórico".
        # O user pediu "sem dependências complexas".
        # Vou implementar o Piotroski com o que é possível pegar ou "None" para o usuário inputar? 
        # Não, o sistema deve ser auto-contido.
        # Fallback para Piotroski: Usar CAGRs e indicadores atuais para pontuar o possível.
        # Itens comparativos (Liquidez > Ano Anterior) ficarão None ou False se não tiver dados.
        
        if not data:
            print(f"[DEBUG] Nenhum dado encontrado em {url}")
        else:
            print(f"[DEBUG] Dados coletados para {ticker}: {data}")

        return data

    except Exception as e:
        logger.error(f"Erro ao fazer scraping de {ticker}: {str(e)}")
        return None
