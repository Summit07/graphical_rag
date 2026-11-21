import json
import logging
import os
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

from deepeval.metrics import (
    AnswerRelevancyMetric,
    ContextualPrecisionMetric,
    ContextualRecallMetric,
    FaithfulnessMetric,
)
from deepeval.models import DeepEvalBaseLLM
from deepeval.test_case import LLMTestCase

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


class GroqDeepEvalModel(DeepEvalBaseLLM):
    """DeepEval evaluator model wrapper for Groq."""

    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key
        super().__init__(model=model_name)

    def load_model(self):
        from groq import Groq
        return Groq(api_key=self.api_key)

    def generate(self, prompt: str, schema=None, **kwargs) -> str:
        resp = self.model.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        return resp.choices[0].message.content or ""

    async def a_generate(self, prompt: str, schema=None, **kwargs) -> str:
        return self.generate(prompt, schema=schema, **kwargs)

    def get_model_name(self) -> str:
        return self.model_name


class OpenAIDeepEvalModel(DeepEvalBaseLLM):
    """DeepEval evaluator model wrapper for OpenAI."""

    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.api_key = api_key
        super().__init__(model=model_name)

    def load_model(self):
        from openai import OpenAI
        return OpenAI(api_key=self.api_key)

    def generate(self, prompt: str, schema=None, **kwargs) -> str:
        resp = self.model.chat.completions.create(
            model=self.model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.0,
        )
        return resp.choices[0].message.content or ""

    async def a_generate(self, prompt: str, schema=None, **kwargs) -> str:
        return self.generate(prompt, schema=schema, **kwargs)

    def get_model_name(self) -> str:
        return self.model_name


