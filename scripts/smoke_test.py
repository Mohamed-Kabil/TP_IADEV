#!/usr/bin/env python
"""Test de réception du TP6 : démarre la pile Compose, la vérifie, puis l'arrête.

Écrit d'après la marche à suivre (T12) ; ce n'est pas le script du kit enseignant.
Usage : python scripts/smoke_test.py [--keep] [--no-build]
"""
import argparse
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]


def docker(*args: str) -> subprocess.CompletedProcess:
    programme = shutil.which("docker")
    if programme is None:
        defaut = Path(r"C:\Program Files\Docker\Docker\resources\bin")
        os.environ["PATH"] = f"{defaut}{os.pathsep}{os.environ['PATH']}"
        programme = shutil.which("docker") or "docker"
    return subprocess.run(
        [programme, *args], cwd=RACINE, capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )


def port(variable: str, defaut: str) -> str:
    """Valeur d'un port : environnement, puis .env, puis valeur par défaut."""
    if os.environ.get(variable):
        return os.environ[variable]
    fichier = RACINE / ".env"
    if fichier.exists():
        for ligne in fichier.read_text(encoding="utf-8-sig").splitlines():
            nom, _, valeur = ligne.partition("=")
            if nom.strip() == variable and valeur.strip():
                return valeur.strip()
    return defaut


def appel(url: str, corps: dict | None = None) -> tuple[int, str]:
    donnees = None if corps is None else json.dumps(corps).encode("utf-8")
    requete = urllib.request.Request(url, data=donnees, headers={"Content-Type": "application/json"})
    ouvreur = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with ouvreur.open(requete, timeout=10) as reponse:
            return reponse.status, reponse.read().decode("utf-8")
    except urllib.error.HTTPError as erreur:
        return erreur.code, erreur.read().decode("utf-8")
    except OSError as erreur:
        return 0, str(erreur)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true", help="laisser la pile démarrée")
    parser.add_argument("--no-build", action="store_true", help="réutiliser les images")
    options = parser.parse_args()
    api = f"http://127.0.0.1:{port('API_PORT', '8000')}"
    ui = f"http://127.0.0.1:{port('UI_PORT', '8501')}"
    resultats: list[bool] = []

    def verifier(nom: str, reussi: bool, detail: str = "") -> None:
        resultats.append(reussi)
        print(f"[{'OK' if reussi else 'ECHEC'}] {nom}{' : ' + detail if detail else ''}")

    try:
        demarrage = docker("compose", "up", "-d", "--wait", *([] if options.no_build else ["--build"]))
        verifier("démarrage (up --wait)", demarrage.returncode == 0,
                 "" if demarrage.returncode == 0 else demarrage.stderr[-500:])

        code, texte = appel(f"{api}/health")
        verifier("/health", code == 200, str(code))
        verifier("modèle chargé", code == 200 and json.loads(texte).get("status") == "OK")

        for avis, attendu in (
            ("Excellent produit je recommande vivement", "POSITIVE"),
            ("Produit cassé à l'arrivée, très déçu", "NEGATIVE"),
        ):
            code, texte = appel(f"{api}/predict", {"text": avis})
            label = json.loads(texte).get("label") if code == 200 else None
            verifier(f"/predict {attendu}", label == attendu, f"{code} {label}")

        code, _ = appel(f"{api}/predict", {"text": ""})
        verifier("texte vide refusé", code == 422, str(code))

        code, _ = appel(f"{ui}/")
        verifier("interface Streamlit", code == 200, str(code))

        identites = [docker("compose", "exec", "-T", s, "id", "-u").stdout.strip() for s in ("api", "ui")]
        verifier("utilisateur non root", identites == ["10001", "10001"], ", ".join(identites))

        fuites = [
            docker("run", "--rm", "--entrypoint", "find", image, "/app", "-name", ".env")
            for image in ("sentiment-api:tp6", "sentiment-ui:tp6")
        ]
        verifier("aucun .env dans les images",
                 all(f.returncode == 0 and not f.stdout.strip() for f in fuites))
    finally:
        if not options.keep:
            docker("compose", "down")

    print(f"Résultat : {sum(resultats)}/{len(resultats)} vérifications réussies")
    return 0 if resultats and all(resultats) else 1


if __name__ == "__main__":
    raise SystemExit(main())
