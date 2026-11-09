import json
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from datasets import Dataset
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from ragas import evaluate
from ragas.metrics.collections import (
    answer_relevancy,
    context_precision,
    context_recall,
    faithfulness,
)

try:
    from backend.config import get_settings
    from backend.database import get_neo4j_driver
    from backend.services import get_openai_client, run_graph_rag_pipeline
except ImportError:
    from config import get_settings
    from database import get_neo4j_driver
    from services import get_openai_client, run_graph_rag_pipeline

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
) -> Dict[str, Any]:
    """
    Run RAGAS evaluation on the Graph RAG pipeline.
    
    1. Runs the live Graph RAG pipeline for each benchmark question.
    2. Builds the evaluation dataset with questions, answers, graph contexts, and ground truths.
    3. Runs RAGAS evaluators (faithfulness, answer_relevancy, context_precision, context_recall).
       All evaluators automatically log their traces to LangSmith when configured.
    4. Computes quantitative metric scores and returns sample-by-sample diagnostics.
    """
    settings = get_settings()
    missing_openai = settings.validate_openai()
    if missing_openai:
        raise ValueError(f"Missing OpenAI configuration: {', '.join(missing_openai)}")

    cases = test_cases if (test_cases and len(test_cases) > 0) else DEFAULT_BENCHMARK_CASES
    driver = get_neo4j_driver()
    client = get_openai_client()

    questions = []
    answers = []
    contexts = []
    ground_truths = []

    # Step 1: Collect predictions from Graph RAG pipeline
    for case in cases:
        q = case["question"]
        gt = case.get("ground_truth", "")

        # Execute the Graph RAG pipeline (this step is traced in LangSmith)
        pipeline_output = run_graph_rag_pipeline(
            question=q,
            limit=limit,
            driver=driver,
            client=client,
        )

        questions.append(q)
        answers.append(pipeline_output["answer"])
        # Ragas expects context as a list of strings for each sample
        contexts.append(pipeline_output["facts"] if pipeline_output["facts"] else ["No facts found."])
        ground_truths.append(gt)

    # Step 2: Build HuggingFace Dataset for RAGAS
    data_dict = {
        "question": questions,
        "answer": answers,
        "contexts": contexts,
        "ground_truth": ground_truths,
    }
    dataset = Dataset.from_dict(data_dict)

    # Step 3: Configure Evaluator Models (Traced via LangSmith automatically)
    evaluator_llm = ChatOpenAI(
        model=settings.OPENAI_MODEL,
        api_key=settings.OPENAI_API_KEY,
        temperature=0,
    )
    evaluator_embeddings = OpenAIEmbeddings(
        api_key=settings.OPENAI_API_KEY,
    )

    metrics = [
        faithfulness,
        answer_relevancy,
        context_precision,
        context_recall,
    ]

    start_time = time.time()
    # Step 4: Run RAGAS evaluate
    eval_result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=evaluator_llm,
        embeddings=evaluator_embeddings,
        raise_exceptions=False,
    )
    duration_seconds = round(time.time() - start_time, 2)

    # Step 5: Format results
    df = eval_result.to_pandas()

    # Calculate aggregate scores, safely handling NaN values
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
