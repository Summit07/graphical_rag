import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from datasets import Dataset
from ragas import evaluate

# Import pre-initialized metric instances for LangChain LLM & Embeddings evaluation
try:
    from ragas.metrics._answer_relevance import answer_relevancy
    from ragas.metrics._context_precision import context_precision
    from ragas.metrics._context_recall import context_recall
    from ragas.metrics._faithfulness import faithfulness
except ImportError:
    from ragas.metrics import (
        answer_relevancy,
        context_precision,
        context_recall,
        faithfulness,
    )

logger = logging.getLogger(__name__)

try:
    from backend.core.config import get_settings
    from backend.database.neo4j import get_neo4j_driver
    from backend.services.rag_service import run_graph_rag_pipeline
except ImportError:
    from core.config import get_settings
    from database.neo4j import get_neo4j_driver
    from services.rag_service import run_graph_rag_pipeline

EVAL_RESULTS_DIR = Path(__file__).resolve().parent / "eval_results"
EVAL_RESULTS_FILE = EVAL_RESULTS_DIR / "latest_evaluation.json"

# Default benchmark dataset based on project questions & knowledge graph
DEFAULT_BENCHMARK_CASES = [
    {
        "question": "Who sells the phone case related to iPhone 16?",
        "ground_truth": "Seller ABC sells the phone case related to iPhone 16.",
    },
    {
        "question": "Which accessories are compatible with iPhone 16?",
        "ground_truth": "AirPods Pro is compatible with iPhone 16.",
    },
    {
        "question": "Who purchased iPhone 16?",
        "ground_truth": "Rahul purchased the iPhone 16.",
    },
    {
        "question": "Which brand makes iPhone 16?",
        "ground_truth": "Apple makes the iPhone 16.",
    },
]


