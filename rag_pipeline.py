"""
RAG Pipeline
============
Processes PDF CVs, extracts text, creates embeddings, and performs
semantic search for question answering.

Uses a lightweight numpy-based vector store (no external DB needed).

Supports two LLM providers:
  - Google Gemini (via google-generativeai)
  - OpenRouter (any free model via REST API)

Run: python rag_pipeline.py                  # Index all CVs
     python rag_pipeline.py --query "Who knows Python?"  # Quick test
"""

import os
import sys
import json
import hashlib
import argparse
import pickle
from typing import Optional

import numpy as np
import pymupdf

from config import (
    CV_OUTPUT_DIR, VECTORSTORE_DIR, GOOGLE_API_KEY,
    OPENROUTER_API_KEY, LLM_PROVIDER, GOOGLE_MODEL,
    OPENROUTER_MODEL, EMBEDDING_MODEL,
)

INDEX_FILE = os.path.join(VECTORSTORE_DIR, "cv_index.pkl")


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extract all text from a PDF file using PyMuPDF."""
    doc = pymupdf.open(pdf_path)
    text_parts = []
    for page in doc:
        text_parts.append(page.get_text())
    doc.close()
    return "\n".join(text_parts)


def chunk_text(text: str, chunk_size: int = 800, overlap: int = 150) -> list[str]:
    """Split text into overlapping chunks for better retrieval."""
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk.strip())
        start = end - overlap
    return chunks


class EmbeddingModel:
    """Wrapper for embedding generation. Supports Google API or local model."""

    def __init__(self):
        self._model = None
        self._provider = None

    def _init_model(self):
        if self._model is not None:
            return

        if GOOGLE_API_KEY:
            import google.generativeai as genai
            genai.configure(api_key=GOOGLE_API_KEY)
            self._provider = "google"
            self._model = genai
            print("  Using Google Gemini embeddings")
        else:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer("all-MiniLM-L6-v2")
            self._provider = "local"
            print("  Using local MiniLM embeddings (no API key needed)")

    def embed(self, texts: list[str]) -> np.ndarray:
        """Generate embeddings for a list of texts."""
        self._init_model()

        if self._provider == "google":
            all_embeddings = []
            batch_size = 20
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                response = self._model.embed_content(
                    model=EMBEDDING_MODEL,
                    content=batch,
                    task_type="retrieval_document",
                )
                all_embeddings.extend(response["embedding"])
            return np.array(all_embeddings, dtype=np.float32)
        else:
            return self._model.encode(texts, show_progress_bar=len(texts) > 10).astype(np.float32)

    def embed_query(self, text: str) -> np.ndarray:
        """Generate embedding for a single query."""
        self._init_model()

        if self._provider == "google":
            response = self._model.embed_content(
                model=EMBEDDING_MODEL,
                content=text,
                task_type="retrieval_query",
            )
            return np.array(response["embedding"], dtype=np.float32)
        else:
            return self._model.encode([text], show_progress_bar=False).astype(np.float32)[0]


_embedder = EmbeddingModel()


class VectorIndex:
    """Simple numpy-based vector store with cosine similarity search."""

    def __init__(self):
        self.embeddings: Optional[np.ndarray] = None
        self.documents: list[str] = []
        self.metadatas: list[dict] = []

    def add(self, documents: list[str], metadatas: list[dict], embeddings: np.ndarray):
        if self.embeddings is None:
            self.embeddings = embeddings
        else:
            self.embeddings = np.vstack([self.embeddings, embeddings])
        self.documents.extend(documents)
        self.metadatas.extend(metadatas)

    def search(self, query_embedding: np.ndarray, k: int = 5) -> list[dict]:
        """Cosine similarity search."""
        if self.embeddings is None or len(self.documents) == 0:
            return []

        query_norm = query_embedding / (np.linalg.norm(query_embedding) + 1e-10)
        doc_norms = self.embeddings / (np.linalg.norm(self.embeddings, axis=1, keepdims=True) + 1e-10)
        similarities = doc_norms @ query_norm

        top_k = min(k, len(similarities))
        top_indices = np.argsort(similarities)[::-1][:top_k]

        results = []
        for idx in top_indices:
            results.append({
                "document": self.documents[idx],
                "metadata": self.metadatas[idx],
                "similarity": float(similarities[idx]),
            })
        return results

    def save(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump({
                "embeddings": self.embeddings,
                "documents": self.documents,
                "metadatas": self.metadatas,
            }, f)

    @classmethod
    def load(cls, path: str) -> "VectorIndex":
        idx = cls()
        with open(path, "rb") as f:
            data = pickle.load(f)
        idx.embeddings = data["embeddings"]
        idx.documents = data["documents"]
        idx.metadatas = data["metadatas"]
        return idx

    @property
    def count(self) -> int:
        return len(self.documents)


def index_cvs(force_reindex: bool = False) -> dict:
    """Extract text from all CVs and index them in the vector store."""
    if os.path.exists(INDEX_FILE) and not force_reindex:
        idx = VectorIndex.load(INDEX_FILE)
        print(f"Index already exists with {idx.count} chunks. Use --force to reindex.")
        return {"status": "exists", "chunks": idx.count}

    pdf_files = sorted([
        f for f in os.listdir(CV_OUTPUT_DIR)
        if f.endswith(".pdf") and not f.startswith("_tmp")
    ])

    if not pdf_files:
        print(f"No PDF files found in {CV_OUTPUT_DIR}")
        return {"status": "error", "message": "No PDFs found"}

    print(f"Found {len(pdf_files)} CV PDFs to index.\n")

    all_docs = []
    all_metas = []

    for pdf_file in pdf_files:
        pdf_path = os.path.join(CV_OUTPUT_DIR, pdf_file)
        print(f"  Processing: {pdf_file}")

        full_text = extract_text_from_pdf(pdf_path)
        if not full_text.strip():
            print(f"    WARNING: No text extracted from {pdf_file}")
            continue

        name_line = full_text.strip().split("\n")[0].strip()
        chunks = chunk_text(full_text)

        for i, chunk in enumerate(chunks):
            all_docs.append(chunk)
            all_metas.append({
                "source_file": pdf_file,
                "candidate_name": name_line,
                "chunk_index": i,
                "total_chunks": len(chunks),
            })

    print(f"\n  Generating embeddings for {len(all_docs)} chunks...")
    embeddings = _embedder.embed(all_docs)

    idx = VectorIndex()
    idx.add(all_docs, all_metas, embeddings)
    idx.save(INDEX_FILE)

    print(f"\nIndexing complete! {idx.count} chunks from {len(pdf_files)} CVs.")
    print(f"Index saved to: {INDEX_FILE}")
    return {"status": "ok", "chunks": idx.count, "cvs": len(pdf_files)}


def query_cvs(question: str, n_results: int = 5) -> dict:
    """Query the vector store and return relevant CV chunks with metadata."""
    if not os.path.exists(INDEX_FILE):
        return {"context": "", "sources": [], "num_chunks": 0}

    idx = VectorIndex.load(INDEX_FILE)
    query_emb = _embedder.embed_query(question)
    results = idx.search(query_emb, k=n_results)

    chunks = []
    seen_files = set()
    sources = []

    for r in results:
        chunks.append(r["document"])
        src = r["metadata"]["source_file"]
        if src not in seen_files:
            seen_files.add(src)
            sources.append({
                "file": src,
                "candidate": r["metadata"]["candidate_name"],
                "relevance": round(r["similarity"], 3),
            })

    context = "\n\n---\n\n".join(chunks)
    return {
        "context": context,
        "sources": sources,
        "num_chunks": len(chunks),
    }


def generate_answer(question: str, context: str, sources: list) -> str:
    """Generate an answer using the LLM with the retrieved context."""
    source_list = "\n".join(
        f"  - {s['candidate']} ({s['file']}, relevance: {s['relevance']})"
        for s in sources
    )

    prompt = f"""You are an AI-powered CV screening assistant. Answer the user's question
