"""
Dashboard de Indicadores Econômicos Brasileiros (Banco Central SGS + IPEADATA)

- Desafio 1: até 5 indicadores (BCB e IPEADATA), gráfico de linhas normalizado (base 100)
- Desafio 2: correlação entre dois indicadores, com dispersão e linha de tendência
"""
import hashlib
import json
import time
from datetime import date, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import requests

BASE = Path(__file__).resolve().parents[1]
SAIDAS = BASE / "saidas"
CACHE = BASE / ".cache"
SAIDAS.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)

HEADERS = {"User-Agent": "Mozilla/5.0 (projeto academico - FATEC)"}
BCB_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
IPEA_URL = "http://www.ipeadata.gov.br/api/odata4"

# tipo "nivel"    -> a série já é um nível/índice/taxa (normaliza direto)
# tipo "variacao" -> a série é variação % por período (vira índice acumulado antes de normalizar)
CATALOGO = {
    "bcb:432": {"nome": "Selic - meta Copom (% a.a.)", "tipo": "nivel"},
    "bcb:433": {"nome": "IPCA - variação mensal (%)", "tipo": "variacao"},
    "bcb:1": {"nome": "Dólar comercial - venda (R$)", "tipo": "nivel"},
    "bcb:189": {"nome": "IGP-M - variação mensal (%)", "tipo": "variacao"},
    "bcb:188": {"nome": "INPC - variação mensal (%)", "tipo": "variacao"},
    "bcb:24369": {"nome": "Taxa de desocupação PNAD (%)", "tipo": "nivel"},
    "bcb:24363": {"nome": "IBC-Br - índice de atividade", "tipo": "nivel"},
    # Códigos do IPEADATA: confirme/descubra outros pela opção 3 do menu
    "ipea:PRECOS12_IPCA12": {"nome": "IPCA - índice (IPEA)", "tipo": "nivel"},
    "ipea:BM12_TJOVER12": {"nome": "Selic over - mensal (IPEA)", "tipo": "nivel"},
    "ipea:BM12_ERV12": {"nome": "Câmbio R$/US$ venda - média mensal (IPEA)", "tipo": "nivel"},
    "ipea:IGP12_IGPM12": {"nome": "IGP-M - índice (IPEA)", "tipo": "nivel"},
}


# ----------------------------------------------------------------- HTTP + cache
def get_json(url, params=None, ttl_horas=24):
    chave = hashlib.sha1(f"{url}|{sorted((params or {}).items())}".encode()).hexdigest()
    arq = CACHE / f"{chave}.json"
    if arq.exists() and (time.time() - arq.stat().st_mtime) < ttl_horas * 3600:
        return json.loads(arq.read_text(encoding="utf-8"))

    ultimo_erro = None
    for tentativa in range(3):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=60)
            r.raise_for_status()
            dados = r.json()
            arq.write_text(json.dumps(dados), encoding="utf-8")
            return dados
        except (requests.RequestException, ValueError) as e:
            ultimo_erro = e
            time.sleep(1.5 * (tentativa + 1))
    raise RuntimeError(f"Falha ao consultar {url}: {ultimo_erro}")


# ---------------------------------------------------------------------- BCB SGS
def buscar_bcb(codigo, inicio, fim):
    """Busca uma série do SGS em janelas de 9 anos (a API limita consultas longas)."""
    partes = []
    ini = pd.Timestamp(inicio)
    fim = pd.Timestamp(fim)
    while ini <= fim:
        fim_janela = min(ini + pd.DateOffset(years=9), fim)
        params = {
            "formato": "json",
            "dataInicial": ini.strftime("%d/%m/%Y"),
            "dataFinal": fim_janela.strftime("%d/%m/%Y"),
        }
        try:
            dados = get_json(BCB_URL.format(codigo=codigo), params)
        except RuntimeError as e:
            print(f"  ! BCB {codigo} ({params['dataInicial']}-{params['dataFinal']}): {e}")
            dados = []
        if dados:
            partes.append(pd.DataFrame(dados))
        ini = fim_janela + pd.Timedelta(days=1)

    if not partes:
        return pd.Series(dtype=float)
    df = pd.concat(partes, ignore_index=True)
    df["data"] = pd.to_datetime(df["data"], format="%d/%m/%Y")
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")
    return df.drop_duplicates("data").set_index("data")["valor"].sort_index().dropna()


