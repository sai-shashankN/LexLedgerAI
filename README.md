# LexLedgerAI

LexLedgerAI is now a minimal local demo for legal and financial PDF question answering. It can ingest a PDF, retrieve the most relevant chunks for a question, return an answer through a small reasoning layer, and expose the retrieval trace that grounded the answer.

## What It Does

- Ingests one or more local PDFs into a lightweight JSON-backed index.
- Retrieves the highest-signal chunks for a question with matched-term and score traces.
- Returns a reasoning trace with question classification and retrieval decisions.
- Supports three answer backends:
  - `local`: extractive local answer, no external model required
  - `openrouter`: remote model via OpenRouter
  - `ollama`: local model via Ollama

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Start the API

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://127.0.0.1:8000`.

### 3. Ingest a PDF

This uses the included RBI KYC sample by default:

```bash
curl -X POST http://127.0.0.1:8000/api/demo/ingest ^
  -H "Content-Type: application/json" ^
  -d "{\"pdf_path\":\"data/raw_pdf/RBI Master Direction KYC.pdf\"}"
```

### 4. Ask a question

```bash
curl -X POST http://127.0.0.1:8000/api/demo/ask ^
  -H "Content-Type: application/json" ^
  -d "{\"question\":\"What does this document say about customer due diligence?\",\"provider\":\"local\"}"
```

## CLI Demo

You can also run the whole flow from the terminal:

```bash
python demo_cli.py --pdf "data/raw_pdf/RBI Master Direction KYC.pdf" --question "What does this document say about customer due diligence?"
```

## Provider Configuration

### OpenRouter

Set these environment variables before calling `/api/demo/ask` with `"provider":"openrouter"`:

```bash
set OPENROUTER_API_KEY=your_key_here
set OPENROUTER_MODEL=openai/gpt-4o-mini
```

### Ollama

Start Ollama locally, pull a model, then call `/api/demo/ask` with `"provider":"ollama"`:

```bash
ollama pull llama3.1:8b
set OLLAMA_BASE_URL=http://localhost:11434
set OLLAMA_MODEL=llama3.1:8b
```

## Sample Query And Output

Sample query:

```json
{
  "question": "What does this document say about customer due diligence?",
  "provider": "local"
}
```

Representative output shape:

```json
{
  "question": "What does this document say about customer due diligence?",
  "provider": "local",
  "answer": "Based on RBI Master Direction KYC.pdf p.12, RBI Master Direction KYC.pdf p.14, and RBI Master Direction KYC.pdf p.8, the most relevant evidence is ...",
  "retrieval_trace": [
    {
      "chunk_id": "RBI Master Direction KYC-p12-c1",
      "document_name": "RBI Master Direction KYC.pdf",
      "page": 12,
      "score": 0.41,
      "matched_terms": ["customer", "diligence"],
      "excerpt": "..."
    }
  ],
  "reasoning_trace": [
    {
      "step": "question_analysis",
      "details": {
        "question_type": "rule_check",
        "keywords": ["customer", "diligence"]
      }
    },
    {
      "step": "retrieval",
      "details": {
        "top_chunks": [
          {
            "chunk_id": "RBI Master Direction KYC-p12-c1",
            "document_name": "RBI Master Direction KYC.pdf",
            "page": 12,
            "score": 0.41
          }
        ]
      }
    }
  ]
}
```

## Local Demo Files

- API entrypoint: `app/main.py`
- Demo engine: `app/local_demo.py`
- CLI runner: `demo_cli.py`
- JSON index output: `data/demo_index.json`

## Notes

- The current demo path is intentionally local-first and does not require Pinecone, Supabase, MongoDB, or OAuth.
- The older cloud-oriented files are still in the repo, but the runnable demo path is the local API and CLI above.
