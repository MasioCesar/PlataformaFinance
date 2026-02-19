# Plataforma de Analise Fundamentalista (B3)

Aplicacao em Python + Streamlit para monitorar acoes da B3 com coleta via `yfinance` e persistencia local em JSON.

## Principais pontos

- Coleta de dados de mercado e fundamentos via `yfinance`.
- Persistencia separada em 2 arquivos:
  - `stocks_database.json`: dados completos do ativo, analises e valuation.
  - `stocks_price_chart.json`: historico de precos para graficos.
- Atualizacao em background com fila e politicas de idade dos dados.
- Analise de qualidade por 3 estrategias:
  - Checklist Fundamentalista
  - Valuation Quality
  - Piotroski (adaptado para os dados disponiveis)

## Estrutura resumida

```text
app/
  data/       # Coleta e persistencia
  domain/     # Regras de negocio puras
  services/   # Orquestracao e worker
  ui/         # Componentes Streamlit
  main.py     # Entrada da aplicacao
```

## Requisitos

- Python 3.10+
- Dependencias em `requirements.txt`

## Como executar

```bash
pip install -r requirements.txt
streamlit run app/main.py
```

## Validacao local executada

- Compilacao Python dos modulos principais (`py_compile`): ok.
- `pytest`: nao executado porque o pacote `pytest` nao esta instalado no ambiente atual.
