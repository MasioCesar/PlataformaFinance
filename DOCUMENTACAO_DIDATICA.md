# Documentacao Didatica - Plataforma de Analise Fundamentalista

Este documento descreve o projeto no estado atual, com foco em:

1. Arquitetura e fluxo de dados.
2. O que cada arquivo faz.
3. O que cada funcao principal faz.
4. Ordem recomendada para desenvolver manualmente.

## 1. Arquitetura atual

O projeto segue camadas simples:

- `app/data`: coleta e persistencia.
- `app/domain`: regras puras de negocio.
- `app/services`: orquestracao dos dados e worker de atualizacao.
- `app/ui`: componentes visuais Streamlit.
- `app/main.py`: ponto de entrada e composicao da interface.
- `src/logic`: persistencia da carteira manual (operacoes do usuario).

## 2. Fluxo de dados (de ponta a ponta)

1. O worker (`app/services/updater_service.py`) escolhe tickers para atualizar.
2. Coleta snapshot no Yahoo via `app/data/market_data.py`.
3. Extrai fundamentos em `app/data/fundamentals.py`.
4. Calcula qualidade (Checklist + Valuation) em `app/services/fundamentals_service.py`.
5. Salva no banco JSON local via `app/data/database.py`:
- `stocks_database.json`: dados completos + qualidade.
- `stocks_price_chart.json`: historico de preco.
6. `app/main.py` le os JSONs e renderiza:
- Home (tabela e filtros),
- Detalhes do ativo,
- Carteira (operacoes + evolucao patrimonial).

## 3. Estrutura de arquivos atual

```text
app/
  data/
    database.py
    fundamentals.py
    market_data.py
    tickers.py
  domain/
    models.py
    checklist_quality.py
    valuation_quality.py
  services/
    fundamentals_service.py
    updater_service.py
  ui/
    dashboard.py
    portfolio_view.py
    sidebar.py
    theme.py
    tx_history_table.py
  main.py
src/
  logic/
    __init__.py
    data_manager.py
  ui/
    __init__.py
```

## 4. Mapa de arquivos e funcoes

### `app/main.py`

Responsavel por montar a aplicacao.

- `start_background_jobs()`: inicia o worker em background (com cache de recurso Streamlit).
- `_safe_float(value)`: conversao segura para `float`.
- `_build_home_df(stocks, charts)`: transforma dados brutos do banco em DataFrame da Home.
- `_build_history_df(chart_data)`: normaliza historico para grafico de detalhe.
- `_extract_selected_ticker()`: le ticker selecionado da querystring.
- `_build_checklist_rows(fundamentals)`: prepara linhas da tabela de Checklist no detalhe.
- `_build_valuation_rows(fundamentals)`: prepara linhas da tabela de Valuation no detalhe.
- `_render_quality_block(stock_data)`: renderiza bloco de qualidade do ativo.
- `_render_company_info_block(stock_data)`: renderiza informacoes extras do ativo (setor, market cap, resumo, etc).
- `main()`: roteamento das telas (`Home` e `Carteira`).
- `render_home()`: tela principal com filtros e tabela de acoes.
- `render_details(ticker)`: tela detalhada do ativo (metricas, grafico, qualidade, informacoes).

### `app/data/database.py`

Camada de persistencia local dos JSONs.

Classe `StockDatabase`:
- `__init__(stocks_path, charts_path)`: configura caminhos e garante arquivos base.
- `_ensure_db_files()`: cria JSONs se nao existirem.
- `_load_stocks_db()`: le banco de acoes.
- `_load_charts_db()`: le banco de graficos.
- `load()`: retorna banco de acoes completo.
- `save_stock(ticker, data)`: salva dados completos de um ticker.
- `save_chart(ticker, chart_data)`: salva historico de preco de um ticker.
- `save_stock_bundle(ticker, stock_data, chart_data)`: salva dados e grafico juntos.
- `get_stock(ticker)`: busca ticker especifico.
- `get_chart(ticker)`: busca historico de grafico do ticker.
- `get_all_stocks()`: retorna todos os tickers salvos.
- `get_all_charts()`: retorna todos os graficos salvos.
- `update_stock_fields(ticker, updates)`: atualiza campos parciais de um ticker.

