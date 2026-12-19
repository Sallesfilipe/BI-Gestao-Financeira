"""Gera a base FICTÍCIA do BI financeiro (grupo de locação de equipamentos).

Empresas, bancos, clientes, fornecedores e valores são todos inventados.
O grupo tem três empresas: PRISMA (holding, faz os aportes), MOVA (locadora
de equipamentos, a operação principal) e VERTA (manutenção). As colunas de cada CSV são
exatamente as que o modelo do Power BI espera.

Movimentos e saldos vão até HOJE; contas a pagar/receber continuam abertas
até JUNHO de 2027, para as páginas de previsão.

    python gerar_dados.py            # escreve os CSVs em ./dados
"""

import calendar
import csv
import random
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

SEED = 2026
rnd = random.Random(SEED)
OUT = Path(__file__).resolve().parent / "dados"
INICIO, HOJE, HORIZONTE = date(2024, 1, 1), date(2026, 12, 19), date(2027, 6, 30)

PRISMA, MOVA, VERTA = 1, 2, 3
EMPRESAS = {PRISMA: "PRISMA", MOVA: "MOVA", VERTA: "VERTA"}

# contas bancárias (nome, empresa); o saldo inicial é o de 01/01/2024
CC = {PRISMA: "BANCO ALFA PRISMA", MOVA: "BANCO ALFA MOVA", VERTA: "BANCO ALFA VERTA"}
APLIC_PRISMA_ALFA = "BANCO ALFA APLICAÇÃO PRISMA"
APLIC_PRISMA_BETA = "BETA INVEST APLICAÇÃO PRISMA"
APLIC_MOVA = "APLICAÇÃO BANCO ALFA MOVA"
BANCOS = {
    CC[PRISMA]: (PRISMA, 45_000.0),
    APLIC_PRISMA_ALFA: (PRISMA, 650_000.0),
    APLIC_PRISMA_BETA: (PRISMA, 1_450_000.0),
    CC[MOVA]: (MOVA, 120_000.0),
    APLIC_MOVA: (MOVA, 0.0),
    CC[VERTA]: (VERTA, 38_000.0),
}

# classificações financeiras: id -> (descrição, empresa dona, centro de custo)
# 17 = salários, 154 = manutenção, 159 = aquisição de equipamentos: o modelo usa esses ids
CLASSIF = {
    17: ("SALÁRIOS", MOVA, "CUSTO FIXO"),
    101: ("ALUGUEL", MOVA, "DESPESA FIXA"),
    102: ("ENERGIA ELÉTRICA", MOVA, "DESPESA FIXA"),
    103: ("INTERNET E TELEFONIA", MOVA, "DESPESA FIXA"),
    104: ("SEGUROS DOS EQUIPAMENTOS", MOVA, "CUSTO FIXO"),
    105: ("LICENÇAS E VISTORIAS", MOVA, "CUSTO FIXO"),
    106: ("TELEMETRIA", MOVA, "CUSTO VARIÁVEL"),
    107: ("PEÇAS E COMPONENTES", MOVA, "CUSTO VARIÁVEL"),
    108: ("MARKETING", MOVA, "DESPESA VARIÁVEL"),
    109: ("CONTABILIDADE", PRISMA, "DESPESA FIXA"),
    110: ("SISTEMAS E SOFTWARE", MOVA, "DESPESA FIXA"),
    111: ("IMPOSTOS SOBRE RECEITA", MOVA, "DESPESA VARIÁVEL"),
    112: ("TARIFAS BANCÁRIAS", MOVA, "DESPESA VARIÁVEL"),
    113: ("ENCARGOS SOCIAIS", MOVA, "CUSTO FIXO"),
    154: ("MANUTENÇÃO DE EQUIPAMENTOS", MOVA, "CUSTO VARIÁVEL"),
    159: ("AQUISIÇÃO EQUIPAMENTOS", MOVA, "CUSTO VARIÁVEL"),
    201: ("LOCAÇÃO DE EQUIPAMENTOS", MOVA, "RECEITA OPERACIONAL"),
    202: ("VENDA DE EQUIPAMENTOS SEMINOVOS", MOVA, "RECEITA NÃO OPERACIONAL"),
    203: ("MULTAS E AVARIAS", MOVA, "RECEITA OPERACIONAL"),
    204: ("SERVIÇOS DE MANUTENÇÃO", VERTA, "RECEITA OPERACIONAL"),
    205: ("VENDA DE PEÇAS", VERTA, "RECEITA OPERACIONAL"),
}


