# AI-Powered CV Screener

An end-to-end AI-powered CV screening tool built with **RAG (Retrieval-Augmented Generation)** that lets you chat with a collection of resumes. Ask natural language questions about candidates and get grounded, sourced answers.

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Flask](https://img.shields.io/badge/Flask-3.0-green)
![ChromaDB](https://img.shields.io/badge/ChromaDB-Vector_Store-purple)
![n8n](https://img.shields.io/badge/n8n-Workflows_Included-orange)

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────┐
│                    AI CV Screener System                      │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────┐    ┌──────────────┐    ┌────────────────┐  │
│  │   CV Gen     │───>│  PDF CVs     │───>│  Text Extract  │  │
│  │  (Faker +    │    │  (30 files)  │    │  (PyMuPDF)     │  │
│  │   FPDF2)     │    └──────────────┘    └───────┬────────┘  │
│  └─────────────┘                                 │           │
│                                                  ▼           │
│                                        ┌─────────────────┐   │
│                                        │   Chunking      │   │
│                                        │  (800 chars,    │   │
│                                        │   150 overlap)  │   │
│                                        └────────┬────────┘   │
│                                                 │            │
│                                                 ▼            │
│  ┌─────────────┐                     ┌─────────────────┐    │
│  │  Gemini /    │◄────Embeddings────│  ChromaDB        │    │
│  │  OpenRouter  │                    │  Vector Store    │    │
│  │  (LLM)      │                    └────────┬────────┘    │
│  └──────┬──────┘                              │            │
│         │                                     │            │
│         ▼                          ┌──────────┘            │
│  ┌─────────────┐          ┌───────┴────────┐              │
│  │  Generated  │          │  Semantic       │              │
│  │  Answer     │◄─────────│  Search         │              │
│  └──────┬──────┘          └───────▲────────┘              │
│         │                         │                        │
│         ▼                         │                        │
│  ┌─────────────────────────────────────────────────┐      │
│  │              Flask Web Chat UI                   │      │
│  │  ┌─────────┐  ┌──────────┐  ┌──────────────┐   │      │
│  │  │ Question │─>│ RAG      │─>│ Answer +     │   │      │
│  │  │ Input    │  │ Pipeline │  │ Sources      │   │      │
│  │  └─────────┘  └──────────┘  └──────────────┘   │      │
│  └─────────────────────────────────────────────────┘      │
└──────────────────────────────────────────────────────────────┘
```

---

## Quick Start

### 1. Clone and Setup

```bash
cd ai-cv-screener
pip install -r requirements.txt
```

### 2. Configure API Key

```bash
# Copy the example env file
cp .env.example .env

# Edit .env and add your API key (choose one):
# - Google AI Studio (free): https://aistudio.google.com/apikey
# - OpenRouter (free models): https://openrouter.ai/settings/keys
```

### 3. Generate CVs

```bash
python generate_cvs.py
# Generates 30 realistic PDF CVs in the /cvs folder
```

### 4. Index CVs (Build Vector Store)

```bash
python rag_pipeline.py
# Extracts text, chunks it, embeds it, stores in ChromaDB
```

### 5. Launch Chat Interface

```bash
python app.py
# Open http://localhost:5000
```

### 6. Ask Questions!

Try these sample queries:
- *"Who has experience with Python?"*
- *"Which candidate graduated from UPC?"*
- *"Summarize the profile of candidates with ML experience"*
- *"Who speaks Spanish and knows Docker?"*
- *"Find the best candidates for a Data Engineer role"*

---

## Project Structure

```
ai-cv-screener/
├── app.py                  # Flask web server + API endpoints
├── generate_cvs.py         # CV generation pipeline (Faker + FPDF2)
├── rag_pipeline.py         # RAG: extract, chunk, embed, retrieve, generate
├── config.py               # Configuration and environment variables
├── requirements.txt        # Python dependencies
├── .env.example            # API key template
├── templates/
│   └── chat.html           # Beautiful dark-themed chat UI
├── cvs/                    # Generated PDF CVs (30 files)
├── vectorstore/            # ChromaDB persistent storage
├── n8n_workflows/          # n8n workflow JSONs (importable)
│   ├── 01_cv_generation.json
│   ├── 02_rag_indexing.json
│   └── 03_chat_rag.json
└── README.md
```

---

## Technical Decisions

### CV Generation (`generate_cvs.py`)
- **Faker** for realistic structured data (names, emails, phones, addresses)
- **FPDF2** for professional PDF generation with custom styling
- **Pillow** for avatar generation with initials
- Rich data pools: 50+ tech skills, 30+ companies, 20+ universities, 15+ job titles
- Each CV has: summary, 2-4 work experiences with bullets, education, skills, languages, certifications

### RAG Pipeline (`rag_pipeline.py`)
- **PyMuPDF** for fast PDF text extraction
- **Overlapping chunking** (800 chars, 150 overlap) for better context retrieval
- **ChromaDB** as the vector store (persistent, no server needed)
- **Google Gemini embeddings** (`text-embedding-004`) for semantic search
- **Cosine similarity** for relevance scoring
- **Source attribution**: every answer cites which CVs were used
- Supports both **Google Gemini** and **OpenRouter** LLMs

### Chat Interface (`app.py` + `chat.html`)
- **Flask** backend with REST API
- Dark-themed, responsive UI with real-time typing indicators
- Suggestion chips for common queries
- Source tags with relevance percentages
- Markdown rendering in responses

### n8n Workflows
Three importable workflow JSONs provided:
1. **CV Generation** - Generate CV data → LLM text → PDF
2. **RAG Indexing** - Read PDFs → Extract text → Chunk → Embed → Store
3. **Chat RAG** - Webhook → Embed query → Retrieve → Build prompt → LLM → Respond

---

## What We Can Do Better (Improvements & Ideas)

### Immediate Improvements
1. **Hybrid Search**: Combine vector similarity with BM25 keyword search for better retrieval accuracy
2. **Reranking**: Add a cross-encoder reranker (e.g., `ms-marco-MiniLM`) after initial retrieval to improve precision
3. **Structured Extraction**: Parse CVs into structured JSON (name, skills[], experience[]) using an LLM, enabling SQL-like queries
4. **Caching Layer**: Cache frequent queries and embeddings to reduce API calls and latency

### Advanced Features
5. **Multi-Modal CV Processing**: Use vision models (Gemini Pro Vision) to extract info from CV images, charts, and non-standard layouts
6. **Candidate Ranking**: Score and rank candidates against a job description using cosine similarity + LLM evaluation
7. **Bias Detection**: Flag potentially biased language in CVs or screening queries
8. **Conversation Memory**: Maintain chat history for follow-up questions ("Tell me more about candidate #3")
9. **Export Reports**: Generate PDF/Excel reports of screening results
10. **Batch Screening**: Upload a job description and automatically rank all 30 CVs

### Architecture Improvements
11. **Streaming Responses**: Use Server-Sent Events (SSE) for real-time LLM streaming instead of waiting for full response
12. **Async Processing**: Use async/await with `aiohttp` for parallel PDF processing and embedding generation
13. **Graph RAG**: Build a knowledge graph of candidates, skills, companies, and universities for relational queries
14. **Fine-tuned Embeddings**: Train domain-specific embedding model on HR/recruitment data for better similarity
15. **Evaluation Framework**: Build automated RAG evaluation (retrieval recall, answer faithfulness) using RAGAS or similar

### Production Readiness
16. **Authentication**: Add user auth (OAuth2, API keys) for multi-tenant access
17. **Rate Limiting**: Protect LLM API endpoints from abuse
18. **Observability**: Add logging, tracing (OpenTelemetry), and monitoring dashboards
19. **Containerization**: Docker Compose setup with ChromaDB, Flask, and n8n in separate containers
20. **CI/CD**: GitHub Actions for testing, linting, and deployment

### n8n-Specific Enhancements
21. **Webhook Chat UI**: Use n8n's built-in chat trigger node for a native chat experience
22. **Supabase/Postgres Vector Store**: Replace in-memory store with persistent vector DB via n8n nodes
23. **Error Handling Flows**: Add error handling nodes with retry logic and fallback models
24. **Scheduled Re-indexing**: Cron-triggered workflow to re-index when new CVs are added
25. **Slack/Teams Integration**: Connect the chat to Slack or Teams for recruiter-friendly access

---

## Demo Questions

| Question | What It Tests |
|----------|--------------|
| "Who has experience with Python?" | Skill-based filtering |
| "Which candidate graduated from UPC?" | Education-based search |
| "Summarize the profile of Jane Doe" | Individual candidate lookup |
| "Find candidates with ML and Docker skills" | Multi-criteria search |
| "Who speaks Spanish and has cloud experience?" | Language + skill combo |
| "Compare the top 3 Data Science candidates" | Comparative analysis |
| "Who has AWS certifications?" | Certification search |
| "List candidates with 10+ years experience" | Experience-based filtering |

---

## LLM Provider Options

| Provider | Model | Cost | Setup |
|----------|-------|------|-------|
| Google AI Studio | `gemini-2.0-flash` | Free (limited) | [Get API Key](https://aistudio.google.com/apikey) |
| OpenRouter | Various free models | Free | [Get API Key](https://openrouter.ai/settings/keys) |
| OpenRouter | `gpt-4o-mini` | ~$0.15/1M tokens | Same key |

---

## Technical Highlights

### 1. Overlapping Chunk Strategy
The chunking algorithm uses 150-character overlap between 800-character chunks. This ensures that information spanning chunk boundaries (like a skill mentioned near a job title) isn't lost during retrieval.

### 2. Source Attribution
Every answer includes the source CVs with relevance scores, making the system transparent and auditable - critical for HR/recruitment use cases.

### 3. Dual Provider Support
The system seamlessly switches between Google Gemini and OpenRouter with zero code changes - just update `.env`. This provides resilience and cost flexibility.

### 4. Professional CV Generation
The CV generator creates genuinely realistic documents with proper formatting, diverse backgrounds, and consistent data. The skill/company/university pools are curated for the tech industry.

---

## License

MIT - Built as a technical demonstration.
