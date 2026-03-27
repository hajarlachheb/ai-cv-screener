# n8n Setup Guide — AI CV Screener

## Step-by-Step Instructions

### 1. Start the Stack

```bash
cd ai-cv-screener
docker-compose up -d
```

This starts:
- **n8n** at http://localhost:5678
- **Gotenberg** (PDF engine) at http://localhost:3000

### 2. First-Time Account Setup
1. Open http://localhost:5678 in your browser
2. Create your n8n account (email, name, password)
3. Skip personalization questions if prompted

### 3. Add Google Gemini API Credential
1. Get a free API key from: https://aistudio.google.com/apikey
2. In n8n, go to the left sidebar → **Credentials** (key icon)
3. Click **"Add Credential"**
4. Search for **"Google Gemini (PaLM) API"**
5. Paste your API key and click **Save**

### 4. Import Workflows
Go to **Workflows → Import from File** and import in this order:

| # | File | Purpose |
|---|------|---------|
| 1 | `01 - CV Generation Pipeline.json` | Generate 30 CVs using Gemini + Gotenberg |
| 2 | `02-1 - AI Metadata Extraction (PDF → JSON).json` | AI-extract structured metadata into JSON |
| 3 | `02 - RAG Ingestion Pipeline.json` | Index PDFs + metadata into vector store |
| 4 | `03-1 - AI CV Screener Chat Enhanced (RAG + Metadata).json` | Enhanced chat (metadata + vector search) |

Optional:
- `03 - AI CV Screener Chat.json` — Basic chat (vector search only)
- `OPTIONAL - 04 - Recruiter View Builder (Structured CV Index).json` — Generate Excel index

### 5. Configure Credentials in Each Workflow
Open each workflow and:
1. Click on every **Google Gemini** / **Embeddings** / **LLM** node
2. Select your Google Gemini credential from the dropdown
3. Save the workflow (Ctrl+S)

### 6. Run the Pipeline

**Step 1 — Generate CVs (Workflow 01):**
- Open Workflow 01, click **Execute Workflow**
- Wait for 30 CVs to be generated (~2-3 min)
- Check: `cvs/` folder should have 30 PDFs

**Step 2 — Extract Metadata (Workflow 02-1):**
- Open Workflow 02-1, click **Execute Workflow**
- Gemini reads each PDF and extracts structured data (~1-2 min)
- Check: `cvs/` folder should now have 30 `_metadata.json` files

**Step 3 — Index into Vector Store (Workflow 02):**
- Open Workflow 02, click **Execute Workflow**
- PDFs are chunked with metadata headers and embedded into the vector store

**Step 4 — Start Chatting (Workflow 03-1):**
- Open Workflow 03-1
- Click the **Chat** button (bottom of the canvas)
- Ask questions about the candidates!

### 7. Sample Questions
- "Who has experience with Python?"
- "Find candidates in Paris with 10+ years experience"
- "Compare the top 3 candidates for a ML Engineer role"
- "Who speaks both English and French?"
- "Rank all candidates by years of experience"

---

## Troubleshooting

### "No credential selected" error
→ Open the workflow, click on each Gemini/Embeddings node, select your credential

### "No PDF files found" error in Workflow 02
→ Run Workflow 01 first to generate CVs
→ Check that `cvs/` folder has PDF files

### "No metadata found" in Workflow 03-1 chat
→ Run Workflow 02-1 first to generate `_metadata.json` files

### Node shows "?" icon after import
→ The node type may not match your n8n version
→ Delete the node, add a new one of the same type from the node panel, and reconfigure it

### Docker containers won't start
```bash
docker-compose down
docker-compose up -d
docker-compose logs -f n8n
```

### n8n can't write files
→ The `N8N_RESTRICT_FILE_ACCESS_TO=/data` env var in `docker-compose.yml` controls file access
→ All file operations must use paths under `/data/` (mapped to `./cvs` and `./n8n_workflows` on host)

### Chat not responding
→ Make sure Workflow 02 was run (to populate the vector store)
→ Make sure Workflow 02-1 was run (to create metadata JSONs)
→ Check that the Vector Store `memoryKey` is `cv_screener_vectorstore` in both Workflow 02 and 03-1
