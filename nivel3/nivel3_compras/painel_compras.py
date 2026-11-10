"""
Painel de Compras Públicas Federais (API de Dados Abertos do Compras.gov.br)

- Desafio 1: mapa de calor do Brasil com o valor total homologado por UF
- Desafio 2: ranking dos 10 fornecedores com maior valor no período, com filtro por
             ramo de negócio (classe do catálogo CATMAT/CATSER)
- Extras: ranking de órgãos e evolução mensal de valores; fornecedores (SICAF) por UF

Endpoints usados (Manual da API do Compras.gov.br, v2.0 - fev/2026):
  /modulo-contratacoes/1_consultarContratacoes_PNCP_14133   (compras: órgão, UF, valores)
  /modulo-contratacoes/3_consultarResultadoItensContratacoes_PNCP_14133 (fornecedores vencedores)
  /modulo-contratacoes/2_consultarItensContratacoes_PNCP_14133 (itens por classe: ramo de negócio)
  /modulo-material/2_consultarClasseMaterial, /modulo-servico/4_consultarClasseServico
  /modulo-fornecedor/1_consultarFornecedor                 (SICAF)
"""
import hashlib
import json
import time
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import folium
import pandas as pd
import plotly.graph_objects as go
import requests
from plotly.subplots import make_subplots

BASE = Path(__file__).resolve().parents[1]
SAIDAS = BASE / "saidas"
CACHE = BASE / ".cache"
SAIDAS.mkdir(parents=True, exist_ok=True)
CACHE.mkdir(parents=True, exist_ok=True)

API = "https://dadosabertos.compras.gov.br"
MALHA_UF = ("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
            "?formato=application/vnd.geo+json&qualidade=minima&intrarregiao=UF")
HEADERS = {"accept": "application/json", "User-Agent": "Mozilla/5.0 (projeto academico - FATEC)"}

COD_UF = {"RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15, "AP": 16, "TO": 17, "MA": 21,
          "PI": 22, "CE": 23, "RN": 24, "PB": 25, "PE": 26, "AL": 27, "SE": 28, "BA": 29,
          "MG": 31, "ES": 32, "RJ": 33, "SP": 35, "PR": 41, "SC": 42, "RS": 43, "MS": 50,
          "MT": 51, "GO": 52, "DF": 53}
# Modalidades (Manual, seção 10.1): 5 pregão, 6 dispensa, 7 inexigibilidade, 3 concorrência...
MODALIDADES_PADRAO = [5, 6]


# ------------------------------------------------------------- HTTP, cache, paginação
def get_json(url, params=None, ttl_horas=12):
    chave = hashlib.sha1(f"{url}|{sorted((params or {}).items())}".encode()).hexdigest()
    arq = CACHE / f"{chave}.json"
    if arq.exists() and (time.time() - arq.stat().st_mtime) < ttl_horas * 3600:
        return json.loads(arq.read_text(encoding="utf-8"))

    ultimo_erro = None
    for tentativa in range(4):
        try:
            r = requests.get(url, params=params, headers=HEADERS, timeout=90)
            if r.status_code == 429:
                time.sleep(5 * (tentativa + 1))
                continue
            if r.status_code in (204, 404):
                return {"resultado": [], "totalPaginas": 0}
            r.raise_for_status()
            dados = r.json()
            arq.write_text(json.dumps(dados), encoding="utf-8")
            return dados
        except (requests.RequestException, ValueError) as e:
            ultimo_erro = e
            if isinstance(e, requests.HTTPError) and e.response is not None and e.response.status_code == 400:
                break  # parâmetro inválido: não adianta tentar de novo
            time.sleep(2 * (tentativa + 1))
    raise RuntimeError(f"Falha ao consultar {url}: {ultimo_erro}")


def get_paginado(caminho, params, max_paginas=10, tamanho=500):
    """A API pagina por número de página (?pagina=1,2,...) e devolve totalPaginas."""
    registros = []
    usar_tamanho = tamanho is not None
    pagina = 1
    while pagina <= max_paginas:
        p = dict(params, pagina=pagina)
        if usar_tamanho:
            p["tamanhoPagina"] = tamanho
        try:
            dados = get_json(f"{API}{caminho}", p)
        except RuntimeError:
            if usar_tamanho and pagina == 1:  # endpoint que não aceita tamanhoPagina
                usar_tamanho = False
                continue
            raise
        registros.extend(dados.get("resultado", []))
        if pagina >= (dados.get("totalPaginas") or 0):
            break
        pagina += 1
    return registros


