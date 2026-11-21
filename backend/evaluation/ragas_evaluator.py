"""
DeepEval RAG Evaluator (Replaces legacy Ragas).
All functions forwarded to deepeval_evaluator.
"""

from .deepeval_evaluator import (
    DEFAULT_BENCHMARK_CASES,
    EVAL_RESULTS_DIR,
    EVAL_RESULTS_FILE,
    GroqDeepEvalModel,
    OpenAIDeepEvalModel,
    get_evaluator_model,
    get_latest_evaluation,
    run_deepeval_evaluation,
    run_ragas_evaluation,
    save_evaluation,
)

__all__ = [
    "DEFAULT_BENCHMARK_CASES",
    "EVAL_RESULTS_DIR",
    "EVAL_RESULTS_FILE",
    "GroqDeepEvalModel",
    "OpenAIDeepEvalModel",
    "get_evaluator_model",
    "get_latest_evaluation",
    "run_deepeval_evaluation",
    "run_ragas_evaluation",
    "save_evaluation",
]