based ONLY on the CV data provided below. Be specific, mention candidate names,
and cite which CVs support your answer.

If the information is not in the provided CVs, say so clearly.

RETRIEVED CV DATA:
{context}

SOURCE CVs:
{source_list}

USER QUESTION: {question}

Provide a clear, structured answer. Use bullet points for multiple candidates.
Always mention which CV(s) your information comes from."""

    if LLM_PROVIDER == "google" and GOOGLE_API_KEY:
        return _call_google(prompt)
    elif OPENROUTER_API_KEY:
        return _call_openrouter(prompt)
    else:
        return _format_no_llm_response(question, sources, context)


def _format_no_llm_response(question: str, sources: list, context: str) -> str:
    """Format a helpful response when no LLM API key is configured."""
    source_text = "\n".join(f"  - **{s['candidate']}** (relevance: {s['relevance']})" for s in sources)
    return (
        f"**No LLM API key configured** - showing raw retrieval results.\n\n"
        f"To enable AI-generated answers, add `GOOGLE_API_KEY` or "
        f"`OPENROUTER_API_KEY` to your `.env` file.\n\n"
        f"**Most relevant candidates for your query:**\n{source_text}\n\n"
        f"**Retrieved context preview:**\n{context[:500]}..."
    )


def _call_google(prompt: str) -> str:
    import google.generativeai as genai
    genai.configure(api_key=GOOGLE_API_KEY)
    model = genai.GenerativeModel(GOOGLE_MODEL)
    response = model.generate_content(prompt)
    return response.text


def _call_openrouter(prompt: str) -> str:
    import requests
    response = requests.post(
        "https://openrouter.ai/api/v1/chat/completions",
        headers={
            "Authorization": f"Bearer {OPENROUTER_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": OPENROUTER_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": 2048,
        },
        timeout=60,
    )
    response.raise_for_status()
    data = response.json()
    return data["choices"][0]["message"]["content"]


def ask(question: str, n_results: int = 8) -> dict:
    """Full RAG pipeline: retrieve + generate."""
    retrieval = query_cvs(question, n_results=n_results)

    if not retrieval["context"]:
        return {
            "question": question,
            "answer": "No CVs have been indexed yet. Run `python rag_pipeline.py` first.",
            "sources": [],
            "num_chunks_used": 0,
        }

    answer = generate_answer(question, retrieval["context"], retrieval["sources"])
    return {
        "question": question,
        "answer": answer,
        "sources": retrieval["sources"],
        "num_chunks_used": retrieval["num_chunks"],
    }


def main():
    parser = argparse.ArgumentParser(description="CV RAG Pipeline")
    parser.add_argument("--query", "-q", type=str, help="Ask a question about the CVs")
    parser.add_argument("--force", action="store_true", help="Force reindex all CVs")
    parser.add_argument("--index-only", action="store_true", help="Only index, don't query")
    args = parser.parse_args()

    if args.query and not args.index_only:
        result = ask(args.query)
        print(f"\nQuestion: {result['question']}")
        print(f"\nAnswer:\n{result['answer']}")
        print(f"\nSources:")
        for s in result["sources"]:
            print(f"  - {s['candidate']} ({s['file']}) [relevance: {s['relevance']}]")
    else:
        index_cvs(force_reindex=args.force)
        if not args.index_only:
            print("\nReady for queries. Use --query to ask a question.")


if __name__ == "__main__":
    main()
