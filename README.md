# Plataforma de Investimento - V1

Este é um terminal proprietário de investimentos para a B3, focado em análise fundamentalista pelo Método Bazin.

## Visão Geral

O projeto é construído em Python usando Streamlit, oferecendo uma interface limpa e moderna para o investidor calcular o Preço Teto de ativos e verificar a margem de segurança baseada em dividendos.

## Arquitetura

O projeto segue uma arquitetura em camadas modular:

- **app/domain**: Regras de negócio puras (Lógica de Bazin).
- **app/data**: Acesso a dados externos (yfinance).
- **app/services**: Orquestração da lógica de aplicação.
- **app/ui**: Componentes de interface do usuário.
- **app/utils**: Funções utilitárias.

## Como Executar

1. Instale as dependências:
   ```bash
   pip install -r requirements.txt
   ```

2. Execute a aplicação:
   ```bash
   streamlit run app/main.py
   ```

## Funcionalidades V1

- [x] Input de Ticker e Yield Desejado
- [x] Cálculo automático de Preço Teto (Média de Dividendos 5 anos / Yield)
- [x] Exibição de Margem de Segurança
- [x] Gráfico interativo de evolução de preços
- [x] Dark Mode e Design Responsivo

---
Desenvolvido como parte do MVP da Saga de Investimentos.