### `app/data/market_data.py`

Coleta e serializacao de dados do Yahoo (`yfinance`).

- `_ensure_suffix(ticker)`: garante sufixo `.SA`.
- `_rate_limited_call(fn, retries=3)`: executa chamada com controle de intervalo/backoff e tratamento de rate limit.
- `_safe_float(value)`: conversao segura para numero.
- `_normalize_dataframe(df, max_rows=None)`: transforma DataFrame em lista de dicts serializavel.
- `_series_to_records(series)`: transforma `pd.Series` em lista `{date, value}`.
- `_json_safe(value)`: converte objetos complexos para formato JSON-safe.
- `_history_to_chart_records(history_df)`: normaliza historico OHLCV para `price_chart`.
- `fetch_yfinance_snapshot(ticker, history_period="2y")`: coleta snapshot completo (preco, info, demonstrativos, dividendos e historico).
- `fetch_yfinance_quote(ticker)`: coleta apenas cotacao rapida.

### `app/data/fundamentals.py`

Extracao de indicadores fundamentalistas a partir do snapshot.

- `_safe_float(value)`: conversao segura.
- `_statement_as_columns(rows)`: normaliza linhas de demonstrativo para busca de campos.
- `_get_statement_value(rows, names, column_candidates)`: busca valor especifico no demonstrativo.
- `_extract_divida_ebitda(info)`: calcula divida/ebitda ou fallback com debt-to-equity.
- `_extract_margin_growth(income_stmt_rows)`: compara margem bruta entre periodos.
- `_extract_current_ratio_growth(balance_rows)`: compara liquidez corrente.
- `_extract_debt_decrease(balance_rows)`: detecta reducao de divida.
- `_extract_asset_turnover_growth(income_rows, balance_rows)`: compara giro de ativos.
- `_extract_fundamentals_from_snapshot(snapshot)`: monta dicionario final de fundamentos usados no dominio.
- `get_fundamentals_data(ticker)`: snapshot + extracao de fundamentos.
- `get_snapshot_and_fundamentals(ticker)`: retorna snapshot bruto e fundamentos juntos.

### `app/data/tickers.py`

- `B3_TICKERS`: lista de tickers monitorados.
- No final do arquivo: normalizacao com `set` + `sorted`.

### `app/domain/models.py`

- `Fundamentals` (dataclass): modelo tipado com indicadores usados pelas estrategias de qualidade.

### `app/domain/checklist_quality.py`

Regra de score Checklist.

- `MAX_SCORE = 5`
- `_classify(score)`: classifica score em texto/cor.
- `evaluate_checklist(f)`: aplica criterios de qualidade fundamentalista e retorna resultado padrao.

### `app/domain/valuation_quality.py`

Regra de score Valuation.

- `MAX_SCORE = 4`
- `_classify(score)`: classifica score em texto/cor.
- `evaluate_valuation(f)`: aplica criterios de valuation e retorna resultado padrao.

### `app/services/fundamentals_service.py`

Orquestra dominio + dados.

- `_build_quality_analysis(data)`: monta `Fundamentals`, executa Checklist e Valuation e retorna payload de qualidade.
- `get_company_quality_analysis_from_data(data)`: wrapper para processar dict ja coletado.
- `get_company_quality_analysis(ticker)`: busca fundamentos pelo ticker e executa analise.

### `app/services/updater_service.py`

Worker de atualizacao e preenchimento da base local.

Funcoes utilitarias:
- `_safe_float(value)`: conversao segura.
- `_parse_iso_dt(value)`: parse de datetime ISO.
- `_is_entry_very_stale(entry, now=None)`: valida se ticker esta muito desatualizado.
- `should_run_background_update(db=None)`: define se deve iniciar atualizacao em background.
- `_calculate_graham_ceiling(info)`: preco teto via Graham.
- `_calculate_bazin_ceiling(snapshot, desired_yield=0.06)`: preco teto via Bazin.
- `_calculate_margin(current_price, bazin_ceiling, graham_ceiling)`: margem de seguranca.

