"""Busca e compara estatísticas de jogadores da NBA com a API-Sports."""

import os
import re
import time
import unicodedata
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd
import requests
from dotenv import load_dotenv


# ============================================================
# CONFIGURAÇÕES
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "nivel2" / "saidas"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(ROOT / ".env")

API_KEY = os.getenv("API_SPORTS_KEY", "").strip()
BASE_URL = "https://v1.basketball.api-sports.io"
ID_LIGA_NBA = 12
TIMEOUT = 30

# Limite informado pelo plano gratuito: 10 requisições/minuto.
INTERVALO_REQUISICOES = 6.5
ULTIMA_REQUISICAO = 0.0

CABECALHOS = {"x-apisports-key": API_KEY}


# ============================================================
# REQUISIÇÕES
# ============================================================

def requisitar(endpoint, params=None, retentar=True):
    """Executa uma requisição GET respeitando o limite por minuto."""
    global ULTIMA_REQUISICAO

    if not API_KEY:
        raise RuntimeError(
            "A chave API_SPORTS_KEY não foi encontrada no .env."
        )

    url = f"{BASE_URL}/{endpoint.lstrip('/')}"

    for tentativa in range(2):
        espera = INTERVALO_REQUISICOES - (
            time.monotonic() - ULTIMA_REQUISICAO
        )

        if ULTIMA_REQUISICAO > 0 and espera > 0:
            time.sleep(espera)

        ULTIMA_REQUISICAO = time.monotonic()

        try:
            resposta = requests.get(
                url,
                headers=CABECALHOS,
                params=params or {},
                timeout=TIMEOUT,
            )
        except requests.exceptions.Timeout as erro:
            raise RuntimeError(
                f"Tempo esgotado ao consultar {endpoint}."
            ) from erro
        except requests.exceptions.ConnectionError as erro:
            raise RuntimeError(
                "Falha de conexão. Verifique sua internet."
            ) from erro
        except requests.exceptions.RequestException as erro:
            raise RuntimeError(
                f"Erro na requisição: {erro}"
            ) from erro

        try:
            dados = resposta.json()
        except ValueError as erro:
            raise RuntimeError(
                f"Resposta inválida da API: HTTP {resposta.status_code}."
            ) from erro

        if resposta.status_code in (401, 403):
            raise RuntimeError(
                "A API recusou a chave ou o acesso ao endpoint. "
                "Confira a chave e as permissões do plano."
            )

        erros_api = dados.get("errors")

        if resposta.status_code == 429 or (
            isinstance(erros_api, dict)
            and "rateLimit" in erros_api
        ):
            if retentar and tentativa == 0:
                print(
                    "\nLimite de requisições atingido. "
                    "Aguardando 65 segundos..."
                )
                time.sleep(65)
                continue

            raise RuntimeError(
                "Limite de requisições atingido. "
                "Aguarde antes de executar novamente."
            )

        if erros_api:
            raise RuntimeError(
                f"Erro informado pela API: {erros_api}"
            )

        if not resposta.ok:
            raise RuntimeError(
                f"Erro HTTP {resposta.status_code}: "
                f"{dados.get('message', resposta.text[:300])}"
            )

        return dados.get("response", [])

    raise RuntimeError("Não foi possível concluir a requisição.")


# ============================================================
# NOMES DOS JOGADORES
# ============================================================

def normalizar_nome(nome):
    """Normaliza acentos, espaços e maiúsculas/minúsculas."""
    nome = unicodedata.normalize("NFKD", str(nome))
    nome = "".join(
        c for c in nome if not unicodedata.combining(c)
    )
    nome = nome.lower().strip()
    nome = re.sub(r"[^a-z0-9\s]", " ", nome)
    return re.sub(r"\s+", " ", nome)


def nomes_equivalentes(nome_api, nome_informado):
    """Compara nomes completos, mesmo com ordem diferente."""
    nome_api = normalizar_nome(nome_api)
    nome_informado = normalizar_nome(nome_informado)

    return (
        nome_api == nome_informado
        or sorted(nome_api.split()) == sorted(nome_informado.split())
    )


def nome_do_jogador(jogador):
    """Obtém o nome do jogador da resposta da API."""
    nome = jogador.get("name")

    if nome:
        return str(nome)

    pessoa = jogador.get("player", {})
    if isinstance(pessoa, dict):
        return str(pessoa.get("name", ""))

    return ""


# ============================================================
# TIMES E ELENCOS
# ============================================================

