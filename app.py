"""
Flask Chat Application
======================
Beautiful web-based chat interface for the AI CV Screener.
Connects to the RAG pipeline for question answering.

Run: python app.py
Then open: http://localhost:5000
"""

import os
import json
from flask import Flask, render_template, request, jsonify

from rag_pipeline import ask, index_cvs, VectorIndex, INDEX_FILE
from config import CV_OUTPUT_DIR, LLM_PROVIDER

app = Flask(__name__)


@app.route("/")
def index():
    """Serve the main chat page."""
    pdf_count = len([
        f for f in os.listdir(CV_OUTPUT_DIR)
        if f.endswith(".pdf") and not f.startswith("_tmp")
    ]) if os.path.exists(CV_OUTPUT_DIR) else 0

    try:
        idx = VectorIndex.load(INDEX_FILE)
        chunk_count = idx.count
    except Exception:
        chunk_count = 0

    return render_template(
        "chat.html",
        pdf_count=pdf_count,
        chunk_count=chunk_count,
        llm_provider=LLM_PROVIDER,
    )


@app.route("/api/chat", methods=["POST"])
def chat():
    """Handle chat messages via the RAG pipeline."""
    data = request.get_json()
    question = data.get("question", "").strip()

    if not question:
        return jsonify({"error": "Please enter a question."}), 400

    try:
        result = ask(question, n_results=8)
        return jsonify({
            "answer": result["answer"],
            "sources": result["sources"],
            "num_chunks": result["num_chunks_used"],
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/index", methods=["POST"])
def reindex():
    """Trigger re-indexing of CVs."""
    try:
        result = index_cvs(force_reindex=True)
        return jsonify(result)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/stats")
def stats():
    """Return system statistics."""
    pdf_count = len([
        f for f in os.listdir(CV_OUTPUT_DIR)
        if f.endswith(".pdf") and not f.startswith("_tmp")
    ]) if os.path.exists(CV_OUTPUT_DIR) else 0

    try:
        idx = VectorIndex.load(INDEX_FILE)
        chunk_count = idx.count
    except Exception:
        chunk_count = 0

    return jsonify({
        "cvs": pdf_count,
        "chunks": chunk_count,
        "provider": LLM_PROVIDER,
    })


@app.route("/api/suggest")
def suggest():
    """Return sample questions for the user."""
    return jsonify({
        "questions": [
            "Who has experience with Python?",
            "Which candidate graduated from UPC?",
            "Find candidates with machine learning skills",
            "Who has worked at Google or Meta?",
            "List candidates with more than 10 years of experience",
            "Who speaks Spanish and has DevOps experience?",
            "Find candidates with AWS certifications",
            "Summarize the top 3 candidates for a Data Engineer role",
        ]
    })


if __name__ == "__main__":
    print("\n  AI CV Screener - Chat Interface")
    print("  ================================")
    print("  Open http://localhost:5000 in your browser\n")
    app.run(debug=False, host="0.0.0.0", port=5000)
