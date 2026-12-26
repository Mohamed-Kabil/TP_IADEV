"""Routes du RAG, à inclure dans l'application FastAPI : /v1/rag/stats, /v1/rag/ask, /v1/rag/ingest.

L'application doit créer le pipeline une fois, au démarrage : app.state.rag = RagPipeline().
"""
from threading import Lock

from fastapi import APIRouter, Body, Request
from pydantic import BaseModel

from rag.generate import RagPipeline
from rag.schemas import RagRequest, RagResponse

router = APIRouter(prefix="/v1/rag", tags=["rag"])


verrou_ingestion = Lock()


class IngestRequest(BaseModel):
    vider: bool = False


def _pipeline(request: Request) -> RagPipeline:
    return request.app.state.rag


@router.get("/stats")
def stats(request: Request) -> dict:
    """État de l'index et du modèle vus par l'API."""
    return _pipeline(request).stats()


@router.post("/ask", response_model=RagResponse)
def ask(req: RagRequest, request: Request) -> RagResponse:
    """Question -> réponse citée, ou abstention."""
    return _pipeline(request).ask(req.question, tp=req.tp, k=req.k)


@router.post("/ingest")
def ingest(request: Request, options: IngestRequest = Body(default_factory=IngestRequest)) -> dict:
    """Synchronise la collection ouverte avec le corpus sur disque."""
    from rag.ingest import ingerer

    with verrou_ingestion:
        return {"chunks": ingerer(col=_pipeline(request).retriever.col,
                                  vider=options.vider, verbeux=False)}