def money(x: float) -> float:
    return round(x + 1e-9, 2)


def iso(d: date) -> str:
    return d.strftime("%Y-%m-%d 00:00:00")


def meses(a: date, b: date):
    y, m = a.year, a.month
    while (y, m) <= (b.year, b.month):
        yield y, m
        m += 1
        if m == 13:
            y, m = y + 1, 1


def dia(y: int, m: int, d: int) -> date:
    return date(y, m, min(d, calendar.monthrange(y, m)[1]))


def util(d: date) -> date:
    """Empurra sábado/domingo para segunda."""
    while d.weekday() >= 5:
        d += timedelta(days=1)
    return d


def sazonal(m: int) -> float:
    # locação cai um pouco no início do ano e sobe no 2º semestre
    return {1: 0.93, 2: 0.94, 3: 0.97, 4: 0.99, 5: 1.0, 6: 1.0,
            7: 1.02, 8: 1.03, 9: 1.04, 10: 1.05, 11: 1.05, 12: 1.03}[m]


# ------------------------------------------------------------------ parque de equipamentos
# lotes grandes de compra (expansão) e compras pequenas de reposição
LOTES = {(2024, 3): 30, (2024, 9): 28, (2025, 4): 35, (2025, 10): 30, (2026, 3): 32, (2026, 9): 25, (2027, 3): 30}
parque = {}
f = 120
for y, m in meses(INICIO, HORIZONTE):
    parque[(y, m)] = f
    f += LOTES.get((y, m), 0) + rnd.randint(1, 3) - rnd.randint(1, 3)

# ------------------------------------------------------------------ contas a pagar
pagar = []
doc_p = 40_000


def conta_pagar(emp: int, classif: int, venc: date, valor: float, fornecedor: int):
    global doc_p
    doc_p += 1
    venc = util(venc)
    pagar.append({
        "IDEMPRESA": emp, "EMISSAO": venc - timedelta(days=rnd.randint(5, 25)), "VALOR": money(valor),
        "VENCIMENTO": venc, "IDFORNECEDOR": str(fornecedor), "IDCLASSIFICACAO": str(classif),
        "DOCUMENTO": f"NF {doc_p}", "CANCELADA": "N", "Tipo": CLASSIF[classif][2],
    })


