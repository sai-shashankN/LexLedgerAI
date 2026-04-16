from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from app.local_demo import DemoIndex, build_reasoning_trace, generate_answer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="LexLedgerAI local demo CLI")
    parser.add_argument(
        "--pdf",
        default=str(Path("data/raw_pdf/RBI Master Direction KYC.pdf")),
        help="PDF to ingest before answering",
    )
    parser.add_argument(
        "--question",
        default="What does this document say about customer due diligence?",
        help="Question to ask after ingesting the PDF",
    )
    parser.add_argument(
        "--provider",
        choices=["local", "openrouter", "ollama"],
        default="local",
        help="Answer-generation backend",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
        help="Number of retrieved chunks to show",
    )
    return parser.parse_args()


async def main() -> None:
    args = parse_args()
    index = DemoIndex("data/demo_index.json")
    ingest_result = index.ingest_pdf(args.pdf)
    retrieval_hits = index.search(args.question, top_k=args.top_k)
    answer_bundle = await generate_answer(
        question=args.question,
        retrieval_hits=retrieval_hits,
        provider=args.provider,
    )
    trace = build_reasoning_trace(args.question, retrieval_hits)

    print("INGEST")
    print(ingest_result)
    print("\nANSWER")
    print(answer_bundle["answer"])
    print("\nRETRIEVAL TRACE")
    for hit in retrieval_hits:
        print(
            {
                "document_name": hit["document_name"],
                "page": hit["page"],
                "score": hit["score"],
                "matched_terms": hit["matched_terms"],
            }
        )
    print("\nREASONING TRACE")
    for step in trace:
        print(step)


if __name__ == "__main__":
    asyncio.run(main())