# ---------------------------------------------------------------------- IPEADATA
def buscar_ipea(codigo, inicio, fim):
    url = f"{IPEA_URL}/ValoresSerie(SERCODIGO='{codigo}')"
    dados = get_json(url).get("value", [])
    if not dados:
        return pd.Series(dtype=float)
    df = pd.DataFrame(dados)
    df["data"] = pd.to_datetime(df["VALDATA"].str[:10], errors="coerce")
    df["valor"] = pd.to_numeric(df["VALVALOR"], errors="coerce")
    s = df.dropna(subset=["data", "valor"]).set_index("data")["valor"].sort_index()
    return s.loc[pd.Timestamp(inicio):pd.Timestamp(fim)]


def buscar_series_ipea(termo, limite=15):
    """Busca séries no catálogo de metadados do IPEADATA pelo nome."""
    t = termo.replace("'", "''")
    base = {"$select": "SERCODIGO,SERNOME,PERNOME,UNINOME", "$top": limite}
    for filtro in (f"contains(tolower(SERNOME),'{t.lower()}')", f"contains(SERNOME,'{t}')"):
        try:
            dados = get_json(f"{IPEA_URL}/Metadados", {**base, "$filter": filtro}, ttl_horas=168)
            if dados.get("value"):
                return pd.DataFrame(dados["value"])
        except RuntimeError:
            continue
    return pd.DataFrame()


# ------------------------------------------------------------------ tratamento
def carregar_indicador(chave, inicio, fim):
    """Retorna série MENSAL (início do mês) pronta para merge, e um aviso se foi reamostrada."""
    fonte, codigo = chave.split(":", 1)
    info = CATALOGO.get(chave, {"nome": chave, "tipo": "nivel"})
    bruto = buscar_bcb(codigo, inicio, fim) if fonte == "bcb" else buscar_ipea(codigo, inicio, fim)
    if bruto.empty:
        raise ValueError(f"Sem dados para {chave}")

    mediana_dias = bruto.index.to_series().diff().dt.days.median()
    if info["tipo"] == "variacao":
        mensal = bruto.resample("MS").apply(lambda x: ((1 + x / 100).prod() - 1) * 100)
        serie = (1 + mensal / 100).cumprod() * 100  # vira índice acumulado
    else:
        serie = bruto.resample("MS").mean()

    aviso = None
    if pd.notna(mediana_dias) and mediana_dias > 40:  # trimestral/anual
        serie = serie.ffill(limit=11)
        aviso = "frequência menor que mensal: valores repetidos (ffill) até o próximo dado"
    serie.name = info["nome"]
    return serie, aviso


def normalizar_base100(df):
    """Recorta o período comum a todas as séries e coloca a primeira data em 100."""
    df = df.dropna(how="any")
    if df.empty:
        raise ValueError("Não há período em comum entre os indicadores escolhidos.")
    return df / df.iloc[0] * 100


def correlacao(df_a, df_b):
    """Retorna dict com r, R², coeficientes da reta e n."""
    x, y = df_a.values.astype(float), df_b.values.astype(float)
    r = float(np.corrcoef(x, y)[0, 1])
    a, b = np.polyfit(x, y, 1)
    return {"r": r, "r2": r**2, "a": float(a), "b": float(b), "n": int(len(x))}


# ---------------------------------------------------------------------- gráficos
def salvar_fig(fig, nome):
    caminho = SAIDAS / f"{nome}_{datetime.now():%Y%m%d_%H%M%S}.html"
    fig.write_html(caminho, include_plotlyjs="cdn")
    print(f"\n✔ Gráfico salvo em: {caminho}")


def desafio1(chaves, inicio, fim, escala_log=False):
    series, avisos = [], []
    for ch in chaves:
        print(f"  buscando {ch} ...")
        s, aviso = carregar_indicador(ch, inicio, fim)
        series.append(s)
        if aviso:
            avisos.append(f"{s.name}: {aviso}")
    df = pd.concat(series, axis=1)
    norm = normalizar_base100(df)

    fig = go.Figure()
    for col in norm.columns:
        fig.add_trace(go.Scatter(x=norm.index, y=norm[col], mode="lines", name=col))
    fig.update_layout(
        title=f"Indicadores normalizados (base 100 = {norm.index[0]:%m/%Y})",
        yaxis_title="Base 100",
        yaxis_type="log" if escala_log else "linear",
        hovermode="x unified",
        template="plotly_white",
    )
    for a in avisos:
        print("  ⚠", a)
    salvar_fig(fig, "economia_comparativo")


