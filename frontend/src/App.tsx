const implementedNow = [
  "FastAPI backend with health and readiness checks",
  "Document upload for text, markdown, and PDF sources",
  "SQLite FTS/BM25 retrieval with optional Qdrant vector hybrid search",
  "Citation-backed chat with planner, retriever, reasoner, and verifier trace",
  "Provider abstraction for Ollama, OpenRouter, and Gemini",
  "Cloud Run-ready backend container path",
];

const plannedNext = [
  "Production-grade frontend chat and document management UX",
  "Stronger semantic embeddings beyond the current local hashing embedder",
  "Persistent cloud metadata and vector storage for non-demo deployments",
  "Authentication and multi-user controls if product scope expands",
];

export default function App() {
  return (
    <main className="app-shell">
      <section className="hero">
        <p className="eyebrow">LexLedgerAI</p>
        <h1>Legal RAG backend is active; frontend UX is still light.</h1>
        <p className="lede">
          LexLedgerAI now has a working backend for legal and regulatory document
          ingestion, keyword retrieval, provider-backed answers, citations, and
          verifier metadata. This React surface is intentionally honest: it is a
          status page, not the finished analyst workspace.
        </p>
      </section>

      <section className="panel-grid">
        <article className="panel">
          <h2>Implemented now</h2>
          <ul>
            {implementedNow.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </article>

        <article className="panel">
          <h2>Planned next</h2>
          <ul>
            {plannedNext.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </article>
      </section>

      <section className="panel architecture">
        <h2>Runtime stack</h2>
        <p>
          FastAPI backend, React frontend, SQLite FTS retrieval, optional
          Qdrant vector retrieval with local hashing embeddings, structured
          request logging, and generation providers for Ollama, OpenRouter, and
          Gemini.
        </p>
      </section>
    </main>
  );
}