for y, m in meses(INICIO, HORIZONTE):
    n = parque[(y, m)]
    anos = (y - 2024) + (m - 1) / 12  # tempo desde o início, para reajustes
    reaj = 1.045 ** anos
    receita_mova = n * 0.88 * 1250 * sazonal(m) * reaj

    # MOVA
    folha = (24_000 + 68 * n) * reaj
    conta_pagar(MOVA, 17, dia(y, m, 5), folha * 0.6, 900)
    conta_pagar(MOVA, 17, dia(y, m, 20), folha * 0.4, 900)
    conta_pagar(MOVA, 113, dia(y, m, 20), folha * 0.29, 901)
    conta_pagar(MOVA, 104, dia(y, m, 10), 108 * n * reaj, 902)
    if m in (1, 2, 3):
        conta_pagar(MOVA, 105, dia(y, m, 15), 255 * n / 3 * reaj, 903)
    conta_pagar(MOVA, 106, dia(y, m, 12), 26 * n, 904)
    for _ in range(rnd.randint(4, 7)):
        conta_pagar(MOVA, 154, dia(y, m, rnd.randint(1, 28)), 92 * n / 5.5 * rnd.uniform(0.7, 1.3) * reaj, rnd.choice([905, 906, 907]))
    for _ in range(rnd.randint(3, 6)):
        conta_pagar(MOVA, 107, dia(y, m, rnd.randint(1, 28)), 58 * n / 4.5 * rnd.uniform(0.7, 1.3) * reaj, rnd.choice([908, 909]))
    conta_pagar(MOVA, 101, dia(y, m, 8), 9_000 if y == 2024 else (11_500 if y == 2025 else 13_800), 910)
    conta_pagar(MOVA, 102, dia(y, m, 18), rnd.uniform(1_500, 2_400) * reaj, 911)
    conta_pagar(MOVA, 103, dia(y, m, 18), 690 * reaj, 912)
    conta_pagar(MOVA, 110, dia(y, m, 10), 1_150 * reaj, 913)
    conta_pagar(MOVA, 108, dia(y, m, 25), receita_mova * rnd.uniform(0.02, 0.04), rnd.choice([914, 915]))
    conta_pagar(MOVA, 111, dia(y, m, 20), receita_mova * 0.06, 916)
    conta_pagar(MOVA, 112, dia(y, m, 28), rnd.uniform(300, 650), 917)
    # equipamentos: lote de expansão em 3 parcelas + reposição de 1 a 4 por mês
    lote = LOTES.get((y, m), 0)
    preco = 14_900 * reaj
    if lote:
        for k in range(3):
            conta_pagar(MOVA, 159, dia(y, m, 10 + 10 * k), lote * preco / 3, 918)
    for _ in range(rnd.randint(1, 4)):
        conta_pagar(MOVA, 159, dia(y, m, rnd.randint(1, 28)), preco * rnd.uniform(0.97, 1.03), rnd.choice([918, 919]))

    # VERTA (manutenção)
    receita_verta = (34_000 + 9_000 * anos) * rnd.uniform(0.9, 1.1)
    folha_v = (11_000 + 1_500 * anos)
    conta_pagar(VERTA, 17, dia(y, m, 5), folha_v, 920)
    conta_pagar(VERTA, 113, dia(y, m, 20), folha_v * 0.29, 901)
    conta_pagar(VERTA, 107, dia(y, m, 15), receita_verta * 0.26, 921)
    conta_pagar(VERTA, 101, dia(y, m, 8), 4_800 if y == 2024 else 5_300, 922)
    conta_pagar(VERTA, 102, dia(y, m, 18), rnd.uniform(950, 1_500), 911)
    conta_pagar(VERTA, 111, dia(y, m, 20), receita_verta * 0.06, 916)
    conta_pagar(VERTA, 154, dia(y, m, rnd.randint(5, 25)), rnd.uniform(600, 1_500), 906)

    # PRISMA (holding)
    conta_pagar(PRISMA, 109, dia(y, m, 10), 2_400 * reaj, 923)
    conta_pagar(PRISMA, 112, dia(y, m, 28), rnd.uniform(90, 180), 917)

# pago até hoje (1% fica em atraso); daí para frente fica em aberto
for c in pagar:
    pago_em = c["VENCIMENTO"] + timedelta(days=rnd.choice([0, 0, 0, 1, 2]))
    aberto = pago_em > HOJE or (c["VENCIMENTO"] < HOJE - timedelta(days=20) and rnd.random() < 0.01)
    c["_pago_em"] = None if aberto else pago_em
    c["Baixado"] = c["VALOR"] if aberto else 0

# ------------------------------------------------------------------ contas a receber
receber = []
doc_r = 70_000
clientes_mova = list(range(3_001, 3_420))
clientes_verta = list(range(5_001, 5_160))


def conta_receber(emp: int, classif: int, emissao: date, venc: date, valor: float, cliente: int):
    global doc_r
    doc_r += 1
    receber.append({
        "id": doc_r - 69_000, "IDEMPRESA": emp, "EMISSAO": emissao, "VALOR": money(valor), "VENCIMENTO": venc,
        "IDCLIENTE": cliente, "DESCRICAO": CLASSIF[classif][0], "IDCLASSIFICACAO": classif,
        "DOCUMENTO": doc_r, "CANCELADA": "N", "Tipo": CLASSIF[classif][2],
    })


