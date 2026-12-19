# BI de Gestão Financeira (Power BI)

Painel financeiro para um grupo de três empresas: **receitas, custos, despesas, lucro e margem, ROI e ponto de equilíbrio, folha de pagamento, equipamentos e saldos bancários**, cada tema com uma visão **realizada** (o que já foi pago e recebido até hoje) e outra de **previsão** (tudo o que está lançado, inclusive o que vence nos próximos meses). São 16 páginas, 14 tabelas e 175 medidas DAX.

> Projeto de portfólio, recriado a partir de um BI que desenvolvi para um cliente. O grupo ("Demo Equipamentos", com as empresas PRISMA, MOVA e VERTA), os bancos, os clientes, os fornecedores e todos os valores são **fictícios**, gerados por um script (`scripts/gerar_dados.py`). Nenhum dado real está neste repositório.

![Início](docs/Inicio.jpg)

| Previsão (grupo) | Realizado (MOVA) |
|---|---|
| ![Previsão](docs/Previsto.jpg) | ![Receitas e despesas MOVA](docs/ReceitasDespesasMova.jpg) |
| **Saídas (MOVA)** | **Saldos bancários** |
| ![Saídas MOVA](docs/SaidasMova.jpg) | ![Saldos bancários](docs/SaldosBancarios.jpg) |
| **ROI e breakeven** | **Realizado (VERTA)** |
| ![ROI e breakeven](docs/RoiBreakeven.jpg) | ![Receitas e despesas VERTA](docs/ReceitasDespesasVerta.jpg) |

## O cenário

| Empresa | Papel |
|---|---|
| **PRISMA** | Holding: guarda o caixa do grupo em aplicações e faz aportes de capital nas outras empresas |
| **MOVA** | Locadora de equipamentos, a operação principal. Cresce comprando lotes de equipamentos, o que gera meses de caixa negativo cobertos por aportes |
| **VERTA** | Manutenção: serviços e venda de peças, distribui lucro para a holding |

A base vai de janeiro de 2024 até hoje no realizado e segue até junho de 2027 em títulos a pagar e a receber ainda em aberto.

## Páginas

| Página | Realizado | Previsão |
|---|---|---|
| **Início** | Resumo da empresa principal: recebido, custos, despesas, lucro, margens, ROI, breakeven e saldo total em bancos | |
| **Receitas e Despesas** | Cartões com todos os indicadores, recebido por mês, custos × despesas, pago × a pagar | ✔ |
| **Entradas** | Receita por classificação, receita acumulada, aportes recebidos | ✔ |
| **Saídas** | Custos fixos e variáveis, despesas fixas e variáveis, acumulados, aportes feitos pela holding | ✔ |
| **Lucro e Margem** | Lucro bruto, lucro líquido, margem bruta e margem líquida por mês | ✔ |
| **ROI e Breakeven** | Retorno sobre as saídas acumuladas e ponto de equilíbrio por mês | ✔ |
| **Fopag** | Folha de pagamento e seu peso sobre a receita | ✔ |
| **Equipamentos** | Aquisição de equipamentos e custo de manutenção, e o peso de cada um nos custos | ✔ |
| **Saldos Bancários** | Saldo atual de cada conta e aplicação, matriz de saldos mensais por empresa | |

## Modelo

```mermaid
flowchart LR
    EMP[Empresas] --- CP[Contas_Pagar] & CR[Contas_Receber] & MB[Movimento_Banco]
    CLA[Classificações] --- CP & CR & CRP[Contas_Receber_Pagamentos]
    CAL[Calendário] --- CP & CR & CRP & MB
    CAL -.ano.- SB[Saldo Bancos]
```

Seis tabelas só de medidas organizam o DAX por assunto: Cartões, Saídas, Lucro, Fopag, Equipamentos e Saldo Banco.

## Destaques técnicos

**DAX**
- **Realizado × previsto com as mesmas fórmulas:** as medidas "Atual" filtram títulos com vencimento até `TODAY()` e já baixados; as de previsão usam tudo o que está lançado. O painel se atualiza sozinho com a data, sem filtro manual.
- **Classificação por centro de custo:** custo fixo, custo variável, despesa fixa e despesa variável vêm do centro de custo do título, com `CONTAINSSTRING` tolerando grafias com e sem acento.
- **Lucro, margem, ROI e breakeven:** lucro bruto (receita − custo variável), lucro líquido (receita − custos), ROI sobre as saídas acumuladas e ponto de equilíbrio, com versões formatadas em "Mil" e "Mi" para os cartões.
- **Acumulados:** receita, custos, despesas e saídas acumulados até a data do filtro (`CALCULATE` + `FILTER(ALL('Calendário'))`).
- **Saldos do mês corrente:** cartões de saldo por conta filtram o mês e o ano de hoje na tabela de saldos mensais.
- **Cartões sem "(Em branco)":** medidas de cartão devolvem "--" quando não há valor.

**Power Query**
- Colunas de dia, mês e ano de emissão, vencimento e baixa, nome do mês e status de baixa ("Pago", "A Pagar", "Recebido", "A Receber").
- Uma função (`CarregarCsv`) lê qualquer tabela da base, de uma pasta local ou de uma URL, e aplica os tipos de coluna. Na versão original, as consultas liam um SQL Server; aqui leem os CSVs fictícios, sem mudar nenhuma etapa de transformação.

## Como abrir

Requer o **Power BI Desktop** atualizado (formato de projeto `.pbip`).

1. Baixe ou clone o repositório e abra `GestaoFinanceira.pbip`.
2. O relatório abre sem dados. Clique em **Atualizar**: as tabelas são lidas da pasta `dados/` deste repositório no GitHub.
3. Para usar os arquivos locais em vez do GitHub: **Transformar dados → Editar parâmetros → FonteDados** e informe o caminho da pasta `dados` no seu computador (por exemplo `C:\BI-Gestao-Financeira\dados`).

As medidas "Atual" e os cartões de saldo dependem da data de hoje. Se abrir o painel bem depois da data da base, rode o gerador de novo para trazer os dados para o presente (ajuste `HOJE` no início do script).

### Gerar outra base fictícia

```bash
python scripts/gerar_dados.py
```

O script usa semente fixa (mesma base a cada execução) e gera cerca de 18 mil linhas coerentes entre si: parque de equipamentos que cresce por lotes, receita de locação com sazonalidade, títulos pagos e recebidos com atrasos e inadimplência, movimento bancário com aportes, resgates, aplicações e rendimentos, e saldos mensais que fecham com o movimento.

## Estrutura

```
GestaoFinanceira.pbip            abrir no Power BI Desktop
GestaoFinanceira.SemanticModel/  modelo em TMDL: tabelas, relações, medidas, Power Query
GestaoFinanceira.Report/         páginas e visuais em JSON
dados/                           base fictícia (CSV)
scripts/gerar_dados.py           gerador da base
```

## Apresentação

[📢 Veja a apresentação do projeto no LinkedIn](https://lnkd.in/p/dwD6MHky)

## Licença

MIT
