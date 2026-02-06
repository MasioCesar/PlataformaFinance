# 📈 Plataforma de Análise Fundamentalista (B3)

Uma aplicação robusta desenvolvida em Python + Streamlit para análise automática de ações da bolsa brasileira. O sistema coleta dados fundamentalistas, calcula scores de qualidade (Valuation, Checklist, Piotroski) e exibe tudo em um dashboard interativo.

## 🚀 Funcionalidades

-   **Smart Scheduling (Agendamento Inteligente)**:
    -   🔍 **Descoberta Automática**: O sistema varre uma lista de pouco menos de **~400 ativos** (Ações e Units) e adiciona novos ao monitoramento a cada 2 minutos.
    -   ⚡ **Atualização de Preço**: Preços são atualizados a cada 12 horas.
    -   📊 **Atualização Completa**: Dados fundamentalistas são atualizados a cada 2 semanas.
-   **Análise de Qualidade Multifatorial**:
    -   ✅ **Checklist Fundamentalista**: Avalia saúde financeira básica (ROE, Dívida, Margem).
    -   🔍 **Valuation Quality**: Identifica ações baratas (P/L, P/VP, EV/EBITDA, Dividend Yield).
    -   ♟️ **Piotroski F-Score**: Score contábil avançado de 0 a 9 pontos.
-   **Database Local**: Persistência de dados em JSON (`stocks_database.json`) que cresce automaticamente conforme novos ativos são descobertos.
-   **Sem Dependências Instáveis**: Scraping próprio (sem yfinance) com fallback automático.

## 🛠️ Tecnologias Utilizadas

-   **Python 3.10+**
-   **Streamlit** (Interface Web)
-   **Pandas** (Manipulação de Dados)
-   **Plotly** (Gráficos)
-   **BeautifulSoup4** (Web Scraping)
-   **Threads** (Processamento em Background)

## 📦 Instalação e Execução

1.  **Clone o repositório ou baixe os arquivos.**
2.  **Instale as dependências:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **Execute a aplicação:**
    ```bash
    streamlit run app/main.py
    ```

O sistema abrirá automaticamente no seu navegador.
**Nota**: Na primeira execução, o banco de dados estará vazio. O sistema começará a adicionar **uma ação a cada 2 minutos**. Deixe-o rodando para popular sua base.

## 📚 Documentação Didática

Para estudantes e desenvolvedores interessados em entender a arquitetura do projeto (como funciona o *Smart Scheduling* e o *Scraping*), consulte o arquivo [DOCUMENTACAO_DIDATICA.md](./DOCUMENTACAO_DIDATICA.md).

## ⚠️ Aviso Legal

Esta ferramenta é apenas para fins educacionais e informativos. **Não constitui recomendação de investimento.** O mercado financeiro possui riscos.