def consultar_times(temporada):
    """Tenta formatos de temporada documentados pela API."""
    formatos = [temporada]

    # Se a temporada estiver no formato YYYY-YYYY, tenta também
    # o ano final, pois o plano pode aceitar esse formato.
    if re.fullmatch(r"\d{4}-\d{4}", temporada):
        formatos.append(temporada.split("-")[1])

    for formato in dict.fromkeys(formatos):
        print(f"Consultando times na temporada {formato}...")

        times = requisitar(
            "teams",
            {
                "league": ID_LIGA_NBA,
                "season": formato,
            },
        )

        if times:
            print(f"Times retornados pela API: {len(times)}")
            return times, formato

        print(
            f"Nenhum time retornado para {formato}. "
            "Tentando outro formato..."
        )

    raise RuntimeError(
        "A API não retornou times para os formatos de temporada "
        f"testados: {', '.join(dict.fromkeys(formatos))}. "
        "Isso pode indicar falta de cobertura da temporada no plano."
    )


def buscar_jogadores(nomes, temporada):
    """Procura os dois jogadores em uma única varredura de elencos."""
    nomes_unicos = list(dict.fromkeys(nomes))
    encontrados = {}

    times, temporada_utilizada = consultar_times(temporada)

    print("\nProcurando os jogadores nos elencos...")

    for indice, time_api in enumerate(times, start=1):
        if len(encontrados) == len(nomes_unicos):
            break

        time_id = time_api.get("id")
        nome_time = time_api.get("name", "Time desconhecido")

        if not time_id:
            continue

        elenco = requisitar(
            "players",
            {
                "team": time_id,
                "season": temporada_utilizada,
            },
        )

        for jogador in elenco:
            nome_api = nome_do_jogador(jogador)

            if not nome_api:
                continue

            for nome_informado in nomes_unicos:
                if nome_informado in encontrados:
                    continue

                if nomes_equivalentes(nome_api, nome_informado):
                    jogador_encontrado = dict(jogador)
                    jogador_encontrado["_time_consultado"] = nome_time
                    jogador_encontrado["_temporada_api"] = (
                        temporada_utilizada
                    )

                    encontrados[nome_informado] = jogador_encontrado

                    print(
                        f"Encontrado: {nome_api} — {nome_time}"
                    )

        print(
            f"Times consultados: {indice}/{len(times)} | "
            f"Jogadores encontrados: "
            f"{len(encontrados)}/{len(nomes_unicos)}"
        )

    ausentes = [
        nome for nome in nomes_unicos
        if nome not in encontrados
    ]

    if ausentes:
        raise RuntimeError(
            "Jogador(es) não encontrado(s): "
            + ", ".join(ausentes)
            + ". Confira a grafia ou tente outra temporada."
        )

    return encontrados


# ============================================================
# ESTATÍSTICAS
# ============================================================

def obter_estatisticas(jogador_id, temporada):
    """Busca as estatísticas de jogos de um jogador."""
    registros = requisitar(
        "games/statistics/players",
        {
            "player": jogador_id,
            "season": temporada,
        },
    )

    if not registros:
        raise RuntimeError(
            f"A API não retornou estatísticas para o ID {jogador_id} "
            f"na temporada {temporada}. Verifique a cobertura do plano."
        )

    return registros


def para_numero(valor):
    """Converte valores da API em números."""
    if valor is None or isinstance(valor, bool):
        return 0.0

    if isinstance(valor, (int, float)):
        return float(valor)

    if isinstance(valor, dict):
        for chave in ("total", "value", "average", "avg"):
            if valor.get(chave) is not None:
                return para_numero(valor[chave])
        return 0.0

    if isinstance(valor, str):
        valor = valor.strip()

        if not valor or valor in ("-", "--"):
            return 0.0

        if re.fullmatch(r"\d+:\d{1,2}", valor):
            minutos, segundos = valor.split(":")
            return int(minutos) + int(segundos) / 60

        valor = valor.replace("%", "").replace(",", ".")

        try:
            return float(valor)
        except ValueError:
            return 0.0

    return 0.0


def obter_metrica(registro, *chaves):
    """Obtém a primeira métrica disponível."""
    for chave in chaves:
        if registro.get(chave) is not None:
            return para_numero(registro[chave])
    return 0.0


def resumir_jogador(nome_informado, jogador, registros):
    """Calcula as médias das estatísticas retornadas."""
    nome_api = nome_do_jogador(jogador) or nome_informado

    metricas = {
        "media_pontos": ("points", "pts"),
        "media_rebotes": ("rebounds", "reb"),
        "media_assistencias": ("assists", "ast"),
        "media_roubos": ("steals", "stl"),
        "media_tocos": ("blocks", "blk"),
        "media_turnovers": ("turnovers", "to"),
    }

    acumulados = {nome: [] for nome in metricas}

    for registro in registros:
        if not isinstance(registro, dict):
            continue

        for nome_metrica, chaves in metricas.items():
            acumulados[nome_metrica].append(
                obter_metrica(registro, *chaves)
            )

    quantidade = len(acumulados["media_pontos"])

    if quantidade == 0:
        raise RuntimeError(
            f"Não há registros de estatísticas utilizáveis para {nome_api}."
        )

    resumo = {
        "jogador": nome_api,
        "time": jogador.get("_time_consultado", "Não informado"),
        "partidas_consultadas": quantidade,
    }

    for nome_metrica, valores in acumulados.items():
        resumo[nome_metrica] = sum(valores) / quantidade

    return resumo


