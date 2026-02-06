# 📚 Documentação Didática - Plataforma de Análise Fundamentalista

Esta documentação tem como objetivo explicar **como o sistema funciona internamente**, detalhando a arquitetura, a organização do código e o fluxo de dados. Foi escrita para ajudar desenvolvedores e estudantes a entenderem as decisões de projeto tomadas.

---

## 🏗️ 1. Arquitetura do Sistema

O projeto segue uma arquitetura baseada em **Camadas Simplificadas** com um **Worker em Segundo Plano**.

### Componentes Principais:
1.  **Frontend (UI)**: Feito em **Streamlit**. É responsável por mostrar os dados ao usuário. Ele não busca dados na internet diretamente na maioria das vezes para não travar a tela, ele lê do banco de dados local.
2.  **Backend (Worker)**: Um serviço (`updater_service.py`) que roda numa thread separada. Ele opera com uma lógica de "Smart Scheduling" (Agendamento Inteligente) para manter os dados atualizados sem sobrecarregar a rede.
3.  **Banco de Dados (JSON)**: Um arquivo simples `stocks_database.json` que age como nosso banco de dados. Ele guarda o estado atual de todas as ações (preço, indicadores, histórico).
4.  **Camada de Dados (Scrapers)**: Módulos responsáveis por ir até sites externos (Investidor10, StatusInvest), "ler" o HTML e transformar em dados que o Python entende.

---

## 📂 2. Estrutura de Pastas e Organização

O projeto está organizado na pasta `app/`:

```text
app/
├── data/           # CAMADA DE DADOS (Persistência e Acesso Externo)
│   ├── database.py       # Gerencia leitura/escrita no arquivo JSON. Suporta updates parciais.
│   ├── fundamentals.py   # Scraper para indicadores (Investidor10).
│   ├── market_data.py    # Scraper para preços e histórico (StatusInvest).
│   └── tickers.py        # [NOVO] Lista completa de ativos da B3 (~200 ações/units).
│
├── domain/         # CAMADA DE DOMÍNIO (Regras de Negócio Puras)
│   ├── models.py         # Define a estrutura de dados.
│   ├── valuation_quality.py # Regra: Calcula nota de Valuation (P/L, P/VP, etc).
│   ├── checklist_quality.py # Regra: Calcula nota do Checklist.
│   └── piotroski_quality.py # Regra: Calcula o Score Piotroski.
│
├── services/       # CAMADA DE SERVIÇO (Orquestração)
│   ├── updater_service.py # O "Worker". Gerencia o agendamento inteligente.
│   └── fundamentals_service.py # Junta dados brutos com regras de domínio.
│
├── ui/             # CAMADA DE APRESENTAÇÃO (Frontend)
│   ├── dashboard.py      # Componentes visuais.
│   ├── quality_tables.py # Tabelas de ranking.
│   └── sidebar.py        # Barra lateral.
│
└── main.py         # PONTO DE ENTRADA.
```

---

## 🧠 3. Detalhamento: Smart Scheduling (`updater_service.py`)

O sistema não atualiza tudo o tempo todo. Ele usa uma lógica inteligente para poupar recursos:

1.  **Descoberta (A cada 2 min)**: O sistema olha a lista `B3_TICKERS` (em `tickers.py`). Se encontrar uma ação que ainda **não está no banco de dados**, ele faz o download completo dela (Histórico, Preço, Fundamentos) e salva.
    *   *Objetivo*: Popular o banco aos poucos, sem tomar "block" dos sites por excesso de requisições.

2.  **Atualização de Preço (A cada 12 horas)**: Para ações que já estão no banco, o sistema verifica a data `last_price_update`. Se for antiga (> 12h), ele baixa apenas o preço atual (rápido e leve).

3.  **Atualização Completa (A cada 2 semanas)**: Dados fundamentalistas (Lucro, Dívida, Margem) quase não mudam. Por isso, baixamos eles apenas a cada 14 dias para garantir que estejam frescos, mas sem desperdício.

### 🔹 `app/data/market_data.py` (Sem yfinance)
Removemos a dependência do `yfinance` para ter mais controle.
-   **`get_stock_history()`**: Tenta pegar o JSON de histórico do StatusInvest.
-   **`_scrape_investidor10()`**: Faz o parsing do HTML do Investidor10 para pegar preço e dividendos.

### 🔹 `app/domain/*.py`
Aqui vivem as estratégias de investimento isoladas da tecnologia.
-   **Valuation Quality**: Substituiu o antigo "Score". Foca em múltiplos de mercado (P/L, P/VP, DY).

---

## 💾 4. Dados e Persistência (`stocks_database.json`)

Optamos por JSON para manter a portabilidade. O arquivo cresce conforme novas ações são descobertas.
A estrutura suporta **updates parciais**: podemos atualizar só o campo `price` sem precisar reescrever o histórico inteiro do gráfico, o que torna o processo muito rápido.

---

## 🚀 Como Evoluir Este Projeto?

1.  **Lista de Tickers**: Para monitorar mais ativos, basta adicionar o código em `app/data/tickers.py`.
2.  **Novas Estratégias**: Crie um arquivo novo em `app/domain/` e plugue no serviço.
3.  **Interface**: O Streamlit permite criar novas páginas facilmente em `main.py`.

---
*Autor: Assistente de IA do Google (Gemini) em Pair Programming.*
