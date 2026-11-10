"""
Monitor de Indicadores Agropecuários e Climáticos (IBGE + dados climáticos)

- Produção agrícola: IBGE / SIDRA - Pesquisa Agrícola Municipal (tabela 5457), por UF
- Clima histórico: Open-Meteo Archive (gratuito, sem chave), um ponto por UF

- Desafio 1: escolher UF + cultura e comparar precipitação acumulada x produção
- Desafio 2: mapa de calor da produtividade média por UF, com a chuva sobreposta
"""
import hashlib
import json
import time
import unicodedata
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import requests
from plotly.subplots import make_subplots

BASE = Path(__file__).resolve().parents[1]
SAIDAS = BASE / "saidas"
CACHE = BASE / ".cache"
SAIDAS.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)

IBGE = "https://servicodados.ibge.gov.br/api/v3"
OPEN_METEO = "https://archive-api.open-meteo.com/v1/archive"
MALHA_UF = (f"{IBGE}/malhas/paises/BR?formato=application/vnd.geo+json"
            "&qualidade=minima&intrarregiao=UF")
TABELA_PAM = "5457"          # PAM: lavouras temporárias e permanentes
CLASSIF_PRODUTO = "782"      # classificação "Produto das lavouras"
VARIAVEIS = {"214": "producao_t", "216": "area_colhida_ha", "112": "rendimento_kg_ha"}

# código IBGE: (sigla, nome, latitude, longitude)  -> ponto aproximado do centro do estado.
# Edite as coordenadas se quiser apontar para a principal região produtora de cada UF.
UFS = {
    11: ("RO", "Rondônia", -10.9, -62.8), 12: ("AC", "Acre", -9.0, -70.8),
    13: ("AM", "Amazonas", -4.2, -64.7), 14: ("RR", "Roraima", 2.1, -61.4),
    15: ("PA", "Pará", -3.9, -52.5), 16: ("AP", "Amapá", 1.4, -51.8),
    17: ("TO", "Tocantins", -10.2, -48.3), 21: ("MA", "Maranhão", -5.0, -45.3),
    22: ("PI", "Piauí", -7.7, -42.7), 23: ("CE", "Ceará", -5.1, -39.4),
    24: ("RN", "Rio Grande do Norte", -5.8, -36.6), 25: ("PB", "Paraíba", -7.2, -36.8),
    26: ("PE", "Pernambuco", -8.4, -37.9), 27: ("AL", "Alagoas", -9.6, -36.7),
    28: ("SE", "Sergipe", -10.6, -37.4), 29: ("BA", "Bahia", -12.5, -41.7),
    31: ("MG", "Minas Gerais", -18.5, -44.6), 32: ("ES", "Espírito Santo", -19.6, -40.6),
    33: ("RJ", "Rio de Janeiro", -22.2, -42.5), 35: ("SP", "São Paulo", -22.2, -48.8),
    41: ("PR", "Paraná", -24.6, -51.5), 42: ("SC", "Santa Catarina", -27.4, -50.5),
    43: ("RS", "Rio Grande do Sul", -29.7, -53.5), 50: ("MS", "Mato Grosso do Sul", -20.5, -54.8),
    51: ("MT", "Mato Grosso", -12.9, -55.9), 52: ("GO", "Goiás", -15.9, -49.8),
    53: ("DF", "Distrito Federal", -15.8, -47.8),
}
SIGLA_PARA_COD = {v[0]: k for k, v in UFS.items()}


# ----------------------------------------------------------------- HTTP + cache
def get_json(url, params=None, ttl_horas=24):
    chave = hashlib.sha1(f"{url}|{sorted((params or {}).items())}".encode()).hexdigest()
    arq = CACHE / f"{chave}.json"
    if arq.exists() and (time.time() - arq.stat().st_mtime) < ttl_horas * 3600:
        return json.loads(arq.read_text(encoding="utf-8"))

    ultimo_erro = None
    for tentativa in range(4):
        try:
            r = requests.get(url, params=params, timeout=90)
            if r.status_code == 429:  # limite de requisições
                time.sleep(5 * (tentativa + 1))
                continue
            r.raise_for_status()
            dados = r.json()
            arq.write_text(json.dumps(dados), encoding="utf-8")
            return dados
        except (requests.RequestException, ValueError) as e:
            ultimo_erro = e
            time.sleep(2 * (tentativa + 1))
    raise RuntimeError(f"Falha ao consultar {url}: {ultimo_erro}")


