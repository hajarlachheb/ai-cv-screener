"""
One-command launcher: generates CVs, indexes them, and starts the chat server.
Usage: python run.py
"""

import os
import sys

def main():
    print("=" * 60)
    print("  AI-Powered CV Screener - Full Pipeline")
    print("=" * 60)

    from config import GOOGLE_API_KEY, OPENROUTER_API_KEY

    if not GOOGLE_API_KEY and not OPENROUTER_API_KEY:
        print("\n  WARNING: No API key configured!")
        print("  Copy .env.example to .env and add your key.")
        print("  The app will still work but LLM answers will be limited.\n")

    print("\n[1/3] Generating CVs...")
    from generate_cvs import main as gen_main
    gen_main()

    print("\n[2/3] Indexing CVs into vector store...")
    from rag_pipeline import index_cvs
    index_cvs(force_reindex=True)

    print("\n[3/3] Starting chat server...")
    print("  Open http://localhost:5000 in your browser\n")
    from app import app
    app.run(debug=False, host="0.0.0.0", port=5000)


if __name__ == "__main__":
    main()
