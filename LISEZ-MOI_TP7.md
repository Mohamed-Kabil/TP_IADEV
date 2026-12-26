# TP 7 : kit étudiant

À copier dans votre dépôt `sentiment-app`, en l'état de fin de TP 6. Avant : Ollama installé et `ollama pull qwen2.5:3b` exécuté.

## Installation (PowerShell)

Adaptez le chemin du dépôt. Ne lancez ce bloc qu'une fois : `Add-Content` ajoute des lignes à chaque passage. Si un ancien dossier `C:\IA-DEV\tp7-kit` existe, renommez-le ou supprimez-le d'abord.

```powershell
Expand-Archive "$HOME\Downloads\TP7_kit_etudiant.zip" -DestinationPath C:\IA-DEV -Force
cd C:\IA-DEV\sentiment-app
.venv\Scripts\Activate.ps1
Copy-Item -Path C:\IA-DEV\tp7-kit\* -Destination . -Recurse -Force
Get-Content .env.rag.example | Add-Content .env
Add-Content .gitignore "data/chroma/"
python -m pip install torch --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements-rag.txt "streamlit>=1.40"
python -c "from sentence_transformers import SentenceTransformer as S; S('ibm-granite/granite-embedding-107m-multilingual')"
Add-Content .env "HF_HUB_OFFLINE=1"
python verif_tp7.py
```

Attendu : `7/7 vérifications réussies`.

## Valeurs de référence de ce kit

Le corpus contient quatre documents. Si la marche à suivre annonce 139 chunks, elle décrit un ancien corpus : utilisez ces valeurs.

```
total dans l'index : 59   (21 + 12 + 11 + 15, dont 1 tronqué)
rappel@k                   0.9
score_top_min_in           0.67
score_top_max_out          0.69
pytest tests\test_rag.py : 15 passed
```

## À créer pendant le TP

- `scripts\t5_recherche.py` (T5) ;
- le branchement du RAG dans `api\main.py` (T6) ;
- deux questions de plus dans `data\eval\questions.jsonl` (T7) ;
- le rapport `docs\RAPPORT_TP7.md`, à compléter.

## Démarrer les interfaces du TP7

Depuis la racine du dépôt, après avoir indexé le corpus avec `python -m rag.ingest` :

```powershell
docker compose --profile tracking up -d mlflow
.\lancer_tableau.ps1
.\.venv\Scripts\python.exe -m streamlit run ui\rag_app.py --server.address 127.0.0.1 --server.port 8502
```

Assistant et gestion du corpus sur http://127.0.0.1:8502, tableau de bord sur
http://127.0.0.1:8503, MLflow sur http://127.0.0.1:5000. Pour suivre le journal de
l’API, lancez-la directement dans un terminal avec `python -m uvicorn api.main:app --port 8000`.