for y, m in meses(INICIO, HORIZONTE):
    n = parque[(y, m)]
    anos = (y - 2024) + (m - 1) / 12
    reaj = 1.045 ** anos
    # locação: cobrança semanal agrupada por contrato (cada documento = um cliente no mês)
    total = n * 0.88 * 1250 * sazonal(m) * reaj * rnd.uniform(0.96, 1.04)
    docs = max(30, int(n * 0.88 / 1.6))
    pesos = [rnd.uniform(0.5, 1.5) for _ in range(docs)]
    soma = sum(pesos)
    for p in pesos:
        emissao = dia(y, m, rnd.randint(1, 26))
        conta_receber(MOVA, 201, emissao, emissao + timedelta(days=rnd.choice([3, 5, 7, 7, 10])), total * p / soma, rnd.choice(clientes_mova))
    for _ in range(rnd.randint(2, 6)):
        emissao = dia(y, m, rnd.randint(1, 28))
        conta_receber(MOVA, 202, emissao, emissao + timedelta(days=rnd.choice([0, 15, 30])), rnd.uniform(7_500, 11_500) * reaj, rnd.choice(clientes_mova))
    for _ in range(rnd.randint(5, 14)):
        emissao = dia(y, m, rnd.randint(1, 28))
        conta_receber(MOVA, 203, emissao, emissao + timedelta(days=10), rnd.uniform(150, 1_600), rnd.choice(clientes_mova))
    # VERTA
    receita_verta = (34_000 + 9_000 * anos) * rnd.uniform(0.9, 1.1)
    docs = rnd.randint(28, 45)
    pesos = [rnd.uniform(0.3, 1.7) for _ in range(docs)]
    soma = sum(pesos)
    for p in pesos:
        emissao = dia(y, m, rnd.randint(1, 28))
        classif = 204 if rnd.random() < 0.75 else 205
        conta_receber(VERTA, classif, emissao, emissao + timedelta(days=rnd.choice([0, 7, 14, 28])), receita_verta * p / soma, rnd.choice(clientes_verta))

# a receber só nasce quando a emissão já aconteceu ou é contrato futuro (previsão)
pagamentos = []
for r in receber:
    r["_baixas"] = []
    atraso = rnd.choice([-2, -1, 0, 0, 0, 1, 2, 3, 5, 8]) if rnd.random() > 0.05 else rnd.randint(20, 75)
    pago_em = r["VENCIMENTO"] + timedelta(days=atraso)
    inadimplente = rnd.random() < 0.012
    if pago_em <= HOJE and not inadimplente:
        if r["IDCLASSIFICACAO"] == 202 and rnd.random() < 0.3:
            # venda de seminovo parcelada em duas vezes
            a = money(r["VALOR"] * 0.5)
            r["_baixas"].append((pago_em, a))
            seg = pago_em + timedelta(days=30)
            if seg <= HOJE:
                r["_baixas"].append((seg, money(r["VALOR"] - a)))
        else:
            r["_baixas"].append((pago_em, r["VALOR"]))
    r["SALDO"] = money(r["VALOR"] - sum(v for _, v in r["_baixas"]))
    for data_baixa, v in r["_baixas"]:
        pagamentos.append({**{k: r[k] for k in ("id", "IDEMPRESA", "EMISSAO", "VALOR", "VENCIMENTO", "IDCLIENTE", "DESCRICAO",
                                                 "IDCLASSIFICACAO", "DOCUMENTO", "CANCELADA", "Tipo", "SALDO")},
                           "data baixa": data_baixa, "VALOR2": v})

# ------------------------------------------------------------------ movimento bancário
mov = []


def lanc(banco: str, data: date, cc: str, valor: float, tipo: str, hist: str):
    mov.append({"Banco": banco, "IDEMPRESA": BANCOS[banco][0], "Data": data, "C.C.": cc,
                "VALOR": money(valor), "Tipo": tipo, "COMPLEMENTO_HISTORICO": hist})


eventos = defaultdict(list)  # data -> [(banco, cc, valor com sinal, histórico)]
receb_dia = defaultdict(float)
for p in pagamentos:
    receb_dia[(p["data baixa"], p["IDEMPRESA"], p["Tipo"], p["DESCRICAO"])] += p["VALOR2"]
for (d, emp, cc, desc), v in receb_dia.items():
    eventos[d].append((CC[emp], cc, v, f"RECEBIMENTOS DO DIA - {desc}"))
for c in pagar:
    if c["_pago_em"]:
        eventos[c["_pago_em"]].append((CC[c["IDEMPRESA"]], c["Tipo"], -c["VALOR"],
                                       f"PAGTO {c['DOCUMENTO']} - {CLASSIF[int(c['IDCLASSIFICACAO'])][0]}"))

