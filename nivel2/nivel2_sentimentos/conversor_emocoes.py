"""Conversor de texto em voz com análise de sentimentos.

Hugging Face é usado quando HF_TOKEN está configurado. Sem token, o programa
usa TextBlob como alternativa local (mais adequada a textos em inglês).
Os áudios são salvos em WAV na pasta nivel2/saidas/audios/.
"""
from pathlib import Path
import os
import requests
import pandas as pd
import matplotlib.pyplot as plt
from textblob import TextBlob
from dotenv import load_dotenv
import pyttsx3

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_DIR = ROOT / "nivel2" / "saidas"
AUDIO_DIR = OUTPUT_DIR / "audios"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

load_dotenv(ROOT / ".env")
HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
HF_MODEL = os.getenv(
    "HF_SENTIMENT_MODEL",
    "cardiffnlp/twitter-xlm-roberta-base-sentiment"
)
HF_API_URL = f"https://router.huggingface.co/hf-inference/models/{HF_MODEL}"

def classificar_texto(texto: str) -> dict:
    """Retorna sentimento e pontuação. Usa HF se houver token; TextBlob como fallback."""
    if not texto.strip():
        raise ValueError("O texto não pode estar vazio.")

    if HF_TOKEN:
        try:
            resposta = requests.post(
                HF_API_URL,
                headers={"Authorization": f"Bearer {HF_TOKEN}"},
                json={"inputs": texto},
                timeout=45,
            )
            resposta.raise_for_status()
            dados = resposta.json()
            # A API costuma retornar [[{label, score}, ...]].
            if isinstance(dados, list) and dados and isinstance(dados[0], list):
                resultados = dados[0]
            elif isinstance(dados, list):
                resultados = dados
            else:
                resultados = []
            if resultados and isinstance(resultados[0], dict) and "label" in resultados[0]:
                melhor = max(resultados, key=lambda item: float(item.get("score", 0)))
                label_original = str(melhor["label"]).lower()
                if "neg" in label_original:
                    sentimento = "negativo"
                elif "pos" in label_original:
                    sentimento = "positivo"
                else:
                    sentimento = "neutro"
                return {
                    "sentimento": sentimento,
                    "pontuacao": round(float(melhor.get("score", 0)), 4),
                    "metodo": "Hugging Face",
                }
        except (requests.RequestException, ValueError, KeyError, TypeError) as erro:
            print(f"Aviso: não foi possível usar Hugging Face ({erro}). Usando TextBlob.")

    # TextBlob é um fallback simples, principalmente útil para textos em inglês.
    polaridade = float(TextBlob(texto).sentiment.polarity)
    if polaridade > 0.1:
        sentimento = "positivo"
    elif polaridade < -0.1:
        sentimento = "negativo"
    else:
        sentimento = "neutro"
    return {
        "sentimento": sentimento,
        "pontuacao": round(polaridade, 4),
        "metodo": "TextBlob",
    }

def salvar_audio(texto: str, sentimento: str, indice: int) -> Path:
    """Gera um WAV com o texto e o sentimento no nome do arquivo."""
    nome = f"texto_{indice:02d}_{sentimento}.wav"
    destino = AUDIO_DIR / nome
    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    engine.save_to_file(texto, str(destino))
    engine.runAndWait()
    engine.stop()
    return destino

def gerar_grafico(resultados: list[dict]) -> Path:
    """Salva gráfico de contagem de textos por polaridade."""
    df = pd.DataFrame(resultados)
    contagem = (
        df["sentimento"].value_counts()
        .reindex(["positivo", "neutro", "negativo"], fill_value=0)
    )
    fig, ax = plt.subplots(figsize=(8, 5))
    contagem.plot(kind="bar", ax=ax)
    ax.set_title("Quantidade de textos por sentimento")
    ax.set_xlabel("Sentimento")
    ax.set_ylabel("Quantidade de textos")
    ax.tick_params(axis="x", rotation=0)
    fig.tight_layout()
    destino = OUTPUT_DIR / "grafico_sentimentos.png"
    fig.savefig(destino, dpi=150)
    plt.close(fig)
    return destino

def executar():
    print("\n=== Conversor de texto em voz com emoções ===")
    print("Digite textos um por vez. Envie uma linha vazia para terminar.")
    print("Dica: sem HF_TOKEN, TextBlob funciona como fallback, mas é mais adequado ao inglês.\n")
    textos = []
    while True:
        texto = input("Texto: ").strip()
        if not texto:
            break
        textos.append(texto)

    if not textos:
        print("Nenhum texto informado.")
        return

    resultados = []
    for indice, texto in enumerate(textos, start=1):
        analise = classificar_texto(texto)
        registro = {
            "texto": texto,
            "sentimento": analise["sentimento"],
            "pontuacao": analise["pontuacao"],
            "metodo": analise["metodo"],
        }
        try:
            audio = salvar_audio(texto, analise["sentimento"], indice)
            registro["audio"] = str(audio.relative_to(ROOT))
            print(f"[{analise['sentimento'].upper()}] Áudio salvo: {audio}")
        except Exception as erro:
            registro["audio"] = ""
            print(f"Não foi possível gerar áudio. Verifique a instalação de voz do sistema: {erro}")
        resultados.append(registro)

    df = pd.DataFrame(resultados)
    csv_path = OUTPUT_DIR / "analise_sentimentos.csv"
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    grafico = gerar_grafico(resultados)
    print("\nResumo:")
    print(df[["sentimento", "pontuacao", "metodo"]].to_string(index=False))
    print(f"\nCSV salvo em: {csv_path}")
    print(f"Gráfico salvo em: {grafico}")
    print(f"Áudios salvos em: {AUDIO_DIR}")

if __name__ == "__main__":
    executar()