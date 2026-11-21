"use client";

import React from "react";
import { HealthResponse } from "@/types";
import {
  X,
  Database,
  Cpu,
  CheckCircle2,
  XCircle,
  RefreshCw,
  Server,
  Key,
  Activity,
  Layers,
  GitBranch,
  Zap,
} from "lucide-react";

interface StatusModalProps {
  isOpen: boolean;
  onClose: () => void;
  health: HealthResponse | null;
  loading: boolean;
  onRefresh: () => void;
  error?: string | null;
}

export function StatusModal({
  isOpen,
  onClose,
  health,
  loading,
  onRefresh,
  error,
}: StatusModalProps) {
  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fade-in">
      <div
        className="relative w-full max-w-lg rounded-2xl glass-panel p-6 shadow-2xl border border-slate-200 dark:border-slate-800 text-slate-800 dark:text-slate-100 transition-all duration-300"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Header */}
        <div className="flex items-center justify-between pb-4 border-b border-slate-200/80 dark:border-slate-800/80">
          <div className="flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-tr from-indigo-500 to-purple-600 flex items-center justify-center text-white">
              <Server className="w-4 h-4" />
            </div>
            <div>
              <h3 className="font-semibold text-base">Backend & Multi-LLM Status</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Live health check, failover routing & telemetry
              </p>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-1.5 rounded-lg hover:bg-slate-200/50 dark:hover:bg-slate-800/50 text-slate-500 transition-colors"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Content */}
        <div className="py-4 space-y-3 max-h-[70vh] overflow-y-auto">
          {error ? (
            <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-600 dark:text-rose-400 text-xs flex items-start gap-2.5">
              <XCircle className="w-4 h-4 mt-0.5 shrink-0" />
              <div>
                <p className="font-semibold">Backend Unreachable</p>
                <p className="mt-0.5">{error}</p>
                <p className="mt-1 text-slate-500 dark:text-slate-400">
                  Ensure the FastAPI backend is running via{" "}
                  <code className="px-1.5 py-0.5 rounded bg-slate-200 dark:bg-slate-800 font-mono text-[11px]">
                    uvicorn main:app --reload
                  </code>
                </p>
              </div>
            </div>
          ) : (
            <>
              {/* Neo4j Status Card */}
              <div className="p-3 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-indigo-500/10 text-indigo-600 dark:text-indigo-400">
                    <Database className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold">Neo4j Database</h4>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400 truncate max-w-[220px]">
                      {health?.neo4j_uri || "URI not set"}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  {health?.neo4j_connected ? (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                      <CheckCircle2 className="w-3 h-3" /> Connected
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                      <XCircle className="w-3 h-3" /> Disconnected
                    </span>
                  )}
                </div>
              </div>

              {/* Jev System One Decision Engine Card */}
              <div className="p-3 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-cyan-500/10 text-cyan-600 dark:text-cyan-400">
                    <Zap className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold">Jev Decision Engine (System One)</h4>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      Deterministic Fast-Path • 0 Tokens • {health?.typesafe_configured ? "TypeSafe API Cloud" : "Local Engine"}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  {health?.jev_enabled ? (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 border border-cyan-500/20">
                      <CheckCircle2 className="w-3 h-3" /> Active
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-slate-500/10 text-slate-600 dark:text-slate-400 border border-slate-500/20">
                      Disabled
                    </span>
                  )}
                </div>
              </div>

              {/* OpenAI Status Card */}
              <div className="p-3 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-emerald-500/10 text-emerald-600 dark:text-emerald-400">
                    <Cpu className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold">OpenAI Provider</h4>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      Model: {health?.openai_model || "gpt-4.1-mini"}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  {health?.openai_configured ? (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                      <CheckCircle2 className="w-3 h-3" /> Ready
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-amber-500/10 text-amber-600 dark:text-amber-400 border border-amber-500/20">
                      <Key className="w-3 h-3" /> Key Missing
                    </span>
                  )}
                </div>
              </div>

              {/* Groq Status Card */}
              <div className="p-3 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-amber-500/10 text-amber-600 dark:text-amber-400">
                    <Zap className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold">Groq Provider</h4>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      Model: {health?.groq_model || "qwen/qwen3.8-27b"}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  {health?.groq_configured ? (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                      <CheckCircle2 className="w-3 h-3" /> Ready
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-slate-500/10 text-slate-600 dark:text-slate-400 border border-slate-500/20">
                      <Key className="w-3 h-3" /> Not Configured
                    </span>
                  )}
                </div>
              </div>

              {/* Multi-LLM Failover Routing Card */}
              <div className="p-3 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-purple-500/10 text-purple-600 dark:text-purple-400">
                    <GitBranch className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold">LLM Failover Orchestration</h4>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      Primary: <span className="font-semibold text-purple-600 dark:text-purple-400">{health?.primary_provider || "openai"}</span> • Failover: {health?.fallback_enabled ? "Enabled" : "Disabled"}
                    </p>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-purple-500/10 text-purple-600 dark:text-purple-400 border border-purple-500/20">
                  <CheckCircle2 className="w-3 h-3" /> LangGraph
                </span>
              </div>

              {/* LangSmith Observability Card */}
              <div className="p-3 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-pink-500/10 text-pink-600 dark:text-pink-400">
                    <Activity className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold">LangSmith Observability</h4>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      Project: {health?.langsmith_project || "graph-rag-system"}
                    </p>
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  {health?.langsmith_tracing ? (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                      <CheckCircle2 className="w-3 h-3" /> Active Tracing
                    </span>
                  ) : (
                    <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-slate-500/10 text-slate-600 dark:text-slate-400 border border-slate-500/20">
                      Disabled
                    </span>
                  )}
                </div>
              </div>

              {/* DeepEval Evaluation Card */}
              <div className="p-3 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/50 dark:bg-slate-900/50 flex items-center justify-between">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-lg bg-teal-500/10 text-teal-600 dark:text-teal-400">
                    <Layers className="w-4 h-4" />
                  </div>
                  <div>
                    <h4 className="text-xs font-semibold">DeepEval Evaluator</h4>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      Faithfulness, Relevancy, Contextual Precision, Recall
                    </p>
                  </div>
                </div>
                <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-[11px] font-medium bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20">
                  <CheckCircle2 className="w-3 h-3" /> Ready
                </span>
              </div>

              {/* Missing configurations warning */}
              {health?.missing_configurations && health.missing_configurations.length > 0 && (
                <div className="p-3 rounded-xl bg-amber-500/10 border border-amber-500/20 text-xs text-amber-700 dark:text-amber-300">
                  <span className="font-semibold">Missing from .env:</span>{" "}
                  {health.missing_configurations.join(", ")}
                </div>
              )}
            </>
          )}
        </div>

        {/* Footer */}
        <div className="flex items-center justify-between pt-3 border-t border-slate-200/80 dark:border-slate-800/80">
          <button
            onClick={onRefresh}
            disabled={loading}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 dark:border-slate-700 text-xs font-medium hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors disabled:opacity-50"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin" : ""}`} />
            <span>Recheck Services</span>
          </button>
          <button
            onClick={onClose}
            className="px-4 py-1.5 rounded-lg bg-indigo-600 text-white text-xs font-medium hover:bg-indigo-700 shadow transition-colors"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
