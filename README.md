# 🤖 Agentic RAG Pipeline — Kubernetes-Native AI

[![Kubernetes](https://img.shields.io/badge/Kubernetes-326CE5?style=flat&logo=kubernetes&logoColor=white)](https://kubernetes.io)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![ChromaDB](https://img.shields.io/badge/ChromaDB-1.0-orange?style=flat)](https://trychroma.com)
[![Groq](https://img.shields.io/badge/Groq-Llama_3.1-green?style=flat)](https://groq.com)

Pipeline completo de **Retrieval Augmented Generation (RAG)** rodando em Kubernetes local, com vector search real e inferência LLM de baixa latência.

## 🏗️ Arquitetura

```
HTTP Request
    │
    ▼
┌─────────────────────────────────────────┐
│           Kubernetes Cluster            │
│                                         │
│  ┌──────────────┐    ┌───────────────┐  │
│  │   FastAPI    │───▶│   ChromaDB    │  │
│  │  (rag-api)   │    │  (vector DB)  │  │
│  └──────┬───────┘    └───────────────┘  │
│         │                               │
│         ▼                               │
│  ┌──────────────┐                       │
│  │  Groq API    │ ← Llama 3.1-8b        │
│  │  (external)  │                       │
│  └──────────────┘                       │
└─────────────────────────────────────────┘
```

## ✨ Features

- **Vector search real** — ChromaDB com índice HNSW e modelo `all-MiniLM-L6-v2`
- **LLM de baixa latência** — Groq API com Llama 3.1-8b-instant (~700ms)
- **Kubernetes-native** — Health probes, resource limits, ConfigMaps e Secrets
- **RAG pipeline** — Retrieval semântico + geração com contexto ancorado
- **Pipeline trace** — Rastreamento completo de cada etapa da request
- **Web UI** — Interface terminal-style integrada à API
- **Cloudflare Tunnel** — Exposição pública com HTTPS sem configuração de DNS

## 🚀 Como rodar

### Pré-requisitos

- [Minikube](https://minikube.sigs.k8s.io/)
- [kubectl](https://kubernetes.io/docs/tasks/tools/)
- [Groq API Key](https://console.groq.com/) (gratuita)

### 1. Clonar e configurar

```bash
git clone https://github.com/SEU_USUARIO/rag-k8s.git
cd rag-k8s
```

Edite `k8s/secret.yaml` e adicione sua Groq API key:
```yaml
stringData:
  GROQ_API_KEY: "gsk_sua_chave_aqui"
```

### 2. Subir o cluster

```bash
minikube start --memory=4096 --cpus=2
```

### 3. Deploy

```bash
# Secrets e ConfigMaps
kubectl apply -f k8s/secret.yaml
kubectl apply -f k8s/configmap.yaml

# ChromaDB
kubectl apply -f k8s/chromadb.yaml

# Aguardar ChromaDB
kubectl wait --for=condition=ready pod -l app=chromadb --timeout=120s

# Agentic RAG API
kubectl apply -f k8s/deployment.yaml

# Verificar pods
kubectl get pods
```

### 4. Ingestar documentos

```bash
# Expor ChromaDB localmente
kubectl port-forward service/chromadb-service 8000:8000 &

# Instalar dependências
pip install chromadb pypdf

# Colocar PDFs/TXTs na pasta docs/
mkdir docs
# cp seus_documentos.pdf docs/

# Rodar ingest
python app/ingest.py ./docs
```

### 5. Acessar a API

```bash
kubectl port-forward service/agentic-rag-service 8080:80
```

- **Swagger UI**: http://localhost:8080/docs
- **Health check**: http://localhost:8080/health
- **Web UI**: http://localhost:8080/

### 6. Expor publicamente (opcional)

```bash
# Baixar cloudflared (Windows 32-bit)
Invoke-WebRequest -Uri "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-386.exe" -OutFile "cloudflared.exe"

# Criar tunnel
.\cloudflared.exe tunnel --url http://localhost:8080
```

## 📡 API

### POST /api/query

```bash
curl -X POST http://localhost:8080/api/query \
  -H "Content-Type: application/json" \
  -d '{"query": "O que é RAG e como funciona?", "top_k": 3}'
```

**Response:**
```json
{
  "answer": "RAG (Retrieval Augmented Generation) é uma arquitetura...",
  "sources": ["documento.txt", "documento.txt", "documento.txt"],
  "pipeline_trace": {
    "steps": [
      {"step": "retrieval", "chunks_found": 3, "source": "chromadb"},
      {"step": "generation", "model": "llama-3.1-8b-instant"}
    ],
    "total_time_ms": 704
  },
  "confidence": 0.92,
  "model": "llama-3.1-8b-instant"
}
```

### GET /health

```json
{
  "status": "healthy",
  "kubernetes": true,
  "groq_connected": true,
  "chromadb_connected": true,
  "documents_indexed": 10,
  "model": "llama-3.1-8b-instant",
  "version": "3.0.0"
}
```

## 🛠️ Stack

| Camada | Tecnologia |
|--------|------------|
| Orquestração | Kubernetes + Minikube |
| API | FastAPI + Python 3.11 |
| Vector Store | ChromaDB >= 1.0.0 |
| Embeddings | all-MiniLM-L6-v2 (via ChromaDB) |
| LLM | Groq API + Llama 3.1-8b-instant |
| Exposição | Cloudflare Tunnel |
| Segurança | K8s Secrets + ConfigMaps |

## 🔧 Troubleshooting

| Problema | Causa | Solução |
|----------|-------|---------|
| `OOMKilled` | Memory limit baixo | Aumentar para `1Gi` em `deployment.yaml` |
| `CrashLoopBackOff` | Probe muito rápida | `initialDelaySeconds: 150` |
| `chromadb_connected: false` | Versão incompatível | Usar `chromadb>=1.0.0` |
| `Model not found` | Modelo descontinuado | Atualizar para `llama-3.1-8b-instant` |

## 📄 Licença

MIT License — veja [LICENSE](LICENSE)
