"use client";

import React, { useState } from "react";
import { EvaluationResponse, BenchmarkCase } from "@/types";
import {
  Activity,
  Play,
  CheckCircle2,
  AlertCircle,
  ExternalLink,
  ShieldCheck,
  Target,
  FileCheck,
  ListOrdered,
  Clock,
  Sparkles,
  Layers,
} from "lucide-react";

interface EvaluationSectionProps {
  evaluation: EvaluationResponse | null;
  loading: boolean;
  onRunEvaluation: () => Promise<void>;
  benchmarkCases: BenchmarkCase[];
}

export function EvaluationSection({
  evaluation,
  loading,
  onRunEvaluation,
  benchmarkCases,
}: EvaluationSectionProps) {
  const [selectedSample, setSelectedSample] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleRun = async () => {
    setError(null);
    try {
      await onRunEvaluation();
    } catch (err: any) {
      setError(err.message || "Failed to execute evaluation.");
    }
  };

  const scores = evaluation?.overall_scores;

  const getScoreBadgeColor = (val: number) => {
    if (val >= 0.85) return "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/20";
    if (val >= 0.65) return "bg-amber-500/10 text-amber-600 dark:text-amber-400 border-amber-500/20";
    return "bg-rose-500/10 text-rose-600 dark:text-rose-400 border-rose-500/20";
  };

  return (
    <div className="w-full max-w-5xl mx-auto px-4 space-y-6">
      {/* Section Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-2">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-purple-600 via-pink-600 to-amber-500 flex items-center justify-center text-white shadow-md shadow-pink-500/20">
            <Activity className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-800 dark:text-slate-100 flex items-center gap-2">
              <span>DeepEval Pipeline Evaluation</span>
              <span className="text-xs px-2.5 py-0.5 rounded-full bg-purple-500/10 text-purple-600 dark:text-purple-400 font-semibold border border-purple-500/20">
                LangSmith Traced
              </span>
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Quantitative quality assessment of retrieval, faithfulness, and answer relevance
            </p>
          </div>
        </div>

        <button
          onClick={handleRun}
          disabled={loading}
          className="flex items-center gap-2 px-5 py-2.5 rounded-xl font-semibold text-xs text-white bg-gradient-to-r from-purple-600 via-pink-600 to-amber-500 hover:opacity-95 shadow-md shadow-purple-500/25 transition-all disabled:opacity-50 disabled:cursor-not-allowed hover:scale-[1.02] active:scale-[0.98]"
        >
          {loading ? (
            <>
              <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              <span>Evaluating with DeepEval...</span>
            </>
          ) : (
            <>
              <Play className="w-4 h-4 fill-white" />
              <span>Run DeepEval Evaluation</span>
            </>
          )}
        </button>
      </div>

      {/* LangSmith Observability Integration Banner */}
      <div className="p-4 rounded-2xl border border-indigo-200/80 dark:border-indigo-900/60 bg-gradient-to-r from-indigo-50/90 via-purple-50/60 to-pink-50/60 dark:from-indigo-950/40 dark:via-purple-950/30 dark:to-pink-950/30 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-2.5">
          <div className="w-2.5 h-2.5 rounded-full bg-emerald-500 animate-ping" />
          <div>
            <span className="font-bold text-indigo-950 dark:text-indigo-200">
              LangSmith End-to-End Tracing:
            </span>{" "}
            <span className="text-slate-600 dark:text-slate-300">
              {evaluation?.langsmith_tracing
                ? `Active for project "${evaluation.langsmith_project}". All LLM calls and DeepEval evaluators log traces automatically.`
                : "Configurable via LANGCHAIN_TRACING_V2=true and LANGCHAIN_API_KEY."}
            </span>
          </div>
        </div>

        <a
          href="https://smith.langchain.com"
          target="_blank"
          rel="noopener noreferrer"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl bg-white dark:bg-slate-900 border border-indigo-200 dark:border-indigo-800 text-indigo-600 dark:text-indigo-400 font-semibold hover:shadow-sm transition-all shrink-0"
        >
          <span>Open LangSmith</span>
          <ExternalLink className="w-3.5 h-3.5" />
        </a>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-start gap-3">
          <AlertCircle className="w-5 h-5 shrink-0 text-rose-500" />
          <div>
            <p className="font-semibold text-sm">Evaluation Execution Failed</p>
            <p className="mt-1 leading-relaxed">{error}</p>
          </div>
        </div>
      )}

      {/* Loading Shimmer State */}
      {loading && (
        <div className="p-10 text-center rounded-3xl glass-panel border border-slate-200/80 dark:border-slate-800/80 space-y-4">
          <div className="w-12 h-12 border-3 border-purple-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <div>
            <h4 className="text-sm font-bold text-slate-800 dark:text-slate-200">
              Executing Graph RAG Pipeline & Scoring with DeepEval
            </h4>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 max-w-md mx-auto">
              Running predictions, querying Neo4j facts, and evaluating Faithfulness, Answer Relevancy, and Contextual Precision. Traces are streaming to LangSmith.
            </p>
          </div>
        </div>
      )}

      {/* Score Cards Grid */}
      {scores && !loading && (
        <div className="grid grid-cols-2 lg:grid-cols-5 gap-3.5">
          {/* Composite Score Card */}
          <div className="col-span-2 lg:col-span-1 p-4 rounded-2xl glass-panel border border-purple-300/60 dark:border-purple-800/60 bg-gradient-to-br from-purple-500/10 to-pink-500/10 shadow-sm flex flex-col justify-between">
            <div>
              <span className="text-[10px] uppercase font-bold text-purple-600 dark:text-purple-400 tracking-wider">
                Overall RAG Score
              </span>
              <div className="mt-1 flex items-baseline gap-1">
                <span className="text-3xl font-extrabold text-slate-900 dark:text-white">
                  {(scores.rag_score * 100).toFixed(1)}%
                </span>
              </div>
            </div>
            <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-2">
              Mean composite pipeline score
            </p>
          </div>

          {/* Faithfulness */}
          <div className="p-4 rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                  Faithfulness
                </span>
                <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
              </div>
              <div className="mt-1 text-2xl font-bold text-slate-800 dark:text-slate-100">
                {(scores.faithfulness * 100).toFixed(1)}%
              </div>
            </div>
            <p className="text-[10px] text-slate-500 dark:text-slate-400 mt-2">
              No hallucinations (grounded in graph)
            </p>
          </div>

          {/* Answer Relevancy */}
          <div className="p-4 rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                  Answer Relevancy
                </span>
                <Target className="w-3.5 h-3.5 text-indigo-500" />
              </div>
              <div className="mt-1 text-2xl font-bold text-slate-800 dark:text-slate-100">
                {(scores.answer_relevancy * 100).toFixed(1)}%
              </div>
            </div>
            <p className="text-[10px] text-slate-500 dark:text-slate-400 mt-2">
              Answers the user query directly
            </p>
          </div>

          {/* Context Precision */}
          <div className="p-4 rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                  Context Precision
                </span>
                <Layers className="w-3.5 h-3.5 text-cyan-500" />
              </div>
              <div className="mt-1 text-2xl font-bold text-slate-800 dark:text-slate-100">
                {(scores.context_precision * 100).toFixed(1)}%
              </div>
            </div>
            <p className="text-[10px] text-slate-500 dark:text-slate-400 mt-2">
              Signal-to-noise ratio in facts
            </p>
          </div>

          {/* Context Recall */}
          <div className="p-4 rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 shadow-sm flex flex-col justify-between">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                  Context Recall
                </span>
                <FileCheck className="w-3.5 h-3.5 text-pink-500" />
              </div>
              <div className="mt-1 text-2xl font-bold text-slate-800 dark:text-slate-100">
                {(scores.context_recall * 100).toFixed(1)}%
              </div>
            </div>
            <p className="text-[10px] text-slate-500 dark:text-slate-400 mt-2">
              Ground truth fact coverage
            </p>
          </div>
        </div>
      )}

      {/* Per-sample Details Breakdown */}
      {evaluation?.samples && !loading && (
        <div className="space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-800 dark:text-slate-100 flex items-center gap-2">
              <ListOrdered className="w-4 h-4 text-purple-500" />
              <span>Sample-by-Sample Diagnostic Breakdown</span>
            </h3>
            <span className="text-[11px] text-slate-400 flex items-center gap-1">
              <Clock className="w-3 h-3" />
              <span>Evaluated {evaluation.duration_seconds}s ago</span>
            </span>
          </div>

          <div className="space-y-3">
            {evaluation.samples.map((s) => (
              <div
                key={s.index}
                className="p-4 rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 shadow-sm space-y-3 hover:border-purple-400 dark:hover:border-purple-600/50 transition-colors"
              >
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="w-6 h-6 rounded-lg bg-purple-500/10 text-purple-600 dark:text-purple-400 text-xs font-bold flex items-center justify-center shrink-0">
                      #{s.index}
                    </span>
                    <h4 className="text-xs font-bold text-slate-800 dark:text-slate-100">
                      {s.question}
                    </h4>
                  </div>

                  {/* Score Badges */}
                  <div className="flex items-center gap-1.5 flex-wrap">
                    <span className={`px-2 py-0.5 rounded-lg text-[10px] font-mono border font-semibold ${getScoreBadgeColor(s.faithfulness)}`}>
                      Faithful: {(s.faithfulness * 100).toFixed(0)}%
                    </span>
                    <span className={`px-2 py-0.5 rounded-lg text-[10px] font-mono border font-semibold ${getScoreBadgeColor(s.answer_relevancy)}`}>
                      Relevancy: {(s.answer_relevancy * 100).toFixed(0)}%
                    </span>
                    <span className={`px-2 py-0.5 rounded-lg text-[10px] font-mono border font-semibold ${getScoreBadgeColor(s.context_precision)}`}>
                      Precision: {(s.context_precision * 100).toFixed(0)}%
                    </span>
                    <span className={`px-2 py-0.5 rounded-lg text-[10px] font-mono border font-semibold ${getScoreBadgeColor(s.context_recall)}`}>
                      Recall: {(s.context_recall * 100).toFixed(0)}%
                    </span>
                  </div>
                </div>

                {/* Answer and Ground Truth Comparison */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs">
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/60 dark:border-slate-800/60">
                    <span className="text-[10px] font-bold uppercase text-slate-400 block mb-1">
                      Generated Graph RAG Answer
                    </span>
                    <p className="text-slate-700 dark:text-slate-200 leading-relaxed">
                      {s.answer}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-900/60 border border-slate-200/60 dark:border-slate-800/60">
                    <span className="text-[10px] font-bold uppercase text-slate-400 block mb-1">
                      Ground Truth Reference
                    </span>
                    <p className="text-slate-700 dark:text-slate-200 leading-relaxed">
                      {s.ground_truth}
                    </p>
                  </div>
                </div>

                {/* DeepEval Diagnostic Rationale */}
                {s.reason && (
                  <div className="p-2.5 rounded-xl bg-purple-500/5 dark:bg-purple-900/10 border border-purple-500/20 text-[11px] text-slate-600 dark:text-slate-300">
                    <span className="font-semibold text-purple-600 dark:text-purple-400 mr-1.5">DeepEval Diagnostic:</span>
                    {s.reason}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* No evaluation yet empty state */}
      {!evaluation && !loading && (
        <div className="p-10 text-center rounded-3xl glass-panel border border-slate-200/80 dark:border-slate-800/80 space-y-3">
          <Sparkles className="w-10 h-10 text-purple-400 mx-auto" />
          <h4 className="text-base font-bold text-slate-800 dark:text-slate-200">
            No Evaluation Run Yet
          </h4>
          <p className="text-xs text-slate-500 dark:text-slate-400 max-w-md mx-auto">
            Click the "Run DeepEval Evaluation" button above to evaluate your Graph RAG pipeline across {benchmarkCases.length || 4} benchmark questions.
          </p>
        </div>
      )}
    </div>
  );
}
