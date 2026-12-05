# TP6 : conteneurisation et déploiement avec Docker Compose

Exécution sous Windows 11, PowerShell 5.1, Docker 29.4.3 (moteur Linux), Compose 5.1.3.

## Adaptations par rapport à la marche à suivre

Le kit `appliquer_tp6.py` n'était pas disponible : le contrôle T1 n'a pas été exécuté tel quel.
`scripts/smoke_test.py` et `tests/test_tp6_conformite.py` ont été réécrits d'après la marche à
suivre ; ce ne sont pas les versions de l'enseignant. Les fichiers Docker ont été adaptés
au dépôt :

| Document | Ce dépôt |
| --- | --- |
| `models/model.joblib` | `models/sentiment.joblib` |
| chemin du modèle dans `api/model.py` | dans `src/predict.py` (variable `MODEL_PATH`) |
| non prévu | variable `METRICS_PATH` pour `/v1/modele` |
| `requirements.txt` dans l'image | `requirements-api.txt` et `ui/requirements.txt` (exécution seule) |
| `ui/Dockerfile` fourni par le kit | écrit pour ce dépôt ; `API_KEY` fournie à l'exécution |
| MLflow sur le port 5000 | port 5001, le 5000 étant occupé |

## Mesures

| Mesure | Valeur |
| --- | --- |
| Contexte sans `.dockerignore` | 1,92 Go |
| Contexte avec `.dockerignore` | 2,54 ko |
| Taille v1 | 777 Mo (couche `pip install` : 420 Mo) |
| v1, reconstruction sans changement | 1,6 s |
| v1, après modification du code | 62,6 s |
| v2, premier build | 59,3 s |
| v2, après modification du code | 3,8 s |
| v2, après modification des dépendances | 59,5 s |
| Taille v2 | 602 Mo |
| Taille v3 | 619 Mo |
| Taille de l'image `ui` | 751 Mo |

Sans `.dockerignore`, l'image contenait `.env` et `.venv`. Cette image a été remplacée et
n'existe plus dans la liste des images.

## Contrôles

| Contrôle | Résultat observé |
| --- | --- |
| T6, `/health` | `{"status":"OK", ...}` |
| T6, `/predict` | `POSITIVE`, score 0,6941 |
| T6, utilisateur et santé | `uid=10001(appuser)`, `healthy` |
| T6, sans volume | `FileNotFoundError`, `Application startup failed` |
| T6, écoute sur 127.0.0.1 | connexion interrompue (`curl: (56)`) |
| T8 et T9 | `api` puis `ui` en état `healthy` ; `ui` joint `/v1/predict` avec la clé |
| T9, modèle absent | `api` redémarre en boucle, `ui` reste `Created` |
| T10, niveau `warning` | les lignes `GET /health` disparaissent des journaux |
| T11, profil `tracking` | MLflow absent sans le profil, code HTTP 200 avec ; volume conservé après `down` |

## Test de réception

`python scripts/smoke_test.py` :

```text
[OK] démarrage (up --wait)
[OK] /health : 200
[OK] modèle chargé
[OK] /predict POSITIVE : 200 POSITIVE
[OK] /predict NEGATIVE : 200 NEGATIVE
[OK] texte vide refusé : 422
[OK] interface Streamlit : 200
[OK] utilisateur non root : 10001, 10001
[OK] aucun .env dans les images
Résultat : 9/9 vérifications réussies
```

Vérifications complémentaires : `/v1/predict` sans clé renvoie 401, `/v1/modele` avec la clé
admin renvoie 200.

## Contrôles de qualité

| Commande | Résultat |
| --- | --- |
| `pytest --cov=api` (dont 23 tests de conformité TP6) | 148 passed, 1 skipped, 1 xfailed ; couverture 100 % |
| `ruff check .` | aucun défaut |
| `mypy api` | aucun défaut |
| `node --test web/client.test.mjs` | 12 réussis |

## Prédiction du T9

Avec un chemin de modèle erroné, l'API échoue au démarrage et redémarre en boucle. Comme `ui`
dépend de `condition: service_healthy`, elle est créée mais jamais démarrée. Avec un simple
`depends_on` sans condition, elle aurait été lancée alors que l'API ne répondait pas.

## Pourquoi la v3 n'est pas plus petite que la v2

La construction en deux étapes sert à laisser les outils de compilation et les fichiers
intermédiaires dans la première étape. Ici, l'image de base `slim` ne reçoit aucun outil de
compilation : il n'y a presque rien à laisser derrière. La v3 copie en plus un environnement
virtuel complet, ce qui explique probablement les 17 Mo supplémentaires.

## Difficultés rencontrées

- Kit enseignant absent et dépôt différent de celui du document (voir les adaptations).
- Sans `.dockerignore`, l'envoi du contexte de 1,92 Go a rendu le premier build très long.
- Le port 5000 était occupé : MLflow a été publié sur le port 5001.
- PSReadLine 2.0.0 a planté dans PowerShell 5.1 pendant la saisie de commandes collées.

## À compléter par l'équipe

- Questions du rapport autres que la comparaison v2/v3 : leur énoncé figure dans le kit.
- Répartition du travail.
