"""
Ingest script — indexes documents into ChromaDB
Supports .txt and .pdf files

Usage:
    python ingest.py ./docs
    python ingest.py ./docs --host localhost --port 8000
"""

import os
import sys
import argparse
import chromadb


def extract_text_from_txt(path: str) -> list:
    chunks = []
    with open(path, encoding="utf-8", errors="ignore") as f:
        lines = [l.strip() for l in f.readlines() if len(l.strip()) > 20]
    for i, line in enumerate(lines):
        chunks.append({
            "text": line,
            "metadata": {"source": os.path.basename(path), "chunk": i},
        })
    return chunks


def extract_text_from_pdf(path: str) -> list:
    try:
        import pypdf
    except ImportError:
        print("pypdf not installed. Run: pip install pypdf")
        return []

    chunks = []
    reader = pypdf.PdfReader(path)
    for i, page in enumerate(reader.pages):
        text = page.extract_text()
        if not text:
            continue
        for j in range(0, len(text), 500):
            chunk = text[j : j + 500].strip()
            if len(chunk) > 30:
                chunks.append({
                    "text": chunk,
                    "metadata": {
                        "source": os.path.basename(path),
                        "page": i + 1,
                        "chunk": j // 500,
                    },
                })
    return chunks


def ingest(folder: str, host: str = "localhost", port: int = 8000):
    print(f"Connecting to ChromaDB at {host}:{port}...")
    client = chromadb.HttpClient(host=host, port=port)
    collection = client.get_or_create_collection(
        name="documents",
        metadata={"hnsw:space": "cosine"},
    )

    files = [
        f for f in os.listdir(folder)
        if f.endswith(".txt") or f.endswith(".pdf")
    ]

    if not files:
        print(f"No .txt or .pdf files found in {folder}")
        return

    print(f"Found {len(files)} file(s) in {folder}")
    total_chunks = 0

    for fname in files:
        path = os.path.join(folder, fname)
        if fname.endswith(".pdf"):
            chunks = extract_text_from_pdf(path)
        else:
            chunks = extract_text_from_txt(path)

        if not chunks:
            print(f"  Skipped (empty): {fname}")
            continue

        ids = [f"{fname}-c{c['metadata']['chunk']}" for c in chunks]
        texts = [c["text"] for c in chunks]
        metadatas = [c["metadata"] for c in chunks]

        collection.upsert(documents=texts, ids=ids, metadatas=metadatas)
        print(f"  Indexed: {fname} ({len(chunks)} chunks)")
        total_chunks += len(chunks)

    print(f"\nTotal in collection: {collection.count()} chunks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ingest documents into ChromaDB")
    parser.add_argument("folder", nargs="?", default="./docs", help="Folder with documents")
    parser.add_argument("--host", default="localhost", help="ChromaDB host")
    parser.add_argument("--port", type=int, default=8000, help="ChromaDB port")
    args = parser.parse_args()
    ingest(args.folder, args.host, args.port)