Classe `BackgroundUpdater`:
- `start()`: inicia thread do worker.
- `_loop()`: loop principal com intervalos.
- `_process_cycle()`: escolhe acao da rodada (discovery, update preco, update completo).
- `_build_backfill_queue(include_stale=False)`: fila de tickers faltantes/desatualizados.
- `_fetch_full_data(ticker)`: coleta completa e persiste.
- `_update_current_price(ticker)`: atualiza apenas preco e margem.

Execucao terminal:
- `updater`: instancia global do worker.
- `run_terminal_queue_worker(include_stale=False, pause_seconds=...)`: preenche base em fila para uso manual/CLI.

### `app/ui/sidebar.py`

- `NAV_ITEMS`: itens de navegacao.
- `render_sidebar()`: renderiza menu lateral e retorna tela selecionada.

### `app/ui/dashboard.py`

- `render_kpis(kpi_data)`: mostra 3 KPIs (utilitario visual, nao essencial no fluxo atual).
- `render_chart(history_df, ticker)`: grafico de linha de preco historico.

### `app/ui/theme.py`

Customizacao visual da Home.

- `apply_custom_css()`: injeta CSS customizado.
- `generate_sparkline(data)`: gera SVG mini-grafico inline.
- `render_html_stock_table(df)`: renderiza tabela HTML custom da Home com link para detalhe.

### `app/ui/portfolio_view.py`

Tela de carteira do usuario (operacoes + evolucao de patrimonio).

- `_safe_float(value)`: conversao segura.
- `_prepare_transactions(df_tx, tx_filter)`: normaliza transacoes e aplica filtro por tipo.
- `_build_price_series(db, tickers)`: monta series de preco por ticker para marcacao a mercado.
- `_price_at(series_map, fallback_prices, ticker, as_of)`: preco de um ticker numa data de referencia.
- `_build_growth_dataframe(df_tx, db)`: calcula serie mensal de valor aplicado, patrimonio e ganho.
- `_filter_period(df_growth, period_option)`: recorta janela temporal do grafico.
- `_render_growth_chart(df_growth)`: renderiza grafico e KPIs de evolucao.
- `render_portfolio_view()`: tela completa de carteira (formulario + grafico + historico).

### `app/ui/tx_history_table.py`

- `render_transaction_history_table(df)`: renderiza historico de transacoes em tabela HTML estilizada.

### `src/logic/data_manager.py`

Persistencia local das operacoes de carteira manual (`data/my_portfolio.json`).

- `_load_json(filepath)`: leitura segura de JSON.
- `_save_json(filepath, data)`: escrita de JSON.
- `load_portfolio()`: carrega lista de transacoes.
- `save_portfolio_transaction(transaction)`: adiciona uma nova transacao.
- `load_portfolio_df()`: retorna transacoes como DataFrame padrao.

### `src/logic/__init__.py` e `src/ui/__init__.py`

Arquivos de pacote (vazios), usados para organizacao/import.

## 5. Passo a passo para desenvolver na mao

Ordem recomendada:

1. Criar `app/domain/models.py`.
2. Criar regras em `app/domain/checklist_quality.py` e `app/domain/valuation_quality.py`.
3. Criar persistencia (`app/data/database.py`).
4. Criar coleta (`app/data/market_data.py`) e extracao (`app/data/fundamentals.py`).
5. Criar orquestracao (`app/services/fundamentals_service.py`).
6. Criar worker (`app/services/updater_service.py`).
7. Criar UI base (`app/ui/sidebar.py`, `app/ui/theme.py`, `app/ui/dashboard.py`).
8. Criar Home/Detalhes em `app/main.py`.
9. Criar carteira em `src/logic/data_manager.py`, `app/ui/tx_history_table.py` e `app/ui/portfolio_view.py`.
10. Validar com:

```bash
python -m py_compile app/main.py
streamlit run app/main.py
```

## 6. Observacoes importantes

1. O worker atualiza a base gradualmente para reduzir risco de bloqueio por rate limit.
2. Home usa filtros de score/preco/setor para reduzir ruido em listas grandes.
3. Detalhes do ativo exibem dados de qualidade e blocos de informacao vindos do `stocks_database.json`.
4. Carteira manual usa operacoes registradas pelo usuario e faz marcacao a mercado com dados locais de preco.