def sem_acento(txt):
    return "".join(c for c in unicodedata.normalize("NFD", txt) if unicodedata.category(c) != "Mn").lower()


# --------------------------------------------------------------------------- IBGE
def listar_culturas():
    """{id_categoria: nome} dos produtos da PAM, lido direto dos metadados da tabela."""
    meta = get_json(f"{IBGE}/agregados/{TABELA_PAM}/metadados", ttl_horas=168)
    for c in meta.get("classificacoes", []):
        if str(c["id"]) == CLASSIF_PRODUTO:
            return {str(cat["id"]): cat["nome"] for cat in c["categorias"]}
    raise RuntimeError("Classificação de produtos não encontrada nos metadados do IBGE.")


def procurar_cultura(termo):
    termo = sem_acento(termo)
    return {i: n for i, n in listar_culturas().items()
            if termo in sem_acento(n) and "total" not in sem_acento(n)}


def buscar_producao(id_cultura, n_anos=10, cod_uf=None):
    """Produção, área colhida e rendimento por UF (DataFrame longo)."""
    loc = f"N3[{cod_uf}]" if cod_uf else "N3[all]"
    url = (f"{IBGE}/agregados/{TABELA_PAM}/periodos/-{n_anos}/variaveis/"
           f"{'|'.join(VARIAVEIS)}?localidades={loc}&classificacao={CLASSIF_PRODUTO}[{id_cultura}]")
    resp = get_json(url)

    linhas = []
    for var in resp:
        nome_var = VARIAVEIS.get(str(var["id"]))
        for res in var.get("resultados", []):
            for s in res.get("series", []):
                cod = int(s["localidade"]["id"])
                for ano, valor in s["serie"].items():
                    linhas.append({"cod_uf": cod, "ano": int(ano), "var": nome_var, "valor": valor})
    if not linhas:
        return pd.DataFrame()

    df = pd.DataFrame(linhas)
    df["valor"] = pd.to_numeric(df["valor"], errors="coerce")  # '-', '...', 'X' viram NaN
    larga = df.pivot_table(index=["cod_uf", "ano"], columns="var", values="valor").reset_index()
    larga["uf"] = larga["cod_uf"].map(lambda c: UFS[c][0])
    return larga


# ------------------------------------------------------------------------- clima
def buscar_clima_uf(cod_uf, ano_ini, ano_fim):
    """Série diária de precipitação (mm) e temperatura média (°C) do ponto da UF."""
    _, _, lat, lon = UFS[cod_uf]
    limite = date.today().replace(month=1, day=1)  # evita pedir ano corrente incompleto
    fim = min(date(ano_fim, 12, 31), date(limite.year - 1, 12, 31))
    params = {
        "latitude": lat, "longitude": lon,
        "start_date": f"{ano_ini}-01-01", "end_date": fim.isoformat(),
        "daily": "precipitation_sum,temperature_2m_mean",
        "timezone": "America/Sao_Paulo",
    }
    d = get_json(OPEN_METEO, params, ttl_horas=24 * 30)["daily"]
    df = pd.DataFrame(d)
    df["time"] = pd.to_datetime(df["time"])
    return df


def agregar_clima(df_diario, meses=None):
    """Precipitação acumulada e temperatura média por ano (opcionalmente só certos meses)."""
    df = df_diario.copy()
    if meses:
        df = df[df["time"].dt.month.isin(meses)]
    g = df.groupby(df["time"].dt.year).agg(
        precip_mm=("precipitation_sum", "sum"),
        temp_media=("temperature_2m_mean", "mean"),
    )
    g.index.name = "ano"
    return g.reset_index()