def janelas(ini, fim, dias=30):
    a = date.fromisoformat(ini)
    z = date.fromisoformat(fim)
    while a <= z:
        b = min(a + timedelta(days=dias - 1), z)
        yield a.isoformat(), b.isoformat()
        a = b + timedelta(days=1)


def sem_acento(txt):
    return "".join(c for c in unicodedata.normalize("NFD", str(txt)) if unicodedata.category(c) != "Mn").lower()


def num(serie):
    return pd.to_numeric(serie, errors="coerce").fillna(0)


# ----------------------------------------------------------------------- coleta
def buscar_contratacoes(ini, fim, modalidades, max_paginas):
    linhas = []
    for mod in modalidades:
        for a, b in janelas(ini, fim):
            print(f"  contratações modalidade {mod}: {a} a {b} ...")
            linhas += get_paginado(
                "/modulo-contratacoes/1_consultarContratacoes_PNCP_14133",
                {"dataPublicacaoPncpInicial": a, "dataPublicacaoPncpFinal": b, "codigoModalidade": mod},
                max_paginas)
    df = pd.DataFrame(linhas)
    if df.empty:
        raise ValueError("A API não retornou contratações para esse período/modalidades.")
    df["valor_homologado"] = num(df.get("valorTotalHomologado", 0))
    df["valor_estimado"] = num(df.get("valorTotalEstimado", 0))
    df["data"] = pd.to_datetime(df["dataPublicacaoPncp"], errors="coerce")
    return df


def buscar_resultados(ini, fim, max_paginas):
    linhas = []
    for a, b in janelas(ini, fim):
        print(f"  resultados de itens: {a} a {b} ...")
        linhas += get_paginado(
            "/modulo-contratacoes/3_consultarResultadoItensContratacoes_PNCP_14133",
            {"dataResultadoPncpInicial": a, "dataResultadoPncpFinal": b}, max_paginas)
    df = pd.DataFrame(linhas)
    if df.empty:
        raise ValueError("A API não retornou resultados para esse período.")
    if "dataCancelamentoPncp" in df:
        df = df[df["dataCancelamentoPncp"].isna()]
    df["valor"] = num(df["valorTotalHomologado"])
    return df


def listar_classes(tipo):
    """Classes do catálogo: M = materiais (CATMAT), S = serviços (CATSER)."""
    if tipo == "M":
        regs = get_paginado("/modulo-material/2_consultarClasseMaterial", {"statusClasse": 1}, 200, 500)
    else:
        regs = get_paginado("/modulo-servico/4_consultarClasseServico", {"statusGrupo": 1}, 200, 500)
    return pd.DataFrame(regs)


def buscar_itens_por_classe(tipo, cod_grupo, cod_classe, ini, fim, max_paginas):
    linhas = []
    for a, b in janelas(ini, fim):
        print(f"  itens da classe {cod_classe}: {a} a {b} ...")
        linhas += get_paginado(
            "/modulo-contratacoes/2_consultarItensContratacoes_PNCP_14133",
            {"materialOuServico": tipo, "codigoGrupo": cod_grupo, "codigoClasse": cod_classe,
             "temResultado": 1, "dataInclusaoPncpInicial": a, "dataInclusaoPncpFinal": b},
            max_paginas)
    df = pd.DataFrame(linhas)
    if df.empty:
        raise ValueError("Nenhum item com resultado para essa classe no período.")
    df["valor"] = num(df["valorTotalResultado"])
    return df


# --------------------------------------------------------------------- saídas
def stamp():
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def salvar_plotly(figs, nome):
    html = "".join(f.to_html(full_html=False, include_plotlyjs="cdn" if i == 0 else False)
                   for i, f in enumerate(figs))
    caminho = SAIDAS / f"{nome}_{stamp()}.html"
    caminho.write_text(f"<html><head><meta charset='utf-8'></head><body>{html}</body></html>", encoding="utf-8")
    print(f"\n✔ Salvo em: {caminho}")


