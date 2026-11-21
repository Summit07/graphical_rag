#!/usr/bin/env python3
"""
Standalone CLI script to evaluate the Graph RAG pipeline using DeepEval.
Evaluates Faithfulness, Answer Relevancy, Contextual Precision, and Contextual Recall.
Supports Groq and OpenAI with automated multi-LLM failover.

Usage:
    python backend/scripts/evaluate_deepeval.py
"""

import os
import sys
from pathlib import Path

# Ensure backend directory is in python path
SCRIPTS_DIR = Path(__file__).resolve().parent
BACKEND_DIR = SCRIPTS_DIR.parent
PROJECT_ROOT = BACKEND_DIR.parent

for path in [str(BACKEND_DIR), str(PROJECT_ROOT)]:
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from backend.core.config import get_settings
    from backend.evaluation.deepeval_evaluator import (
        DEFAULT_BENCHMARK_CASES,
        run_deepeval_evaluation,
    )
except ImportError:
    from core.config import get_settings
    from evaluation.deepeval_evaluator import (
        DEFAULT_BENCHMARK_CASES,
        run_deepeval_evaluation,
    )


def main():
    settings = get_settings()

    print("=" * 68)
    print(" 🚀 Graph RAG Pipeline Evaluation (DeepEval + LangGraph + Groq/OpenAI)")
    print("=" * 68)

    active_providers = settings.get_active_providers()
    print(f"• Active LLM Providers: {active_providers or 'None'}")
    print(f"• Primary Provider:     {settings.PRIMARY_LLM_PROVIDER}")
    print(f"• Multi-LLM Failover:   {'ENABLED' if settings.ENABLE_LLM_FALLBACK and len(active_providers) > 1 else 'DISABLED'}")
    print(f"• Groq Model:           {settings.GROQ_MODEL} ({'Configured' if settings.has_groq() else 'Not configured'})")
    print(f"• OpenAI Model:         {settings.OPENAI_MODEL} ({'Configured' if settings.has_openai() else 'Not configured'})")
    print(f"• Neo4j URI:            {settings.NEO4J_URI or 'Not set'}")
    print(f"• LangSmith Tracing:    {'ENABLED' if settings.is_langsmith_enabled() else 'DISABLED'}")
    if settings.is_langsmith_enabled():
        print(f"• LangSmith Project:    {settings.LANGCHAIN_PROJECT}")
    print(f"• Benchmark Cases:      {len(DEFAULT_BENCHMARK_CASES)} queries")
    print("-" * 68)

    missing = settings.validate_llm_providers()
    if missing:
        print(f"❌ Error: Missing configuration: {', '.join(missing)}")
        print("Please configure GROQ_API_KEY or OPENAI_API_KEY in your .env file.")
        sys.exit(1)

    print("Running Graph RAG pipeline and calculating DeepEval metrics...")
    print("Evaluating Faithfulness, Answer Relevancy, Contextual Precision, Contextual Recall...\n")

    try:
        results = run_deepeval_evaluation()
    except Exception as e:
        print(f"❌ Evaluation failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

    overall = results["overall_scores"]

    print("=" * 68)
    print(" 📊 EVALUATION SUMMARY (DeepEval NUMERIC SCORES)")
    print("=" * 68)
    print(f"  Overall RAG Score:     {overall['rag_score']:.4f}")
    print(f"  Faithfulness:          {overall['faithfulness']:.4f}  (Groundedness in graph facts)")
    print(f"  Answer Relevancy:      {overall['answer_relevancy']:.4f}  (Direct relevance to query)")
    print(f"  Contextual Precision:  {overall['context_precision']:.4f}  (Retrieval signal-to-noise)")
    print(f"  Contextual Recall:     {overall['context_recall']:.4f}  (Ground truth coverage)")
    print(f"  Evaluation Duration:   {results['duration_seconds']}s")
    print(f"  Evaluator Model:       {results.get('evaluator_model', 'N/A')}")
    print("-" * 68)

    print("\n📋 Sample-by-Sample Breakdown:")
    for sample in results["samples"]:
        print(f"\n[{sample['index']}] Question: {sample['question']}")
        print(f"    Answer:     {sample['answer']}")
        print(f"    Reference:  {sample['ground_truth']}")
        print(f"    Provider:   {sample.get('llm_provider', 'unknown')}")
        print(f"    Scores:     Faithfulness={sample['faithfulness']} | Relevancy={sample['answer_relevancy']} | Precision={sample['context_precision']} | Recall={sample['context_recall']}")
        if sample.get("reason"):
            print(f"    Reason:     {sample['reason']}")

    if results["langsmith_tracing"]:
        print("\n" + "=" * 68)
        print(" 🔍 LANGSMITH OBSERVABILITY TRACE")
        print("=" * 68)
        print(f"All traces and evaluation steps logged to project: '{results['langsmith_project']}'")
        print("View live traces at: https://smith.langchain.com")
        print("=" * 68)

    print("\n✅ Evaluation completed successfully! Results cached to eval_results/latest_evaluation.json\n")


if __name__ == "__main__":
    main()