# ---------------------------------------------------------------------- gráficos
def salvar_fig(fig, nome):
    caminho = SAIDAS / f"{nome}_{datetime.now():%Y%m%d_%H%M%S}.html"
    fig.write_html(caminho, include_plotlyjs="cdn")
    print(f"\n✔ Gráfico salvo em: {caminho}")


def desafio1(sigla_uf, id_cultura, nome_cultura, n_anos=10, meses=None):
    cod = SIGLA_PARA_COD[sigla_uf]
    prod = buscar_producao(id_cultura, n_anos, cod)
    if prod.empty or prod["producao_t"].dropna().empty:
        raise ValueError(f"O IBGE não tem produção de {nome_cultura} em {sigla_uf} no período.")

    clima = agregar_clima(buscar_clima_uf(cod, int(prod["ano"].min()), int(prod["ano"].max())), meses)
    df = prod.merge(clima, on="ano", how="inner").sort_values("ano")
    if len(df) < 3:
        raise ValueError("Poucos anos em comum entre produção e clima.")

    r_prod = df["precip_mm"].corr(df["producao_t"])
    r_rend = df["precip_mm"].corr(df["rendimento_kg_ha"])
    print(f"\n  Correlação precipitação x produção:     {r_prod:.2f}")
    print(f"  Correlação precipitação x rendimento:   {r_rend:.2f}  (n = {len(df)} anos)")

    janela = "ano civil" if not meses else f"meses {','.join(map(str, meses))}"
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(x=df["ano"], y=df["producao_t"], name="Produção (t)", opacity=0.75), secondary_y=False)
    fig.add_trace(go.Scatter(x=df["ano"], y=df["precip_mm"], name=f"Precipitação ({janela}, mm)",
                             mode="lines+markers", line=dict(color="royalblue", width=3)), secondary_y=True)
    fig.add_trace(go.Scatter(x=df["ano"], y=df["rendimento_kg_ha"], name="Rendimento (kg/ha)",
                             mode="lines+markers", line=dict(color="seagreen", dash="dot")), secondary_y=True)
    fig.update_layout(
        title=(f"{nome_cultura} em {UFS[cod][1]}: chuva x produção<br>"
               f"<sup>r(chuva, produção) = {r_prod:.2f} · r(chuva, rendimento) = {r_rend:.2f}</sup>"),
        template="plotly_white", hovermode="x unified", xaxis=dict(dtick=1),
    )
    fig.update_yaxes(title_text="Produção (t)", secondary_y=False)
    fig.update_yaxes(title_text="mm  /  kg por ha", secondary_y=True)
    salvar_fig(fig, f"agro_{sigla_uf}_{sem_acento(nome_cultura).split()[0]}")


