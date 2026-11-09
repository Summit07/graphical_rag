#!/usr/bin/env python3
"""
Standalone CLI script to evaluate the Graph RAG pipeline using RAGAS.
Traces and logs all evaluations to LangSmith automatically.

Usage:
    python backend/evaluate_ragas.py
"""

import sys
import os
from pathlib import Path

# Ensure backend directory is in python path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))
if str(BASE_DIR.parent) not in sys.path:
    sys.path.insert(0, str(BASE_DIR.parent))

from config import get_settings
from evaluation import run_ragas_evaluation, DEFAULT_BENCHMARK_CASES


def main():
    settings = get_settings()

    print("=" * 65)
    print(" 🚀 Graph RAG Pipeline Evaluation (RAGAS + LangSmith)")
    print("=" * 65)

    print(f"• Target Model:         {settings.OPENAI_MODEL}")
    print(f"• Neo4j URI:            {settings.NEO4J_URI or 'Not set'}")
    print(f"• LangSmith Tracing:    {'ENABLED' if settings.is_langsmith_enabled() else 'DISABLED (Set LANGCHAIN_TRACING_V2=true and LANGCHAIN_API_KEY)'}")
    if settings.is_langsmith_enabled():
        print(f"• LangSmith Project:    {settings.LANGCHAIN_PROJECT}")
        print(f"• LangSmith Endpoint:   {settings.LANGCHAIN_ENDPOINT}")
    print(f"• Benchmark Cases:      {len(DEFAULT_BENCHMARK_CASES)} queries")
    print("-" * 65)

    missing = settings.validate_openai()
    if missing:
        print(f"❌ Error: Missing configuration: {', '.join(missing)}")
        print("Please configure OPENAI_API_KEY in your .env file.")
        sys.exit(1)

    print("Running Graph RAG pipeline and calculating RAGAS metrics...")
    print("This may take 15-45 seconds depending on LLM response times...\n")

    try:
        results = run_ragas_evaluation()
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    overall = results["overall_scores"]

    print("=" * 65)
    print(" 📊 EVALUATION SUMMARY (RAGAS NUMERIC SCORES)")
    print("=" * 65)
    print(f"  Overall RAG Score:     {overall['rag_score']:.4f}")
    print(f"  Faithfulness:          {overall['faithfulness']:.4f}  (Groundedness in graph facts)")
    print(f"  Answer Relevancy:      {overall['answer_relevancy']:.4f}  (Direct relevance to query)")
    print(f"  Context Precision:     {overall['context_precision']:.4f}  (Retrieval signal-to-noise)")
    print(f"  Context Recall:        {overall['context_recall']:.4f}  (Ground truth coverage)")
    print(f"  Evaluation Duration:   {results['duration_seconds']}s")
    print("-" * 65)

    print("\n📋 Sample-by-Sample Breakdown:")
    for sample in results["samples"]:
        print(f"\n[{sample['index']}] Question: {sample['question']}")
        print(f"    Answer:     {sample['answer']}")
        print(f"    Reference:  {sample['ground_truth']}")
        print(f"    Scores:     Faithfulness={sample['faithfulness']} | Relevancy={sample['answer_relevancy']} | Precision={sample['context_precision']} | Recall={sample['context_recall']}")

    if results["langsmith_tracing"]:
        print("\n" + "=" * 65)
        print(" 🔍 LANGSMITH OBSERVABILITY TRACE")
        print("=" * 65)
        print(f"All traces and evaluation steps logged to project: '{results['langsmith_project']}'")
        print("View live traces at: https://smith.langchain.com")
        print("=" * 65)

    print("\n✅ Evaluation completed successfully! Results cached to eval_results/latest_evaluation.json\n")


if __name__ == "__main__":
    main()
