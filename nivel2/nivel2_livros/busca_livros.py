
"""Sistema de busca e análise de livros com a API Google Books."""

import os
from pathlib import Path

import requests
import pandas as pd
import matplotlib.pyplot as plt
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env na raiz do repositório.
ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")

OUTPUT_DIR = ROOT / "nivel2" / "saidas"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

API_URL = "https://www.googleapis.com/books/v1/volumes"
API_KEY = os.getenv("GOOGLE_BOOKS_API_KEY", "").strip()


def extrair_ano(data: str):
    """Extrai o ano de uma data como 1998, 1998-05 ou 1998-05-20."""
    if isinstance(data, str) and len(data) >= 4 and data[:4].isdigit():
        return int(data[:4])
    return None


def buscar_livros(termo: str, max_results: int = 40) -> list[dict]:
    """Busca livros e transforma a resposta JSON em registros organizados."""

    params = {
        "q": termo,
        "maxResults": min(max(max_results, 1), 40),
        "printType": "books",
    }

    # Envia a chave somente se ela estiver configurada.
    if API_KEY:
        params["key"] = API_KEY

    resposta = requests.get(API_URL, params=params, timeout=25)

    if resposta.status_code == 429:
        raise RuntimeError(
            "A API retornou HTTP 429: cota de requisições excedida. "
            "Confira as cotas da Books API no Google Cloud Console."
        )

    if resposta.status_code == 403:
        raise RuntimeError(
            "A API retornou HTTP 403: acesso negado. "
            "Confira se a Books API está ativada e se a chave é válida."
        )

    resposta.raise_for_status()
    payload = resposta.json()

    livros = []

    for item in payload.get("items", []):
        info = item.get("volumeInfo", {})
        autores = info.get("authors", [])
        categorias = info.get("categories", [])
        data_publicacao = info.get("publishedDate", "")

        livros.append({
            "titulo": info.get("title", "Título não informado"),
            "autores": ", ".join(autores) if autores else "Autor não informado",
            "ano_publicacao": extrair_ano(data_publicacao),
            "data_publicacao": data_publicacao or "Não informada",
            "generos": ", ".join(categorias) if categorias else "Não informado",
            "editora": info.get("publisher", "Não informada"),
            "paginas": info.get("pageCount"),
            "link": info.get("infoLink", ""),
        })

    return livros


def gerar_graficos(df: pd.DataFrame):
    """Gera gráficos de publicação e categorias dos livros encontrados."""

    df_anos = df.dropna(subset=["ano_publicacao"]).copy()

    if not df_anos.empty:
        contagem_anos = (
            df_anos["ano_publicacao"]
            .value_counts()
            .sort_index()
        )

        fig, ax = plt.subplots(figsize=(10, 5))
        contagem_anos.plot(kind="bar", ax=ax)
        ax.set_title("Livros encontrados por ano de publicação")
        ax.set_xlabel("Ano")
        ax.set_ylabel("Quantidade")
        ax.tick_params(axis="x", rotation=60)
        fig.tight_layout()
        fig.savefig(OUTPUT_DIR / "livros_por_ano.png", dpi=150)
        plt.close(fig)

    categorias = []

    for item in df["generos"].fillna("Não informado"):
        categorias.extend(
            categoria.strip()
            for categoria in str(item).split(",")
            if categoria.strip()
            and categoria.strip() != "Não informado"
        )

    if categorias:
        contagem = (
            pd.Series(categorias)
            .value_counts()
            .head(10)
            .sort_values()
        )

        fig, ax = plt.subplots(figsize=(10, 6))
        contagem.plot(kind="barh", ax=ax)
        ax.set_title("10 categorias mais frequentes")
        ax.set_xlabel("Quantidade de ocorrências")
        fig.tight_layout()
        fig.savefig(OUTPUT_DIR / "livros_por_genero.png", dpi=150)
        plt.close(fig)


def executar():
    """Executa a busca e salva os resultados."""

    print("\n=== Sistema de busca de livros — Google Books ===")

    if API_KEY:
        print("Chave da API encontrada no ambiente.")
    else:
        print(
            "Aviso: GOOGLE_BOOKS_API_KEY não configurada. "
            "A consulta será tentada sem chave."
        )

    termo = input("Digite título ou autor para buscar: ").strip()

    if not termo:
        print("Informe um título ou autor.")
        return

    try:
        livros = buscar_livros(termo)

    except RuntimeError as erro:
        print(f"\nNão foi possível concluir a consulta: {erro}")
        return

    except requests.RequestException as erro:
        print(f"\nErro de conexão ao consultar Google Books: {erro}")
        return

    except ValueError:
        print("\nA API retornou uma resposta que não pôde ser interpretada.")
        return

    if not livros:
        print("Nenhum livro encontrado para essa busca.")
        return

    df = pd.DataFrame(livros)

    csv_path = OUTPUT_DIR / "livros_busca.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    print(f"\nTotal de livros retornados pela API: {len(df)}")
    print("\nResultados:")

    print(
        df[
            ["titulo", "autores", "ano_publicacao", "generos"]
        ].head(20).to_string(index=False)
    )

    # Os anos ausentes são excluídos da classificação dos mais antigos.
    antigos = (
        df.dropna(subset=["ano_publicacao"])
        .sort_values(
            ["ano_publicacao", "titulo"],
            ascending=[True, True],
        )
        .head(10)
    )

    print("\n=== 10 livros mais antigos encontrados ===")

    antigos_path = OUTPUT_DIR / "10_livros_mais_antigos.csv"

    if antigos.empty:
        print("Não há anos de publicação utilizáveis nos resultados.")
    else:
        print(
            antigos[
                ["titulo", "autores", "ano_publicacao"]
            ].to_string(index=False)
        )

        antigos.to_csv(
            antigos_path,
            index=False,
            encoding="utf-8-sig",
        )

    gerar_graficos(df)

    print(f"\nTabela completa salva em: {csv_path}")

    if not antigos.empty:
        print(f"Lista dos mais antigos salva em: {antigos_path}")

    print(f"Resultados e gráficos salvos em: {OUTPUT_DIR}")


if __name__ == "__main__":
    executar()