def desafio2(id_cultura, nome_cultura, n_anos=10):
    prod = buscar_producao(id_cultura, n_anos)
    prod = prod.dropna(subset=["rendimento_kg_ha"])
    if prod.empty:
        raise ValueError(f"Sem dados de {nome_cultura} no período.")
    por_uf = prod.groupby("cod_uf").agg(
        rendimento=("rendimento_kg_ha", "mean"), ano_ini=("ano", "min"), ano_fim=("ano", "max")
    ).reset_index()

    # clima só das UFs que de fato produzem (menos chamadas à API)
    ano_ini, ano_fim = int(prod["ano"].min()), int(prod["ano"].max())
    registros = []
    for i, cod in enumerate(por_uf["cod_uf"], 1):
        print(f"  clima {UFS[cod][0]} ({i}/{len(por_uf)}) ...")
        c = agregar_clima(buscar_clima_uf(cod, ano_ini, ano_fim))
        registros.append({"cod_uf": cod, "precip_media_mm": c["precip_mm"].mean(),
                          "temp_media": c["temp_media"].mean()})
        time.sleep(0.8)
    df = por_uf.merge(pd.DataFrame(registros), on="cod_uf")
    df["uf"] = df["cod_uf"].map(lambda c: UFS[c][0])
    df["lat"] = df["cod_uf"].map(lambda c: UFS[c][2])
    df["lon"] = df["cod_uf"].map(lambda c: UFS[c][3])
    df["codarea"] = df["cod_uf"].astype(str)

    geo = get_json(MALHA_UF, ttl_horas=24 * 30)
    fig = go.Figure()
    fig.add_trace(go.Choropleth(
        geojson=geo, featureidkey="properties.codarea", locations=df["codarea"],
        z=df["rendimento"], colorscale="YlGn", marker_line_color="white",
        colorbar=dict(title="Rendimento<br>médio (kg/ha)"), name="Produtividade",
        text=df["uf"], hovertemplate="%{text}<br>%{z:,.0f} kg/ha<extra></extra>",
    ))
    fig.add_trace(go.Scattergeo(
        lon=df["lon"], lat=df["lat"], mode="markers+text", text=df["uf"], textposition="top center",
        marker=dict(size=(df["precip_media_mm"] / df["precip_media_mm"].max() * 28 + 6),
                    color="rgba(30,90,200,0.45)", line=dict(color="royalblue", width=1)),
        customdata=df[["precip_media_mm", "temp_media"]],
        hovertemplate="%{text}<br>Chuva média: %{customdata[0]:,.0f} mm/ano"
                      "<br>Temp. média: %{customdata[1]:.1f} °C<extra></extra>",
        name="Precipitação (tamanho)",
    ))
    fig.update_geos(fitbounds="locations", visible=False)
    fig.update_layout(
        title=(f"Produtividade média de {nome_cultura} por UF ({ano_ini}-{ano_fim})<br>"
               "<sup>Círculos azuis: precipitação média anual (maior círculo = mais chuva)</sup>"),
        template="plotly_white", height=700, margin=dict(l=0, r=0, t=80, b=0),
    )
    salvar_fig(fig, f"agro_mapa_{sem_acento(nome_cultura).split()[0]}")


# -------------------------------------------------------------------------- menu
def escolher_cultura():
    termo = input("Cultura (ex.: soja, milho, cana, arroz, trigo, feijão, café, algodão): ").strip()
    achadas = procurar_cultura(termo)
    if not achadas:
        print("Nenhuma cultura encontrada.")
        return None, None
    itens = list(achadas.items())
    if len(itens) == 1:
        return itens[0]
    for i, (_, nome) in enumerate(itens, 1):
        print(f"  {i}) {nome}")
    esc = input("Qual? [1]: ").strip() or "1"
    if not esc.isdigit() or not (1 <= int(esc) <= len(itens)):
        return None, None
    return itens[int(esc) - 1]


def menu():
    while True:
        print("\n=== Monitor Agro-Climático (IBGE + Open-Meteo) ===")
        print("1) Gráfico: precipitação x produção (UF + cultura)")
        print("2) Mapa de calor: produtividade média por UF + chuva")
        print("0) Sair")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                uf = input("UF (sigla, ex.: MT): ").strip().upper()
                if uf not in SIGLA_PARA_COD:
                    print("UF inválida.")
                    continue
                id_c, nome = escolher_cultura()
                if not id_c:
                    continue
                n = int(input("Quantos anos? [10]: ").strip() or 10)
                meses_txt = input("Meses da safra, ex. 10,11,12,1,2,3 (ENTER = ano todo): ").strip()
                meses = [int(m) for m in meses_txt.split(",") if m.strip().isdigit()] or None
                desafio1(uf, id_c, nome, n, meses)
            elif op == "2":
                id_c, nome = escolher_cultura()
                if not id_c:
                    continue
                n = int(input("Quantos anos? [10]: ").strip() or 10)
                desafio2(id_c, nome, n)
            elif op == "0":
                break
        except (ValueError, RuntimeError, KeyError) as e:
            print(f"\n✖ {e}")


if __name__ == "__main__":
    menu()