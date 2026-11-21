"use client";

import React, { useState, useEffect, useCallback } from "react";
import { Navbar } from "@/components/navbar";
import { Hero } from "@/components/hero";
import { AskSection } from "@/components/ask-section";
import { FactsExplorer } from "@/components/facts-explorer";
import { EvaluationSection } from "@/components/evaluation-section";
import { StatusModal } from "@/components/status-modal";
import { api } from "@/services/api";
import {
  HealthResponse,
  FactsResponse,
  AskResponse,
  EvaluationResponse,
  BenchmarkCase,
} from "@/types";
import {
  MessageSquareText,
  Network,
  Activity,
  Share2,
  Sparkles,
  ExternalLink,
  ShieldCheck,
} from "lucide-react";

export default function Home() {
  const [activeTab, setActiveTab] = useState<"ask" | "facts" | "eval">("ask");

  // Health check state
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(true);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [statusModalOpen, setStatusModalOpen] = useState(false);

  // Facts explorer state
  const [factsData, setFactsData] = useState<FactsResponse | null>(null);
  const [factsLoading, setFactsLoading] = useState(false);
  const [factsError, setFactsError] = useState<string | null>(null);

  // DeepEval evaluation state
  const [evaluation, setEvaluation] = useState<EvaluationResponse | null>(null);
  const [evalLoading, setEvalLoading] = useState(false);
  const [benchmarkCases, setBenchmarkCases] = useState<BenchmarkCase[]>([]);

  // Check backend health
  const fetchHealth = useCallback(async () => {
    setHealthLoading(true);
    setHealthError(null);
    try {
      const data = await api.checkHealth();
      setHealth(data);
    } catch (err: any) {
      setHealth(null);
      setHealthError(err.message || "Failed to connect to backend");
    } finally {
      setHealthLoading(false);
    }
  }, []);

  // Fetch facts from Neo4j
  const fetchFacts = useCallback(async () => {
    setFactsLoading(true);
    setFactsError(null);
    try {
      const data = await api.getFacts(200);
      setFactsData(data);
    } catch (err: any) {
      setFactsError(err.message || "Failed to fetch facts from Neo4j");
    } finally {
      setFactsLoading(false);
    }
  }, []);

  // Fetch latest evaluation & benchmark questions
  const fetchEvaluation = useCallback(async () => {
    try {
      const [latest, benchmarks] = await Promise.all([
        api.getLatestEvaluation(),
        api.getBenchmark(),
      ]);
      if (latest) setEvaluation(latest);
      if (benchmarks) setBenchmarkCases(benchmarks);
    } catch (err) {
      // Non-blocking
    }
  }, []);

  // Initial load
  useEffect(() => {
    fetchHealth();
    fetchFacts();
    fetchEvaluation();
  }, [fetchHealth, fetchFacts, fetchEvaluation]);

  // Handle Ask Question
  const handleAskQuestion = async (
    question: string,
    limit: number,
    provider?: string
  ): Promise<AskResponse> => {
    return await api.askQuestion({ question, limit, provider });
  };

  // Handle Run Evaluation
  const handleRunEvaluation = async () => {
    setEvalLoading(true);
    try {
      const result = await api.runEvaluation(200);
      setEvaluation(result);
    } finally {
      setEvalLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col justify-between">
      {/* Navigation Bar */}
      <Navbar
        health={health}
        healthLoading={healthLoading}
        onRefreshHealth={fetchHealth}
        onOpenStatusModal={() => setStatusModalOpen(true)}
      />

      {/* Main Content Area */}
      <main className="flex-1 pb-16">
        {/* Hero Banner */}
        <Hero onExploreFacts={() => setActiveTab("facts")} />

        {/* Tab Selection */}
        <div className="max-w-xl mx-auto px-4 mb-8">
          <div className="p-1 rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 flex gap-1 shadow-sm">
            <button
              onClick={() => setActiveTab("ask")}
              className={`flex-1 flex items-center justify-center gap-1.5 sm:gap-2 py-2.5 rounded-xl text-xs font-semibold transition-all duration-300 ${
                activeTab === "ask"
                  ? "bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 text-white shadow-md shadow-purple-500/20"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100/50 dark:hover:bg-slate-800/50"
              }`}
            >
              <MessageSquareText className="w-4 h-4" />
              <span>Ask AI Assistant</span>
            </button>

            <button
              onClick={() => setActiveTab("facts")}
              className={`flex-1 flex items-center justify-center gap-1.5 sm:gap-2 py-2.5 rounded-xl text-xs font-semibold transition-all duration-300 ${
                activeTab === "facts"
                  ? "bg-gradient-to-r from-cyan-600 via-indigo-600 to-purple-600 text-white shadow-md shadow-cyan-500/20"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100/50 dark:hover:bg-slate-800/50"
              }`}
            >
              <Network className="w-4 h-4" />
              <span>Graph Facts</span>
              {factsData?.count !== undefined && (
                <span
                  className={`text-[10px] px-1.5 py-0.2 rounded-full font-mono ${
                    activeTab === "facts"
                      ? "bg-white/20 text-white"
                      : "bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300"
                  }`}
                >
                  {factsData.count}
                </span>
              )}
            </button>

            <button
              onClick={() => setActiveTab("eval")}
              className={`flex-1 flex items-center justify-center gap-1.5 sm:gap-2 py-2.5 rounded-xl text-xs font-semibold transition-all duration-300 ${
                activeTab === "eval"
                  ? "bg-gradient-to-r from-purple-600 via-pink-600 to-amber-500 text-white shadow-md shadow-pink-500/20"
                  : "text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-slate-100 hover:bg-slate-100/50 dark:hover:bg-slate-800/50"
              }`}
            >
              <Activity className="w-4 h-4" />
              <span>DeepEval</span>
              {evaluation?.overall_scores?.rag_score !== undefined && (
                <span
                  className={`text-[10px] px-1.5 py-0.2 rounded-full font-mono ${
                    activeTab === "eval"
                      ? "bg-white/20 text-white"
                      : "bg-purple-100 dark:bg-purple-900/50 text-purple-700 dark:text-purple-300"
                  }`}
                >
                  {(evaluation.overall_scores.rag_score * 100).toFixed(0)}%
                </span>
              )}
            </button>
          </div>
        </div>

        {/* Active Tab View */}
        {activeTab === "ask" ? (
          <AskSection onAsk={handleAskQuestion} />
        ) : activeTab === "facts" ? (
          <FactsExplorer
            factsData={factsData}
            loading={factsLoading}
            error={factsError}
            onRefresh={fetchFacts}
          />
        ) : (
          <EvaluationSection
            evaluation={evaluation}
            loading={evalLoading}
            onRunEvaluation={handleRunEvaluation}
            benchmarkCases={benchmarkCases}
          />
        )}
      </main>

      {/* Backend Diagnostics Modal */}
      <StatusModal
        isOpen={statusModalOpen}
        onClose={() => setStatusModalOpen(false)}
        health={health}
        loading={healthLoading}
        onRefresh={fetchHealth}
        error={healthError}
      />

      {/* Global Footer */}
      <footer className="w-full border-t border-slate-200/60 dark:border-slate-800/60 py-6 px-4 bg-white/40 dark:bg-slate-950/40 backdrop-blur-md">
        <div className="max-w-7xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500 dark:text-slate-400">
          <div className="flex items-center gap-2">
            <span className="font-semibold text-slate-700 dark:text-slate-200">
              Graph RAG Platform
            </span>
            <span>•</span>
            <span>Neo4j + LangSmith Tracing + DeepEval Evaluation</span>
          </div>

          <div className="flex items-center gap-4">
            <a
              href="https://smith.langchain.com"
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-purple-600 dark:hover:text-purple-400 flex items-center gap-1 transition-colors"
            >
              <span>LangSmith</span>
              <ExternalLink className="w-3 h-3" />
            </a>
            <a
              href="http://127.0.0.1:8000/docs"
              target="_blank"
              rel="noopener noreferrer"
              className="hover:text-indigo-600 dark:hover:text-indigo-400 flex items-center gap-1 transition-colors"
            >
              <span>Swagger UI</span>
              <ExternalLink className="w-3 h-3" />
            </a>
            <button
              onClick={() => setStatusModalOpen(true)}
              className="hover:text-indigo-600 dark:hover:text-indigo-400 flex items-center gap-1 transition-colors"
            >
              <ShieldCheck className="w-3.5 h-3.5" />
              <span>Service Diagnostics</span>
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}