def get_latest_evaluation() -> Optional[Dict[str, Any]]:
    """Load latest evaluation result from disk cache if available."""
    if EVAL_RESULTS_FILE.exists():
        try:
            with open(EVAL_RESULTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


def save_evaluation(results: Dict[str, Any]) -> None:
    """Save evaluation results to disk cache."""
    EVAL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(EVAL_RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)


def run_ragas_evaluation(
    test_cases: Optional[List[Dict[str, str]]] = None,
    limit: int = 200,
    preferred_provider: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run RAGAS evaluation on the Graph RAG pipeline.
    
    1. Runs the live LangGraph pipeline (with automated failover) for each benchmark question.
    2. Builds the evaluation dataset with questions, answers, graph contexts, and ground truths.
    3. Runs RAGAS evaluators (faithfulness, answer_relevancy, context_precision, context_recall).
       All evaluators automatically log their traces to LangSmith when configured.
    4. Computes quantitative metric scores and returns sample-by-sample diagnostics.
    """
    settings = get_settings()
    missing_llm = settings.validate_llm_providers()
    if missing_llm:
        raise ValueError(f"Missing LLM configuration: {', '.join(missing_llm)}")

    cases = test_cases if (test_cases and len(test_cases) > 0) else DEFAULT_BENCHMARK_CASES
    driver = get_neo4j_driver()

    questions = []
    answers = []
    contexts = []
    ground_truths = []
    providers_used = []

    # Step 1: Collect predictions from Graph RAG pipeline (orchestrated via LangGraph with failover)
    for case in cases:
        q = case["question"]
        gt = case.get("ground_truth", "")

        pipeline_output = run_graph_rag_pipeline(
            question=q,
            limit=limit,
            driver=driver,
            provider=preferred_provider,
        )

        questions.append(q)
        answers.append(pipeline_output["answer"])
        contexts.append(pipeline_output["facts"] if pipeline_output["facts"] else ["No facts found."])
        ground_truths.append(gt)
        providers_used.append(pipeline_output.get("llm_provider", "unknown"))

    # Step 2: Build HuggingFace Dataset for RAGAS
    data_dict = {
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths,
    }
    dataset = Dataset.from_dict(data_dict)

    # Step 3: Configure Evaluator Models (Traced via LangSmith automatically)
    evaluator_embeddings = None
    # Determine whether Groq should be used for evaluation
    use_groq = (
        (preferred_provider == "groq" and settings.has_groq())
        or (preferred_provider is None and settings.PRIMARY_LLM_PROVIDER == "groq" and settings.has_groq())
        or (not settings.has_openai() and settings.has_groq())
    )

    if use_groq:
        from langchain_groq import ChatGroq
        evaluator_llm = ChatGroq(
            model=settings.GROQ_MODEL,
            api_key=settings.GROQ_API_KEY,
            temperature=0,
        )
        # Without OpenAI embeddings, evaluate LLM-based metrics (Faithfulness & Context Recall)
        metrics = [faithfulness, context_recall]
    elif settings.has_openai():
        from langchain_openai import ChatOpenAI, OpenAIEmbeddings
        evaluator_llm = ChatOpenAI(
            model=settings.OPENAI_MODEL,
            api_key=settings.OPENAI_API_KEY,
            temperature=0,
        )
        evaluator_embeddings = OpenAIEmbeddings(
            api_key=settings.OPENAI_API_KEY,
        )
        metrics = [faithfulness, answer_relevancy, context_precision, context_recall]
    else:
        raise ValueError("Neither Groq nor OpenAI API keys are available for RAGAS evaluation.")

    start_time = time.time()
    # Step 4: Run RAGAS evaluate
    eval_kwargs: Dict[str, Any] = {
        "dataset": dataset,
        "metrics": metrics,
        "llm": evaluator_llm,
        "raise_exceptions": False,
    }
    if evaluator_embeddings:
        eval_kwargs["embeddings"] = evaluator_embeddings

    eval_result = evaluate(**eval_kwargs)
    duration_seconds = round(time.time() - start_time, 2)

    # Step 5: Format results
    df = eval_result.to_pandas()

    def safe_mean(col_name: str) -> float:
        if col_name in df.columns:
            val = df[col_name].mean()
            return round(float(val), 4) if not (val != val) else 0.0
        return 0.0

    score_faithfulness = safe_mean("faithfulness")
    score_relevancy = safe_mean("answer_relevancy")
    score_precision = safe_mean("context_precision")
    score_recall = safe_mean("context_recall")

    active_scores = [s for s in [score_faithfulness, score_relevancy, score_precision, score_recall] if s > 0]
    avg_score = round(sum(active_scores) / len(active_scores), 4) if active_scores else 0.0

    # Format per-sample breakdown
    sample_records = []
    for idx, row in df.iterrows():
        sample_records.append({
            "index": int(idx) + 1,
            "question": str(row.get("question", "")),
            "answer": str(row.get("answer", "")),
            "ground_truth": str(row.get("ground_truth", "")),
            "contexts_count": len(row.get("contexts", [])),
            "llm_provider": providers_used[int(idx)] if int(idx) < len(providers_used) else "unknown",
            "faithfulness": round(float(row.get("faithfulness", 0.0)), 4) if not (row.get("faithfulness") != row.get("faithfulness")) else 0.0,
            "answer_relevancy": round(float(row.get("answer_relevancy", 0.0)), 4) if not (row.get("answer_relevancy") != row.get("answer_relevancy")) else 0.0,
            "context_precision": round(float(row.get("context_precision", 0.0)), 4) if not (row.get("context_precision") != row.get("context_precision")) else 0.0,
            "context_recall": round(float(row.get("context_recall", 0.0)), 4) if not (row.get("context_recall") != row.get("context_recall")) else 0.0,
        })

    response_data = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "sample_count": len(cases),
        "duration_seconds": duration_seconds,
        "langsmith_tracing": settings.is_langsmith_enabled(),
        "langsmith_project": settings.LANGCHAIN_PROJECT,
        "overall_scores": {
            "rag_score": avg_score,
            "faithfulness": score_faithfulness,
            "answer_relevancy": score_relevancy,
            "context_precision": score_precision,
            "context_recall": score_recall,
        },
        "samples": sample_records,
    }

    save_evaluation(response_data)
    return response_data