def moeda(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def desafio1_mapa(df):
    por_uf = (df.groupby("unidadeOrgaoUfSigla")["valor_homologado"].sum()
                .rename_axis("uf").reset_index())
    por_uf["codarea"] = por_uf["uf"].map(COD_UF).astype("Int64").astype(str)
    por_uf = por_uf[por_uf["codarea"] != "<NA>"]

    geo = get_json(MALHA_UF, ttl_horas=24 * 30)
    mapa = folium.Map(location=[-14.2, -51.9], zoom_start=4, tiles="OpenStreetMap")
    folium.Choropleth(
        geo_data=geo, data=por_uf, columns=["codarea", "valor_homologado"],
        key_on="feature.properties.codarea", fill_color="YlOrRd", fill_opacity=0.8,
        line_opacity=0.4, legend_name="Valor total homologado (R$)", nan_fill_color="#eeeeee",
    ).add_to(mapa)
    valores = dict(zip(por_uf["codarea"], por_uf["valor_homologado"]))
    for f in geo["features"]:
        v = valores.get(f["properties"]["codarea"], 0)
        f["properties"]["tooltip"] = moeda(v)
    folium.GeoJson(geo, style_function=lambda _: {"fillOpacity": 0, "weight": 0},
                   tooltip=folium.GeoJsonTooltip(fields=["tooltip"], aliases=["Total:"])).add_to(mapa)

    caminho = SAIDAS / f"compras_mapa_uf_{stamp()}.html"
    mapa.save(caminho)
    print(f"\n✔ Mapa salvo em: {caminho}")
    print(por_uf.sort_values("valor_homologado", ascending=False).head(10)
          .assign(valor_homologado=lambda d: d["valor_homologado"].map(moeda))[["uf", "valor_homologado"]]
          .to_string(index=False))


def top10_fornecedores(df, col_id, col_nome, col_valor, titulo, nome_arq):
    rank = (df.groupby([col_id, col_nome])[col_valor].sum().reset_index()
              .sort_values(col_valor, ascending=False).head(10))
    print("\nTop 10 fornecedores:")
    for i, r in enumerate(rank.itertuples(index=False), 1):
        print(f"  {i:>2}. {str(r[1])[:50]:<50} {moeda(r[2])}")
    fig = go.Figure(go.Bar(
        x=rank[col_valor][::-1], y=rank[col_nome].astype(str).str[:45][::-1], orientation="h",
        marker_color="seagreen", text=[moeda(v) for v in rank[col_valor][::-1]], textposition="outside"))
    fig.update_layout(title=titulo, template="plotly_white", height=550,
                      xaxis_title="Valor total (R$)", margin=dict(l=300, r=120))
    salvar_plotly([fig], nome_arq)


def ranking_orgaos_e_evolucao(df):
    orgaos = (df.groupby("orgaoEntidadeRazaoSocial")["valor_homologado"].sum()
                .sort_values(ascending=False).head(10))
    mensal = df.dropna(subset=["data"]).groupby(df["data"].dt.to_period("M").dt.to_timestamp())[
        ["valor_homologado", "valor_estimado"]].sum()

    fig1 = go.Figure(go.Bar(x=orgaos.values[::-1], y=[s[:45] for s in orgaos.index[::-1]],
                            orientation="h", marker_color="steelblue"))
    fig1.update_layout(title="Top 10 órgãos por valor homologado", template="plotly_white",
                       height=500, margin=dict(l=300))
    fig2 = make_subplots()
    fig2.add_trace(go.Scatter(x=mensal.index, y=mensal["valor_homologado"], name="Homologado", mode="lines+markers"))
    fig2.add_trace(go.Scatter(x=mensal.index, y=mensal["valor_estimado"], name="Estimado", mode="lines+markers"))
    fig2.update_layout(title="Valores por mês de publicação", template="plotly_white", yaxis_title="R$")
    salvar_plotly([fig1, fig2], "compras_orgaos")


def fornecedores_sicaf_por_uf(max_paginas):
    regs = get_paginado("/modulo-fornecedor/1_consultarFornecedor", {"ativo": "true"}, max_paginas, 500)
    df = pd.DataFrame(regs)
    if df.empty:
        raise ValueError("A API de fornecedores não retornou dados.")
    col_uf = next((c for c in df.columns if sem_acento(c) in ("uf", "siglauf", "ufsigla", "estado", "ufnome")), None)
    if not col_uf:
        print("Colunas retornadas:", list(df.columns))
        raise ValueError("Não achei a coluna de UF; ajuste col_uf conforme as colunas acima.")
    cont = df[col_uf].value_counts().head(27)
    fig = go.Figure(go.Bar(x=cont.index, y=cont.values, marker_color="indianred"))
    fig.update_layout(title=f"Fornecedores ativos por UF (amostra das primeiras {len(df):,} linhas)",
                      template="plotly_white", yaxis_title="Fornecedores")
    salvar_plotly([fig], "compras_fornecedores_uf")


# ------------------------------------------------------------------------- menu
def ler_periodo():
    padrao_ini = (date.today() - timedelta(days=90)).isoformat()
    ini = input(f"Data inicial AAAA-MM-DD [{padrao_ini}]: ").strip() or padrao_ini
    fim = input(f"Data final   AAAA-MM-DD [{date.today().isoformat()}]: ").strip() or date.today().isoformat()
    date.fromisoformat(ini), date.fromisoformat(fim)  # valida
    paginas = int(input("Máx. de páginas (500 registros cada) por janela de 30 dias [5]: ").strip() or 5)
    return ini, fim, paginas


def ler_modalidades():
    txt = input("Modalidades (5=pregão, 6=dispensa, 7=inexigibilidade, 3=concorrência) [5,6]: ").strip()
    mods = [int(m) for m in txt.split(",") if m.strip().isdigit()]
    return mods or MODALIDADES_PADRAO


def escolher_classe():
    tipo = (input("Ramo: [M]ateriais ou [S]erviços? [M]: ").strip().upper() or "M")[0]
    termo = sem_acento(input("Parte do nome da classe (ex.: informatica, limpeza, medicamento): ").strip())
    classes = listar_classes(tipo)
    if classes.empty:
        raise ValueError("Não consegui listar as classes do catálogo.")
    achadas = classes[classes["nomeClasse"].map(sem_acento).str.contains(termo, na=False)].head(15)
    if achadas.empty:
        raise ValueError("Nenhuma classe com esse termo.")
    achadas = achadas.reset_index(drop=True)
    for i, r in achadas.iterrows():
        print(f"  {i + 1:>2}) [{r['codigoClasse']}] {r['nomeClasse']}  (grupo {r['codigoGrupo']})")
    esc = int(input("Qual? [1]: ").strip() or 1)
    r = achadas.iloc[esc - 1]
    return tipo, int(r["codigoGrupo"]), int(r["codigoClasse"]), r["nomeClasse"]


def menu():
    while True:
        print("\n=== Painel de Compras Públicas Federais ===")
        print("1) Mapa de calor: valor homologado por UF")
        print("2) Ranking top 10 fornecedores (filtro opcional por ramo)")
        print("3) Ranking de órgãos + evolução mensal")
        print("4) Fornecedores (SICAF) por UF - amostra")
        print("0) Sair")
        op = input("Opção: ").strip()
        try:
            if op == "1":
                ini, fim, pag = ler_periodo()
                desafio1_mapa(buscar_contratacoes(ini, fim, ler_modalidades(), pag))
            elif op == "2":
                ini, fim, pag = ler_periodo()
                if input("Filtrar por ramo de negócio? (s/N): ").strip().lower() == "s":
                    tipo, grupo, classe, nome = escolher_classe()
                    df = buscar_itens_por_classe(tipo, grupo, classe, ini, fim, pag)
                    top10_fornecedores(df, "codFornecedor", "nomeFornecedor", "valor",
                                       f"Top 10 fornecedores - {nome} ({ini} a {fim})", "compras_top10_ramo")
                else:
                    df = buscar_resultados(ini, fim, pag)
                    top10_fornecedores(df, "niFornecedor", "nomeRazaoSocialFornecedor", "valor",
                                       f"Top 10 fornecedores ({ini} a {fim})", "compras_top10")
            elif op == "3":
                ini, fim, pag = ler_periodo()
                ranking_orgaos_e_evolucao(buscar_contratacoes(ini, fim, ler_modalidades(), pag))
            elif op == "4":
                fornecedores_sicaf_por_uf(int(input("Máx. de páginas [10]: ").strip() or 10))
            elif op == "0":
                break
        except (ValueError, RuntimeError) as e:
            print(f"\n✖ {e}")


if __name__ == "__main__":
    menu()