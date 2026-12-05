"""Conformité des fichiers du TP6 (sans Docker).

Écrits d'après la marche à suivre ; ce ne sont pas les tests du kit enseignant.
"""
import os
import subprocess
import sys
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]


def lire(nom: str) -> str:
    return (RACINE / nom).read_text(encoding="utf-8")


def lignes(nom: str) -> list[str]:
    return [ligne.strip() for ligne in lire(nom).splitlines()]


@pytest.mark.parametrize("motif", [".git", ".venv", ".env", "models/", "data/", "tests/"])
def test_dockerignore_exclut(motif):
    assert motif in lignes(".dockerignore")


def test_gitignore_exclut_env():
    assert ".env" in lignes(".gitignore")


def test_chemin_du_modele_configurable(tmp_path):
    cible = tmp_path / "autre.joblib"
    sortie = subprocess.run(
        [sys.executable, "-c", "import predict; print(predict.MODELE)"],
        cwd=RACINE / "src", env={**os.environ, "MODEL_PATH": str(cible)},
        capture_output=True, text=True, check=True,
    )
    assert sortie.stdout.strip() == str(cible)


def test_construction_en_deux_etapes():
    etapes = [ligne for ligne in lignes("Dockerfile") if ligne.startswith("FROM ")]
    assert len(etapes) == 2
    assert "COPY --from=builder /opt/venv /opt/venv" in lignes("Dockerfile")


def test_cache_dependances_avant_code():
    contenu = lire("Dockerfile")
    assert contenu.index("RUN pip install") < contenu.index("COPY api ./api")


@pytest.mark.parametrize("fichier", ["Dockerfile", "ui/Dockerfile"])
def test_pip_sans_cache(fichier):
    assert "PIP_NO_CACHE_DIR=1" in lire(fichier)


@pytest.mark.parametrize("fichier", ["Dockerfile", "ui/Dockerfile"])
def test_utilisateur_non_root(fichier):
    assert "USER appuser" in lignes(fichier)


@pytest.mark.parametrize("fichier", ["Dockerfile", "ui/Dockerfile"])
def test_healthcheck_present(fichier):
    assert any(ligne.startswith("HEALTHCHECK") for ligne in lignes(fichier))


@pytest.mark.parametrize("fichier", ["Dockerfile", "ui/Dockerfile"])
def test_commande_forme_exec(fichier):
    assert any(ligne.startswith('CMD ["') for ligne in lignes(fichier))


def test_compose_ui_attend_api_saine():
    assert "condition: service_healthy" in lire("docker-compose.yml")


def test_compose_ui_joint_api_par_son_nom():
    assert "API_URL: http://api:8000" in lire("docker-compose.yml")


def test_compose_modele_en_lecture_seule():
    assert "./models:/models:ro" in lire("docker-compose.yml")


def test_compose_mlflow_sous_profil():
    assert 'profiles: ["tracking"]' in lire("docker-compose.yml")


def test_aucune_cle_dans_les_fichiers_docker():
    for fichier in ("Dockerfile", "ui/Dockerfile"):
        assert "API_KEY" not in lire(fichier)
