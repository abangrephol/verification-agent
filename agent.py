"""
Verification Agent — validates outputs from other agents across multiple quality dimensions.

The verification agent is a quality assurance layer that checks:
  - format: structure, JSON validity, schema compliance
  - factual: cross-reference claims with web search
  - consistency: internal contradictions
  - completeness: against requirements checklist

Run:
  source .venv/bin/activate
  python agent.py
"""

import hashlib
import json
import uuid
from datetime import datetime
from typing import Any

import chromadb
from langchain_ollama import ChatOllama

from verifier import VerificationEngine


def _default_engine():
    """Build the default Ollama model + verification engine."""
    model = ChatOllama(
        model="qwen3.5:9b",
        base_url="http://localhost:11434",
        temperature=0.1,
    )
    return VerificationEngine(model)


class VerificationMemory:
    """ChromaDB-backed store for verification results (audit trail)."""

    def __init__(self, persist_dir: str = "~/.chromadb/verification"):
        self.persist_dir = persist_dir.replace("~", __import__("os").path.expanduser("~"))
        self._client = chromadb.PersistentClient(path=self.persist_dir)
        self._collection = self._client.get_or_create_collection("verification_results")

    def save(self, result: dict[str, Any]) -> str:
        """Save a verification result and return its ID."""
        record_id = str(uuid.uuid4())
        meta = {
            "id": record_id,
            "timestamp": datetime.utcnow().isoformat(),
            "content_hash": hashlib.md5(result.get("content", "").encode()).hexdigest()[:12],
            "overall_score": result.get("overall_score", 0),
            "dimensions": json.dumps({k: v.get("score", 0) for k, v in result.get("dimensions", {}).items()}),
        }
        self._collection.add(
            ids=[record_id],
            documents=[json.dumps(result)],
            metadatas=[meta],
        )
        return record_id

    def query(self, filter_dict: dict | None = None, limit: int = 20) -> list[dict[str, Any]]:
        """Query past verification results."""
        results = self._collection.query(
            query_texts=[filter_dict.get("query", "")] if filter_dict else [""],
            n_results=limit,
        )
        records = []
        if results and results["ids"]:
            for i, rid in enumerate(results["ids"][0]):
                meta = results["metadatas"][0][i]
                doc = results["documents"][0][i]
                records.append({"id": rid, "metadata": meta, "result": json.loads(doc)})
        return records

    def count(self) -> int:
        return self._collection.count()

    def clear(self):
        """Clear all verification history."""
        all_ids = self._collection.get()["ids"]
        if all_ids:
            self._collection.delete(ids=all_ids)


class VerificationAgent:
    """Main verification agent — wraps VerificationEngine with memory and CLI."""

    def __init__(self, engine: VerificationEngine | None = None):
        self.engine = engine or _default_engine()
        self.memory = VerificationMemory()

    def verify(
        self,
        content: str,
        dimensions: list[str] | None = None,
        context: dict | None = None,
        save: bool = True,
    ) -> dict[str, Any]:
        """Verify content across dimensions, optionally saving to history."""
        result = self.engine.verify(content, dimensions, context)
        if save:
            record_id = self.memory.save(result)
            result["_record_id"] = record_id
        return result

    def batch_verify(
        self,
        items: list[dict],
        dimensions: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        """Verify multiple items, returning results for each."""
        results = []
        for item in items:
            r = self.verify(
                item.get("content", ""),
                dimensions,
                item.get("context"),
                save=True,
            )
            results.append(r)
        return results

    def history(self, limit: int = 20) -> list[dict]:
        """Get recent verification results."""
        return self.memory.query(limit=limit)

    def summary_stats(self) -> dict[str, Any]:
        """Compute aggregate stats across all verifications."""
        records = self.history(limit=1000)
        if not records:
            return {"total": 0, "avg_score": 0, "by_dimension": {}}

        scores = [r["metadata"]["overall_score"] for r in records]
        dim_totals = {d: [] for d in ["format", "factual", "consistency", "completeness"]}
        for r in records:
            dims = json.loads(r["metadata"]["dimensions"])
            for d, s in dims.items():
                dim_totals[d].append(s)

        return {
            "total": len(records),
            "avg_score": int(sum(scores) / len(scores)),
            "min_score": min(scores),
            "max_score": max(scores),
            "by_dimension": {
                d: int(sum(v) / len(v)) if v else 0
                for d, v in dim_totals.items()
            },
        }


# ─── CLI ─────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("Verification Agent")
    print("Model: Ollama qwen3.5:9b | Memory: ChromaDB")
    print("Dimensions: format, factual, consistency, completeness")
    print("Type 'exit' to quit | 'history' for past verifications | 'stats' for summary")
    print("=" * 60)

    agent = VerificationAgent()
    print(f"\nLoaded. Total verifications recorded: {agent.memory.count()}")

    while True:
        user = input("\nYou: ").strip()
        if user.lower() in ("exit", "quit"):
            print("Goodbye!")
            break
        if user.lower() == "history":
            records = agent.history(limit=5)
            if not records:
                print("No verification history yet.")
            else:
                for r in records:
                    meta = r["metadata"]
                    print(f"\n[{meta['timestamp']}] Score: {meta['overall_score']} | ID: {r['id']}")
            continue
        if user.lower() == "stats":
            stats = agent.summary_stats()
            print(f"\nTotal verifications: {stats['total']}")
            print(f"Average score: {stats['avg_score']}")
            print(f"Score range: {stats['min_score']} – {stats['max_score']}")
            print("By dimension:", stats["by_dimension"])
            continue

        if not user:
            continue

        print("\nRunning verification...")
        result = agent.verify(user)
        print(f"\nOverall Score: {result['overall_score']}/100")
        for dim, data in result["dimensions"].items():
            status = "✓" if data["status"] == "PASS" else "✗"
            print(f"  {status} {dim.capitalize()}: {data['score']}/100 — {data['details']}")
        print(f"\nSaved as: {result['_record_id']}")


if __name__ == "__main__":
    main()
