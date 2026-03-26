"""
Agentic RAG Pipeline — FastAPI Application
Kubernetes-Native AI with ChromaDB + Groq + Llama 3.1
"""

import os
import time
from typing import List, Dict
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from groq import Groq
import chromadb

app = FastAPI(
    title="Agentic RAG Pipeline",
    description="Kubernetes-native AI pipeline with vector search and LLM generation",
    version="3.0.0",
)

# ── config ────────────────────────────────────────────────────────────────────
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
CHROMA_HOST = os.getenv("CHROMA_HOST", "chromadb-service")
CHROMA_PORT = int(os.getenv("CHROMA_PORT", "8000"))
MODEL = os.getenv("LLM_MODEL", "llama-3.1-8b-instant")

groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

# ── schemas ───────────────────────────────────────────────────────────────────
class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000, description="Question to answer")
    top_k: int = Field(default=3, ge=1, le=10, description="Number of documents to retrieve")

class AgenticResponse(BaseModel):
    answer: str
    sources: List[str]
    pipeline_trace: Dict
    confidence: float
    model: str

# ── chromadb ──────────────────────────────────────────────────────────────────
def get_collection():
    client = chromadb.HttpClient(host=CHROMA_HOST, port=CHROMA_PORT)
    return client.get_or_create_collection(
        name="documents",
        metadata={"hnsw:space": "cosine"},
    )

def retrieve_chunks(query: str, top_k: int = 3) -> List[Dict]:
    try:
        collection = get_collection()
        results = collection.query(query_texts=[query], n_results=top_k)
        docs = results["documents"][0] if results["documents"] else []
        metas = results["metadatas"][0] if results["metadatas"] else []
        return [{"id": m.get("source", "doc"), "content": d} for d, m in zip(docs, metas)]
    except Exception as e:
        print(f"ChromaDB retrieval error: {e}")
        return [{"id": "fallback", "content": "Context unavailable — ChromaDB unreachable."}]

# ── generation ────────────────────────────────────────────────────────────────
def generate_answer(query: str, chunks: List[Dict]) -> str:
    if not groq_client:
        return "Demo mode: Agentic RAG running on Kubernetes! (Groq API key not set)"

    context = "\n\n".join(
        [f"[{c['id']}] {c['content']}" for c in chunks]
    )
    prompt = (
        f"Pergunta: {query}\n\n"
        f"Documentos relevantes:\n{context}\n\n"
        f"Responda em português de forma clara e direta, baseando-se nos documentos:"
    )

    try:
        response = groq_client.chat.completions.create(
            model=MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=500,
            temperature=0.3,
        )
        return response.choices[0].message.content.strip()
    except Exception as e:
        return f"Generation error: {str(e)}"

# ── routes ────────────────────────────────────────────────────────────────────
@app.get("/", response_class=HTMLResponse)
async def ui():
    html_path = "/ui/index.html"
    if os.path.exists(html_path):
        return HTMLResponse(content=open(html_path).read())
    return HTMLResponse(content="<h2>Agentic RAG API — <a href='/docs'>Swagger UI</a></h2>")

@app.post("/api/query", response_model=AgenticResponse)
async def agentic_query(request: QueryRequest):
    start = time.time()

    # step 1: retrieval
    chunks = retrieve_chunks(request.query, top_k=request.top_k)

    # step 2: generation
    answer = generate_answer(request.query, chunks)

    elapsed_ms = round((time.time() - start) * 1000)

    return AgenticResponse(
        answer=answer,
        sources=[c["id"] for c in chunks],
        pipeline_trace={
            "steps": [
                {
                    "step": "retrieval",
                    "chunks_found": len(chunks),
                    "source": "chromadb",
                },
                {
                    "step": "generation",
                    "model": MODEL,
                },
            ],
            "total_time_ms": elapsed_ms,
        },
        confidence=0.92 if chunks and chunks[0]["id"] != "fallback" else 0.3,
        model=MODEL,
    )

@app.get("/health")
async def health():
    chroma_ok = False
    doc_count = 0
    try:
        col = get_collection()
        doc_count = col.count()
        chroma_ok = True
    except Exception:
        pass

    return {
        "status": "healthy",
        "kubernetes": True,
        "groq_connected": bool(groq_client),
        "chromadb_connected": chroma_ok,
        "documents_indexed": doc_count,
        "model": MODEL,
        "version": "3.0.0",
    }

@app.get("/docs-info")
async def docs_info():
    return {
        "endpoints": {
            "POST /api/query": "Query the RAG pipeline",
            "GET /health": "Health check",
            "GET /docs": "Swagger UI",
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