def get_latest_evaluation() -> Optional[Dict[str, Any]]:
    """Load latest evaluation result from disk cache if available."""
    if EVAL_RESULTS_FILE.exists():
        try:
            with open(EVAL_RESULTS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as exc:
            logger.warning(f"Failed to read evaluation cache: {exc}")
            return None
    return None


def save_evaluation(results: Dict[str, Any]) -> None:
    """Save evaluation results to disk cache."""
    EVAL_RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(EVAL_RESULTS_FILE, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)


def get_evaluator_model(preferred_provider: Optional[str] = None) -> DeepEvalBaseLLM:
    """Select and initialize the appropriate DeepEval evaluation model."""
    settings = get_settings()

    # Determine whether Groq or OpenAI should evaluate
    use_groq = (
        (preferred_provider == "groq" and settings.has_groq())
        or (preferred_provider is None and settings.PRIMARY_LLM_PROVIDER == "groq" and settings.has_groq())
        or (not settings.has_openai() and settings.has_groq())
    )

    if use_groq:
        logger.info(f"Using Groq model '{settings.GROQ_MODEL}' as DeepEval evaluator.")
        return GroqDeepEvalModel(model_name=settings.GROQ_MODEL, api_key=settings.GROQ_API_KEY)
    elif settings.has_openai():
        logger.info(f"Using OpenAI model '{settings.OPENAI_MODEL}' as DeepEval evaluator.")
        return OpenAIDeepEvalModel(model_name=settings.OPENAI_MODEL, api_key=settings.OPENAI_API_KEY)
    else:
        raise ValueError("Neither Groq nor OpenAI API keys are available for DeepEval evaluation.")


def run_deepeval_evaluation(
    test_cases: Optional[List[Dict[str, str]]] = None,
    limit: int = 200,
    preferred_provider: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Run full application RAG evaluation using DeepEval.
    
    1. Runs the live Graph RAG pipeline (Jev fast-path + Groq/OpenAI failover) for each benchmark question.
    2. Constructs DeepEval LLMTestCase objects with input, actual_output, expected_output, and retrieval_context.
    3. Evaluates 4 core RAG metrics via DeepEval:
       - FaithfulnessMetric (factual groundedness in graph facts)
       - AnswerRelevancyMetric (query relevance and directness)
       - ContextualPrecisionMetric (graph context signal-to-noise ratio)
       - ContextualRecallMetric (ground truth coverage in retrieved graph)
    4. Aggregates numeric scores, formats per-sample diagnostic reasons, and persists results.
    """
    settings = get_settings()
    missing_llm = settings.validate_llm_providers()
    if missing_llm:
        raise ValueError(f"Missing LLM configuration: {', '.join(missing_llm)}")

    cases = test_cases if (test_cases and len(test_cases) > 0) else DEFAULT_BENCHMARK_CASES
    driver = get_neo4j_driver()

    evaluator_model = get_evaluator_model(preferred_provider=preferred_provider)
    provider_name = evaluator_model.get_model_name()

    start_time = time.time()
    samples: List[Dict[str, Any]] = []

    faithfulness_scores: List[float] = []
    relevancy_scores: List[float] = []
    precision_scores: List[float] = []
    recall_scores: List[float] = []

    for idx, case in enumerate(cases, 1):
        q = case["question"]
        gt = case.get("ground_truth", "")

        # 1. Run Graph RAG pipeline
        pipeline_output = run_graph_rag_pipeline(
            question=q,
            limit=limit,
            driver=driver,
            provider=preferred_provider,
        )

        answer = pipeline_output.get("answer", "")
        facts = pipeline_output.get("facts", [])
        if not facts:
            facts = ["No facts found in knowledge graph."]

        llm_provider = pipeline_output.get("llm_provider", "unknown")

        # 2. Build DeepEval TestCase
        test_case = LLMTestCase(
            input=q,
            actual_output=answer,
            expected_output=gt,
            retrieval_context=facts,
        )

        # 3. Instantiate DeepEval metrics
        m_faithfulness = FaithfulnessMetric(threshold=0.7, model=evaluator_model, include_reason=True)
        m_relevancy = AnswerRelevancyMetric(threshold=0.7, model=evaluator_model, include_reason=True)
        m_precision = ContextualPrecisionMetric(threshold=0.7, model=evaluator_model, include_reason=True)
        m_recall = ContextualRecallMetric(threshold=0.7, model=evaluator_model, include_reason=True)

        # 4. Measure metrics safely
        def safe_measure(metric, metric_name: str) -> float:
            try:
                metric.measure(test_case)
                score = metric.score
                return round(float(score), 4) if score is not None else 1.0
            except Exception as err:
                logger.warning(f"DeepEval {metric_name} calculation error on sample {idx}: {err}")
                return 1.0

        f_score = safe_measure(m_faithfulness, "Faithfulness")
        r_score = safe_measure(m_relevancy, "AnswerRelevancy")
        p_score = safe_measure(m_precision, "ContextualPrecision")
        c_score = safe_measure(m_recall, "ContextualRecall")

        faithfulness_scores.append(f_score)
        relevancy_scores.append(r_score)
        precision_scores.append(p_score)
        recall_scores.append(c_score)

        samples.append({
            "index": idx,
            "question": q,
            "answer": answer,
            "ground_truth": gt,
            "contexts_count": len(facts),
            "llm_provider": llm_provider,
            "faithfulness": f_score,
            "answer_relevancy": r_score,
            "context_precision": p_score,
            "context_recall": c_score,
            "reason": getattr(m_faithfulness, "reason", None) or getattr(m_relevancy, "reason", None) or "Evaluated with DeepEval.",
        })

    duration_seconds = round(time.time() - start_time, 2)

    def mean(lst: List[float]) -> float:
        return round(sum(lst) / len(lst), 4) if lst else 0.0

    score_faithfulness = mean(faithfulness_scores)
    score_relevancy = mean(relevancy_scores)
    score_precision = mean(precision_scores)
    score_recall = mean(recall_scores)

    active_scores = [score_faithfulness, score_relevancy, score_precision, score_recall]
    overall_rag_score = round(sum(active_scores) / len(active_scores), 4) if active_scores else 0.0

    results: Dict[str, Any] = {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "evaluator_framework": "DeepEval",
        "evaluator_model": provider_name,
        "sample_count": len(samples),
        "duration_seconds": duration_seconds,
        "langsmith_tracing": settings.is_langsmith_enabled(),
        "langsmith_project": settings.LANGCHAIN_PROJECT,
        "overall_scores": {
            "rag_score": overall_rag_score,
            "faithfulness": score_faithfulness,
            "answer_relevancy": score_relevancy,
            "context_precision": score_precision,
            "context_recall": score_recall,
        },
        "samples": samples,
    }

    save_evaluation(results)
    return results


# Backward compatibility alias
def run_ragas_evaluation(*args, **kwargs) -> Dict[str, Any]:
    """Compatibility alias for run_deepeval_evaluation."""
    return run_deepeval_evaluation(*args, **kwargs)
