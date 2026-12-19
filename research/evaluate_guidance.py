import argparse
from collections import Counter
import json
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter

from antive.guidance import PurchaseSignals, search_evidence, template_for
from antive.rag import RagSettings, purchase_guidance

FIXTURES = Path(__file__).with_name("guidance-fixtures.json")


def evaluate(settings: RagSettings | None) -> dict:
    fixtures = json.loads(FIXTURES.read_text(encoding="utf-8"))
    queries = []
    for query, expected in fixtures["queries"]:
        retrieved = [source["id"] for source in search_evidence(query)]
        queries.append({"query": query, "expected_source": expected, "retrieved": retrieved})

    rows = []
    for case in fixtures["cases"]:
        signals = PurchaseSignals(**case["signals"])
        baseline = template_for(signals)
        start = perf_counter()
        output = purchase_guidance(signals, settings)
        rows.append({
            "item": case["item"], "profile": case["profile"], "expected_context": case["expected_context"],
            "expected_source": case["expected_source"], "context": output["context"], "source": output["source"]["id"],
            "mode": output["mode"], "fallback_reason": output.get("reason"), "handwritten": baseline["text"],
            "output": output["text"], "elapsed_ms": round((perf_counter() - start) * 1000),
        })

    available = [row for row in queries if row["expected_source"] is not None]
    unknown = [row for row in queries if row["expected_source"] is None]
    timings = sorted(row["elapsed_ms"] for row in rows)
    generated = [row for row in rows if row["mode"] == "rag"]
    return {
        "model": settings.model if settings else None,
        "summary": {
            "purchase_cases": len(rows),
            "purchase_context_matches": sum(row["expected_context"] == row["context"] for row in rows),
            "purchase_source_matches": sum(row["expected_source"] == row["source"] for row in rows),
            "supported_search_queries": len(available),
            "search_hit_at_1": sum(row["retrieved"][:1] == [row["expected_source"]] for row in available),
            "search_hit_at_3": sum(row["expected_source"] in row["retrieved"] for row in available),
            "unsupported_search_queries": len(unknown),
            "unsupported_queries_without_source": sum(not row["retrieved"] for row in unknown),
            "accepted_generated": len(generated), "unique_generated": len({row["output"] for row in generated}),
            "template_fallbacks": len(rows) - len(generated),
            "fallback_reasons": dict(Counter(row["fallback_reason"] for row in rows if row["fallback_reason"])),
            "guidance_p50_ms": median(timings), "guidance_p95_ms": timings[ceil(len(timings) * 0.95) - 1],
        },
        "queries": queries,
        "cases": rows,
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluate the retrieval and guidance path used by the Antive API.")
    parser.add_argument("--endpoint", help="Base URL of an OpenAI-compatible model server")
    parser.add_argument("--model", default="antive-local")
    parser.add_argument("--timeout", type=float, default=5.0)
    parser.add_argument("--output", type=Path, default=Path("research/guidance-results.json"))
    args = parser.parse_args()
    settings = RagSettings(args.endpoint.rstrip("/"), args.model, timeout=args.timeout) if args.endpoint else None
    report = evaluate(settings)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))


if __name__ == "__main__":
    main()
