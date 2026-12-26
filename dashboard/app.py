"""Tableau de bord des services Sentiment et RAG du TP7."""

import os
import sys
from pathlib import Path
from time import perf_counter

import httpx
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui import client  # noqa: E402
from ui.donnees import charger_csv, exporter_csv  # noqa: E402


def adresse(nom: str, cle: str, defaut: str) -> str:
    return st.text_input(nom, os.getenv(cle, defaut)).rstrip("/")


def etat(url: str, chemin: str, json: bool = True) -> dict | None:
    try:
        reponse = httpx.get(f"{url}{chemin}", timeout=5, trust_env=False)
        reponse.raise_for_status()
        return reponse.json() if json else {}
    except (httpx.HTTPError, httpx.InvalidURL, ValueError):
        return None


def carte(nom: str, message: str | None, commande: str) -> None:
    st.subheader(nom)
    if message is None:
        st.error("Service injoignable")
        st.code(commande, language="powershell")
    else:
        st.success(message)


def sentiment(api: str) -> None:
    onglet_avis, onglet_lot = st.tabs(["Un avis", "Lot CSV"])
    cle = os.getenv("API_KEY", "").strip()
    with httpx.Client(base_url=api, headers={"X-API-Key": cle} if cle else {},
                      timeout=10, trust_env=False) as session:
        with onglet_avis:
            texte = st.text_area("Avis client", max_chars=2000)
            if st.button("Analyser"):
                debut = perf_counter()
                reponse = client.predire(session, texte)
                if reponse.ok and reponse.label:
                    st.metric(client.VERDICTS[reponse.label], f"{reponse.score:.0%}")
                    st.caption(f"Latence {perf_counter() - debut:.3f} s")
                else:
                    st.warning(reponse.message)
        with onglet_lot:
            fichier = st.file_uploader("CSV avec une colonne text", type=["csv"])
            if fichier and st.button("Analyser le lot"):
                try:
                    avis = charger_csv(fichier.getvalue())
                except ValueError as exc:
                    st.error(str(exc))
                    return
                verdicts, scores, durees = [], [], []
                with st.spinner("Analyse des avis…"):
                    for texte in avis["text"]:
                        debut = perf_counter()
                        resultat = client.predire(session, texte)
                        verdicts.append(client.VERDICTS.get(resultat.label, resultat.message))
                        scores.append(resultat.score)
                        durees.append(round(perf_counter() - debut, 3))
                avis = avis.assign(verdict=verdicts, confiance=scores, latence_s=durees)
                st.dataframe(avis, hide_index=True)
                st.download_button("Télécharger les résultats", exporter_csv(avis),
                                   file_name="resultats.csv", mime="text/csv")


def assistant(api: str) -> None:
    question = st.text_area("Question sur le cours", max_chars=1000)
    if not st.button("Interroger"):
        return
    if len(question.strip()) < 3:
        st.error("Saisissez au moins 3 caractères.")
        return
    try:
        with st.spinner("Recherche et génération…"):
            reponse = httpx.post(f"{api}/v1/rag/ask", json={"question": question.strip()},
                                 timeout=300, trust_env=False)
            reponse.raise_for_status()
            resultat = reponse.json()
    except (httpx.HTTPError, httpx.InvalidURL, ValueError):
        st.error("API RAG injoignable. Lancez .\u005clancer_tableau.ps1 depuis le dépôt.")
        return
    reponse = resultat["answer"]
    (st.warning if reponse["hors_corpus"] else st.success)(reponse["reponse"])
    st.caption(f"Latence {resultat['latence_s']} s")
    for citation in reponse["citations"]:
        st.markdown(f"**{citation['source']} · {citation['section']}**")
        st.write(citation["extrait"])
    if resultat["sources"]:
        st.subheader("Passages retrouvés")
        st.dataframe(resultat["sources"], hide_index=True)


st.set_page_config(page_title="Sentiment App · Tableau de bord", layout="wide")
page = st.sidebar.radio("Navigation", ["Accueil", "Sentiment", "Assistant RAG"])
with st.sidebar.expander("Adresses des services"):
    api_sentiment = adresse("API Sentiment", "SENTIMENT_API_URL", "http://127.0.0.1:8000")
    api_rag = adresse("API RAG", "RAG_API_URL", "http://127.0.0.1:8000")
    ollama_url = adresse("Ollama", "OLLAMA_URL", "http://127.0.0.1:11434")
    mlflow_url = adresse("MLflow", "MLFLOW_URL", "http://127.0.0.1:5000")

if page == "Accueil":
    st.title("Tableau de bord")
    api = etat(api_sentiment, "/health")
    rag = etat(api_rag, "/v1/rag/stats")
    ollama = etat(ollama_url, "/api/tags")
    mlflow = etat(mlflow_url, "/health", json=False)
    colonnes = st.columns(4)
    with colonnes[0]:
        carte("API Sentiment", api["model"] if api else None, ".\\lancer_tableau.ps1")
    with colonnes[1]:
        carte("API RAG", f"{rag['chunks']} passages · {rag['modele_llm']}" if rag else None,
              ".\\lancer_tableau.ps1")
    with colonnes[2]:
        modeles = ", ".join(m["name"] for m in ollama["models"]) if ollama else None
        carte("Ollama", modeles or ("Aucun modèle installé" if ollama else None), "ollama serve")
    with colonnes[3]:
        carte("MLflow", "Prêt" if mlflow is not None else None,
              "docker compose --profile tracking up -d mlflow")
elif page == "Sentiment":
    st.title("Analyse de sentiment")
    try:
        sentiment(api_sentiment)
    except (httpx.InvalidURL, ValueError):
        st.error("Adresse de l’API Sentiment invalide.")
else:
    st.title("Assistant RAG")
    assistant(api_rag)