# ============================================================
# GRÁFICO
# ============================================================

def gerar_grafico(df):
    """Gera um gráfico de barras comparando três médias."""
    metricas = {
        "Pontos": "media_pontos",
        "Rebotes": "media_rebotes",
        "Assistências": "media_assistencias",
    }

    fig, ax = plt.subplots(figsize=(10, 6))
    posicoes = list(range(len(metricas)))
    largura = 0.35

    for indice, (_, jogador) in enumerate(df.iterrows()):
        valores = [
            jogador[coluna] for coluna in metricas.values()
        ]

        deslocamento = (
            indice - (len(df) - 1) / 2
        ) * largura

        barras = ax.bar(
            [p + deslocamento for p in posicoes],
            valores,
            largura,
            label=jogador["jogador"],
        )

        ax.bar_label(barras, fmt="%.1f", padding=3)

    ax.set_title("Comparação das médias dos jogadores")
    ax.set_ylabel("Média por registro consultado")
    ax.set_xticks(posicoes)
    ax.set_xticklabels(list(metricas.keys()))
    ax.legend()
    ax.grid(axis="y", linestyle="--", alpha=0.3)

    fig.tight_layout()

    caminho = OUTPUT_DIR / "comparacao_jogadores_nba.png"
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)

    print(f"Gráfico salvo em: {caminho}")


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def executar():
    print("\n=== Estatísticas de jogadores da NBA ===")

    if not API_KEY:
        print(
            "\nERRO: API_SPORTS_KEY não foi encontrada no .env."
        )
        return

    primeiro = input(
        "Nome do primeiro jogador (ex.: LeBron James): "
    ).strip()

    segundo = input(
        "Nome do segundo jogador (ex.: Stephen Curry): "
    ).strip()

    ano = input(
        "Temporada (ex.: 2022, 2023 ou 2024): "
    ).strip()

    if not primeiro or not segundo:
        print("\nInforme os nomes dos dois jogadores.")
        return

    if normalizar_nome(primeiro) == normalizar_nome(segundo):
        print("\nInforme dois jogadores diferentes.")
        return

    temporadas = {
        "2022": "2021-2022",
        "2023": "2022-2023",
        "2024": "2023-2024",
    }

    if ano not in temporadas:
        print(
            "\nInforme 2022, 2023 ou 2024, conforme "
            "a disponibilidade informada pela API."
        )
        return

    temporada = temporadas[ano]

    try:
        print(f"\nTemporada solicitada: {temporada}")

        jogadores = buscar_jogadores(
            [primeiro, segundo],
            temporada,
        )

        resumos = []

        for nome in [primeiro, segundo]:
            jogador = jogadores[nome]
            temporada_jogador = jogador["_temporada_api"]

            print(
                f"\nBuscando estatísticas de "
                f"{nome_do_jogador(jogador)}..."
            )

            registros = obter_estatisticas(
                jogador.get("id"),
                temporada_jogador,
            )

            resumos.append(
                resumir_jogador(nome, jogador, registros)
            )

        df = pd.DataFrame(resumos)

        caminho_csv = OUTPUT_DIR / "estatisticas_jogadores_nba.csv"
        df.to_csv(
            caminho_csv,
            index=False,
            encoding="utf-8-sig",
        )

        ranking = df.sort_values(
            "media_pontos",
            ascending=False,
        ).reset_index(drop=True)

        ranking.insert(0, "ranking", range(1, len(ranking) + 1))

        caminho_ranking = OUTPUT_DIR / "ranking_jogadores_nba.csv"
        ranking.to_csv(
            caminho_ranking,
            index=False,
            encoding="utf-8-sig",
        )

        print("\n=== Comparação dos jogadores ===")
        print(df.round(2).to_string(index=False))

        print("\n=== Ranking por média de pontos ===")
        print(
            ranking[
                ["ranking", "jogador", "media_pontos"]
            ].round(2).to_string(index=False)
        )

        gerar_grafico(df)

        print("\n=== Arquivos gerados ===")
        print(f"Estatísticas: {caminho_csv}")
        print(f"Ranking:      {caminho_ranking}")

    except (RuntimeError, KeyError, TypeError, ValueError) as erro:
        print(f"\nNão foi possível concluir a consulta: {erro}")


if __name__ == "__main__":
    executar()