saldo = {b: s for b, (_, s) in BANCOS.items()}
d = INICIO
while d <= HOJE:
    for banco, cc, v, hist in sorted(eventos.get(d, []), key=lambda e: -e[2]):
        lanc(banco, d, cc, abs(v), "Entrada" if v > 0 else "Saída", hist)
        saldo[banco] += v
    if d.weekday() < 5:
        # MOVA sem caixa: primeiro resgata a própria aplicação, depois pede aporte à PRISMA
        if saldo[CC[MOVA]] < 15_000:
            falta = 60_000 - saldo[CC[MOVA]]
            resg = min(falta, saldo[APLIC_MOVA])
            if resg >= 5_000:
                resg = money(resg)
                lanc(APLIC_MOVA, d, "FINANCEIRO", resg, "Saída", "RESGATE PARA CONTA CORRENTE")
                lanc(CC[MOVA], d, "FINANCEIRO", resg, "Entrada", "RESGATE DE APLICAÇÃO")
                saldo[APLIC_MOVA] -= resg
                saldo[CC[MOVA]] += resg
                falta -= resg
            if falta > 0:
                aporte = float(-(-falta // 25_000) * 25_000)  # arredonda para cima, múltiplos de 25 mil
                if saldo[CC[PRISMA]] < aporte + 10_000:
                    origem = APLIC_PRISMA_BETA if saldo[APLIC_PRISMA_BETA] > saldo[APLIC_PRISMA_ALFA] else APLIC_PRISMA_ALFA
                    lanc(origem, d, "FINANCEIRO", aporte, "Saída", "RESGATE PARA CONTA CORRENTE")
                    lanc(CC[PRISMA], d, "FINANCEIRO", aporte, "Entrada", "RESGATE DE APLICAÇÃO")
                    saldo[origem] -= aporte
                    saldo[CC[PRISMA]] += aporte
                lanc(CC[PRISMA], d, "INVESTIMENTOS", aporte, "Saída", "APORTE DE CAPITAL - MOVA")
                lanc(CC[MOVA], d, "INVESTIMENTOS", aporte, "Entrada", "APORTE DE CAPITAL - PRISMA")
                saldo[CC[PRISMA]] -= aporte
                saldo[CC[MOVA]] += aporte
        # PRISMA mantém um colchão pequeno na conta corrente
        if saldo[CC[PRISMA]] < 8_000:
            v = 20_000.0
            lanc(APLIC_PRISMA_ALFA, d, "FINANCEIRO", v, "Saída", "RESGATE PARA CONTA CORRENTE")
            lanc(CC[PRISMA], d, "FINANCEIRO", v, "Entrada", "RESGATE DE APLICAÇÃO")
            saldo[APLIC_PRISMA_ALFA] -= v
            saldo[CC[PRISMA]] += v
    fim_mes = (d + timedelta(days=1)).month != d.month
    if fim_mes:
        # sobra de caixa vai para a aplicação; aplicações rendem no último dia
        for cc_banco, aplic, alvo in ((CC[MOVA], APLIC_MOVA, 110_000), (CC[VERTA], None, 0)):
            if aplic and saldo[cc_banco] > alvo + 40_000:
                v = money(saldo[cc_banco] - alvo)
                lanc(cc_banco, d, "FINANCEIRO", v, "Saída", "APLICAÇÃO AUTOMÁTICA")
                lanc(aplic, d, "FINANCEIRO", v, "Entrada", "APLICAÇÃO AUTOMÁTICA")
                saldo[cc_banco] -= v
                saldo[aplic] += v
        # VERTA distribui lucro para a holding a cada trimestre
        if d.month in (3, 6, 9, 12) and saldo[CC[VERTA]] > 70_000:
            v = money(saldo[CC[VERTA]] - 50_000)
            lanc(CC[VERTA], d, "FINANCEIRO", v, "Saída", "DISTRIBUIÇÃO DE LUCROS - PRISMA")
            lanc(APLIC_PRISMA_ALFA, d, "FINANCEIRO", v, "Entrada", "DISTRIBUIÇÃO DE LUCROS - VERTA")
            saldo[CC[VERTA]] -= v
            saldo[APLIC_PRISMA_ALFA] += v
        for aplic, taxa in ((APLIC_PRISMA_ALFA, 0.0085), (APLIC_PRISMA_BETA, 0.0095), (APLIC_MOVA, 0.0085)):
            if saldo[aplic] > 0:
                v = money(saldo[aplic] * taxa * rnd.uniform(0.9, 1.1))
                lanc(aplic, d, "FINANCEIRO", v, "Entrada", "RENDIMENTO DE APLICAÇÃO")
                saldo[aplic] += v
    d += timedelta(days=1)

# ------------------------------------------------------------------ saldos mensais por banco
saldos = []
corrente = {b: s for b, (_, s) in BANCOS.items()}
por_mes = defaultdict(lambda: [0.0, 0.0])
for l in mov:
    k = (l["Banco"], l["Data"].year, l["Data"].month)
    por_mes[k][0 if l["Tipo"] == "Entrada" else 1] += l["VALOR"]
for y, m in meses(INICIO, HOJE):
    for banco, (emp, _) in BANCOS.items():
        ent, sai = por_mes[(banco, y, m)]
        ant = corrente[banco]
        atual = ant + ent - sai
        saldos.append({"IDEMPRESA": emp, "ANO": y, "MES": m, "Saldo Anterior": money(ant), "Entradas": money(ent),
                       "Saídas": money(sai), "Saldo Atual": money(atual), "NOME_BANCO": banco})
        corrente[banco] = atual

# ------------------------------------------------------------------ escrita
COLS = {
    "Empresas": ["IDEMPRESA", "Empresa"],
    "Classificações": ["IDCLASSIFICACAO", "IDEMPRESA", "DESCRICAO"],
    "Contas_Pagar": ["IDEMPRESA", "EMISSAO", "VALOR", "VENCIMENTO", "IDFORNECEDOR", "IDCLASSIFICACAO", "DOCUMENTO",
                     "CANCELADA", "Tipo", "Baixado"],
    "Contas_Receber": ["IDEMPRESA", "EMISSAO", "VALOR", "VENCIMENTO", "IDCLIENTE", "DESCRICAO", "IDCLASSIFICACAO",
                       "DOCUMENTO", "CANCELADA", "Tipo", "SALDO"],
    "Contas_Receber_Pagamentos": ["id", "IDEMPRESA", "EMISSAO", "VALOR", "VENCIMENTO", "IDCLIENTE", "DESCRICAO",
                                  "IDCLASSIFICACAO", "DOCUMENTO", "CANCELADA", "Tipo", "SALDO", "data baixa", "VALOR2"],
    "Movimento_Banco": ["Banco", "IDEMPRESA", "Data", "C.C.", "VALOR", "Tipo", "COMPLEMENTO_HISTORICO"],
    "Saldo Bancos": ["IDEMPRESA", "ANO", "MES", "Saldo Anterior", "Entradas", "Saídas", "Saldo Atual", "NOME_BANCO"],
}
tabelas = {
    "Empresas": [{"IDEMPRESA": k, "Empresa": v} for k, v in EMPRESAS.items()],
    "Classificações": [{"IDCLASSIFICACAO": k, "IDEMPRESA": v[1], "DESCRICAO": v[0]} for k, v in sorted(CLASSIF.items())],
    "Contas_Pagar": sorted(pagar, key=lambda r: (r["VENCIMENTO"], r["DOCUMENTO"])),
    "Contas_Receber": receber,
    "Contas_Receber_Pagamentos": sorted(pagamentos, key=lambda r: (r["data baixa"], r["id"])),
    "Movimento_Banco": mov,
    "Saldo Bancos": saldos,
}


def fmt(v):
    if isinstance(v, date):
        return iso(v)
    if isinstance(v, float):
        return f"{v:.2f}"
    return "" if v is None else str(v)


OUT.mkdir(exist_ok=True)
for nome, linhas in tabelas.items():
    with open(OUT / f"{nome}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(COLS[nome])
        for r in linhas:
            w.writerow([fmt(r[c]) for c in COLS[nome]])
    print(f"{nome:28s} {len(linhas):>7,d} linhas")