def desafio2(chave_x, chave_y, inicio, fim):
    sx, _ = carregar_indicador(chave_x, inicio, fim)
    sy, _ = carregar_indicador(chave_y, inicio, fim)
    df = pd.concat([sx, sy], axis=1).dropna()
    df.columns = ["x", "y"]
    if len(df) < 12:
        raise ValueError("Poucos pontos em comum (menos de 12 meses) para calcular correlação.")

    niveis = correlacao(df["x"], df["y"])
    var = df.pct_change().dropna()
    variacoes = correlacao(var["x"], var["y"])

    print(f"\n  Correlação (níveis):     r = {niveis['r']:.3f}  R² = {niveis['r2']:.3f}  n = {niveis['n']}")
    print(f"  Correlação (variações):  r = {variacoes['r']:.3f}  R² = {variacoes['r2']:.3f}  n = {variacoes['n']}")
    print("  Obs.: correlação em níveis de séries com tendência tende a ser espúria; "
          "compare com a de variações.")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df["x"], y=df["y"], mode="markers", name="meses",
                             text=df.index.strftime("%m/%Y"),
                             marker=dict(color=np.arange(len(df)), colorscale="Viridis",
                                         showscale=True, colorbar=dict(title="tempo →"))))
    xs = np.linspace(df["x"].min(), df["x"].max(), 100)
    fig.add_trace(go.Scatter(x=xs, y=niveis["a"] * xs + niveis["b"], mode="lines",
                             name=f"tendência (r={niveis['r']:.2f})", line=dict(color="crimson")))
    fig.update_layout(
        title=(f"{sx.name} × {sy.name}<br><sup>r níveis = {niveis['r']:.3f} · "
               f"r variações = {variacoes['r']:.3f} · n = {niveis['n']}</sup>"),
        xaxis_title=sx.name, yaxis_title=sy.name, template="plotly_white",
    )
    salvar_fig(fig, "economia_correlacao")


# ------------------------------------------------------------------------- menu
def listar_catalogo():
    chaves = list(CATALOGO)
    print("\nIndicadores disponíveis:")
    for i, ch in enumerate(chaves, 1):
        print(f"  {i:>2}) {CATALOGO[ch]['nome']:<45} [{ch}]")
    return chaves


def ler_escolhas(chaves, maximo):
    entrada = input(f"Escolha até {maximo} (números ou ids como 'bcb:432' / 'ipea:CODIGO', separados por vírgula): ")
    escolhidos = []
    for item in [p.strip() for p in entrada.split(",") if p.strip()]:
        if item.isdigit() and 1 <= int(item) <= len(chaves):
            escolhidos.append(chaves[int(item) - 1])
        elif ":" in item and item.split(":")[0].lower() in ("bcb", "ipea"):
            fonte, cod = item.split(":", 1)
            escolhidos.append(f"{fonte.lower()}:{cod}")
        else:
            print(f"  ignorando '{item}'")
    return list(dict.fromkeys(escolhidos))[:maximo]


def ler_periodo():
    ano = input("Ano inicial [2010]: ").strip() or "2010"
    return f"{int(ano)}-01-01", date.today().isoformat()


def menu():
    while True:
        print("\n=== Indicadores Econômicos (BCB + IPEADATA) ===")
        print("1) Comparar até 5 indicadores (base 100)")
        print("2) Correlação entre 2 indicadores")
        print("3) Buscar série no IPEADATA pelo nome")
        print("0) Sair")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                chaves = ler_escolhas(listar_catalogo(), 5)
                if len(chaves) < 2:
                    print("Escolha pelo menos 2 indicadores.")
                    continue
                ini, fim = ler_periodo()
                log = input("Escala logarítmica? (s/N): ").strip().lower() == "s"
                desafio1(chaves, ini, fim, log)
            elif op == "2":
                chaves = ler_escolhas(listar_catalogo(), 2)
                if len(chaves) != 2:
                    print("Escolha exatamente 2 indicadores.")
                    continue
                ini, fim = ler_periodo()
                desafio2(chaves[0], chaves[1], ini, fim)
            elif op == "3":
                termo = input("Termo (ex.: câmbio, desemprego, salário): ").strip()
                res = buscar_series_ipea(termo)
                print(res.to_string(index=False) if not res.empty else "Nada encontrado.")
                print("Use o SERCODIGO como 'ipea:CODIGO' nas opções 1 e 2.")
            elif op == "0":
                break
        except (ValueError, RuntimeError) as e:
            print(f"\n✖ {e}")


if __name__ == "__main__":
    menu()