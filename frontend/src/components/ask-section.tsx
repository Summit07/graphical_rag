"use client";

import React, { useState } from "react";
import { AskResponse } from "@/types";
import {
  Send,
  Sparkles,
  Bot,
  Copy,
  Check,
  ChevronDown,
  ChevronUp,
  Share2,
  AlertCircle,
  Lightbulb,
  SlidersHorizontal,
  GitBranch,
  Zap,
  Cpu,
  Layers,
  Gauge,
  ShieldCheck,
  Flame,
} from "lucide-react";

interface AskSectionProps {
  onAsk: (question: string, limit: number, provider?: string) => Promise<AskResponse>;
}

const SAMPLE_QUESTIONS = [
  "Who sells the phone case related to iPhone 16?",
  "Which accessories are compatible with iPhone 16?",
  "Who purchased iPhone 16?",
  "Which brand makes iPhone 16?",
];

export function AskSection({ onAsk }: AskSectionProps) {
  const [question, setQuestion] = useState("");
  const [limit, setLimit] = useState(200);
  const [preferredProvider, setPreferredProvider] = useState<string>("auto");
  const [showAdvanced, setShowAdvanced] = useState(false);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState<AskResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [showFacts, setShowFacts] = useState(true);

  const handleSubmit = async (e?: React.FormEvent) => {
    if (e) e.preventDefault();
    const trimmed = question.trim();
    if (!trimmed || loading) return;

    setLoading(true);
    setError(null);
    try {
      const providerParam = preferredProvider === "auto" ? undefined : preferredProvider;
      const data = await onAsk(trimmed, limit, providerParam);
      setResult(data);
    } catch (err: any) {
      setError(err.message || "An unexpected error occurred while asking.");
    } finally {
      setLoading(false);
    }
  };

  const handleCopy = () => {
    if (!result?.answer) return;
    navigator.clipboard.writeText(result.answer);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  const handleSelectSample = (sample: string) => {
    setQuestion(sample);
  };

  return (
    <div className="w-full max-w-4xl mx-auto px-4 space-y-6">
      {/* Main Query Card */}
      <div className="relative group">
        {/* Glowing gradient background border effect */}
        <div className="absolute -inset-0.5 rounded-3xl bg-gradient-to-r from-indigo-500 via-purple-500 to-pink-500 opacity-30 dark:opacity-40 group-hover:opacity-70 blur-xl transition-all duration-500 -z-10" />

        <div className="relative glass-panel rounded-3xl p-5 sm:p-7 shadow-xl border border-white/60 dark:border-slate-800/80">
          <form onSubmit={handleSubmit} className="space-y-4">
            {/* Input and Ask Button */}
            <div className="relative flex flex-col sm:flex-row gap-3">
              <div className="relative flex-1">
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask a question based on Neo4j knowledge graph..."
                  className="w-full px-4 py-3.5 pl-11 rounded-2xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/80 text-sm focus:outline-none focus:ring-2 focus:ring-purple-500/50 dark:focus:ring-purple-400/50 shadow-inner transition-all text-slate-800 dark:text-slate-100 placeholder:text-slate-400"
                />
                <Sparkles className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-purple-500 dark:text-purple-400" />
              </div>

              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setShowAdvanced(!showAdvanced)}
                  className={`p-3.5 rounded-2xl border transition-colors ${
                    showAdvanced
                      ? "bg-purple-500/10 border-purple-500 text-purple-600 dark:text-purple-400"
                      : "border-slate-200 dark:border-slate-800 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800"
                  }`}
                  title="Toggle Graph Retrieval & LLM Settings"
                >
                  <SlidersHorizontal className="w-4 h-4" />
                </button>

                <button
                  type="submit"
                  disabled={loading || !question.trim()}
                  className="flex-1 sm:flex-initial flex items-center justify-center gap-2 px-6 py-3.5 rounded-2xl font-semibold text-sm text-white bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-600 hover:from-indigo-500 hover:via-purple-500 hover:to-pink-500 disabled:opacity-50 disabled:cursor-not-allowed shadow-md shadow-purple-500/25 transition-all duration-300 hover:scale-[1.02] active:scale-[0.98]"
                >
                  {loading ? (
                    <>
                      <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                      <span>Generating...</span>
                    </>
                  ) : (
                    <>
                      <span>Get Answer</span>
                      <Send className="w-4 h-4" />
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Advanced Settings Drawer */}
            {showAdvanced && (
              <div className="p-4 rounded-2xl bg-slate-50/80 dark:bg-slate-900/80 border border-slate-200/80 dark:border-slate-800/80 space-y-4 text-xs animate-fade-in">
                {/* Graph Limit */}
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <span className="font-semibold text-slate-700 dark:text-slate-200">
                      Graph Context Limit:
                    </span>
                    <span className="text-slate-500 dark:text-slate-400 ml-1.5">
                      Max facts retrieved from Neo4j (LIMIT {limit})
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <input
                      type="range"
                      min={20}
                      max={500}
                      step={10}
                      value={limit}
                      onChange={(e) => setLimit(Number(e.target.value))}
                      className="w-32 accent-purple-600 cursor-pointer"
                    />
                    <span className="font-mono font-bold px-2 py-1 rounded bg-slate-200 dark:bg-slate-800 text-slate-800 dark:text-slate-200">
                      {limit}
                    </span>
                  </div>
                </div>

                {/* LLM Provider Selection */}
                <div className="flex flex-wrap items-center justify-between gap-4 pt-3 border-t border-slate-200/60 dark:border-slate-800/60">
                  <div>
                    <span className="font-semibold text-slate-700 dark:text-slate-200">
                      LLM Provider & Failover:
                    </span>
                    <span className="text-slate-500 dark:text-slate-400 ml-1.5">
                      Auto-fallback will switch if primary hits quota / token limit
                    </span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => setPreferredProvider("auto")}
                      className={`px-2.5 py-1 rounded-lg font-medium transition-all ${
                        preferredProvider === "auto"
                          ? "bg-purple-600 text-white shadow-sm"
                          : "bg-slate-200/70 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300 hover:bg-slate-300 dark:hover:bg-slate-700"
                      }`}
                    >
                      ⚡ Auto Failover (Groq ➔ OpenAI)
                    </button>
                    <button
                      type="button"
                      onClick={() => setPreferredProvider("groq")}
                      className={`px-2.5 py-1 rounded-lg font-medium transition-all ${
                        preferredProvider === "groq"
                          ? "bg-amber-600 text-white shadow-sm"
                          : "bg-slate-200/70 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300 hover:bg-slate-300 dark:hover:bg-slate-700"
                      }`}
                    >
                      Groq Primary
                    </button>
                    <button
                      type="button"
                      onClick={() => setPreferredProvider("openai")}
                      className={`px-2.5 py-1 rounded-lg font-medium transition-all ${
                        preferredProvider === "openai"
                          ? "bg-emerald-600 text-white shadow-sm"
                          : "bg-slate-200/70 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300 hover:bg-slate-300 dark:hover:bg-slate-700"
                      }`}
                    >
                      OpenAI Secondary
                    </button>
                  </div>
                </div>
              </div>
            )}

            {/* Clickable Sample Questions */}
            <div className="pt-2">
              <div className="flex items-center gap-1.5 text-xs text-slate-500 dark:text-slate-400 mb-2">
                <Lightbulb className="w-3.5 h-3.5 text-amber-500" />
                <span>Try asking:</span>
              </div>
              <div className="flex flex-wrap gap-2">
                {SAMPLE_QUESTIONS.map((sample, idx) => (
                  <button
                    key={idx}
                    type="button"
                    onClick={() => handleSelectSample(sample)}
                    className="text-xs px-3 py-1.5 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-white/60 dark:bg-slate-900/60 hover:bg-gradient-to-r hover:from-indigo-50 hover:to-purple-50 dark:hover:from-indigo-950/40 dark:hover:to-purple-950/40 text-slate-700 dark:text-slate-300 hover:border-purple-300 dark:hover:border-purple-600/50 transition-all text-left"
                  >
                    {sample}
                  </button>
                ))}
              </div>
            </div>
          </form>
        </div>
      </div>

      {/* Error Banner */}
      {error && (
        <div className="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-start gap-3 shadow-sm animate-fade-in">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5 text-rose-500" />
          <div className="flex-1">
            <p className="font-semibold text-sm">Failed to generate response</p>
            <p className="mt-1 leading-relaxed">{error}</p>
          </div>
        </div>
      )}

      {/* Answer Result Display */}
      {result && (
        <div className="space-y-4 animate-fade-in">
          {/* Jev Deterministic Fast-Path Banner */}
          {result.deterministic ? (
            <div className="p-4 rounded-2xl bg-gradient-to-r from-cyan-500/15 via-teal-500/15 to-emerald-500/15 border border-cyan-500/30 text-cyan-900 dark:text-cyan-100 text-xs flex items-start gap-3 shadow-md animate-fade-in">
              <Zap className="w-5 h-5 shrink-0 mt-0.5 text-cyan-500 animate-pulse" />
              <div className="flex-1 space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <p className="font-bold text-sm text-cyan-800 dark:text-cyan-200">
                    ⚡ Jev System One: Deterministic Fast-Path
                  </p>
                  <span className="px-2 py-0.5 rounded-full bg-cyan-500/20 text-cyan-700 dark:text-cyan-300 font-mono text-[10px] font-bold border border-cyan-500/30">
                    0 TOKENS • &lt;10ms
                  </span>
                  {result.jev_confidence !== undefined && result.jev_confidence !== null && (
                    <span className="px-2 py-0.5 rounded-full bg-emerald-500/20 text-emerald-700 dark:text-emerald-300 font-mono text-[10px] font-semibold border border-emerald-500/30">
                      Confidence: {Math.round(result.jev_confidence * 100)}%
                    </span>
                  )}
                </div>
                <p className="leading-relaxed text-slate-600 dark:text-slate-300">
                  This direct factual question was resolved <span className="font-semibold text-cyan-600 dark:text-cyan-300">deterministically</span> from the Neo4j knowledge graph using Jev decision classification. The heavy LLM pipeline was bypassed entirely, saving 100% of tokens and response latency.
                </p>
                <div className="flex flex-wrap gap-3 pt-1 text-[11px] font-mono text-cyan-800 dark:text-cyan-300">
                  <span>Tokens Spent: <strong className="text-emerald-600 dark:text-emerald-400">0 tokens ($0.00)</strong></span>
                  <span>•</span>
                  <span>Decision: <strong>{result.jev_decision || "deterministic"}</strong></span>
                  <span>•</span>
                  <span>Mode: <strong>Zero-Shot Typed Fact Extraction</strong></span>
                </div>
              </div>
            </div>
          ) : result.fallback_triggered ? (
            /* Failover Alert Banner if Triggered */
            <div className="p-4 rounded-2xl bg-gradient-to-r from-amber-500/15 via-orange-500/10 to-amber-500/15 border border-amber-500/30 text-amber-800 dark:text-amber-200 text-xs flex items-start gap-3 shadow-md animate-fade-in">
              <Zap className="w-5 h-5 shrink-0 mt-0.5 text-amber-500 animate-pulse" />
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <p className="font-bold text-sm">Automated LLM Failover Activated</p>
                  <span className="px-2 py-0.5 rounded-full bg-amber-500/20 text-amber-700 dark:text-amber-300 font-mono text-[10px] font-semibold border border-amber-500/30">
                    High Availability
                  </span>
                </div>
                <p className="mt-1 leading-relaxed">
                  The primary LLM was unavailable or encountered an error / token limit. The system automatically
                  failed over to <span className="font-bold underline">{result.llm_provider.toUpperCase()}</span> ({result.model_used})
                  to ensure uninterrupted service.
                </p>
                {result.fallback_reason && (
                  <p className="mt-1 text-[11px] font-mono text-amber-700 dark:text-amber-400 bg-amber-500/10 p-2 rounded-lg border border-amber-500/20">
                    Root cause: {result.fallback_reason}
                  </p>
                )}
              </div>
            </div>
          ) : null}

          {/* Answer Card */}
          <div className="relative group">
            <div className={`absolute -inset-0.5 rounded-3xl ${
              result.deterministic
                ? "bg-gradient-to-r from-cyan-500 via-teal-500 to-emerald-500 opacity-30 dark:opacity-40"
                : "bg-gradient-to-r from-emerald-500 via-teal-500 to-indigo-500 opacity-20 dark:opacity-30"
            } blur-lg transition-opacity duration-300 -z-10`} />

            <div className="relative glass-panel rounded-3xl p-6 sm:p-7 shadow-xl border border-slate-200/80 dark:border-slate-800/80 space-y-4">
              <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pb-3 border-b border-slate-200/70 dark:border-slate-800/70">
                <div className="flex items-center gap-2.5">
                  <div className={`w-8 h-8 rounded-xl flex items-center justify-center text-white shadow-sm ${
                    result.deterministic
                      ? "bg-gradient-to-tr from-cyan-500 to-teal-600"
                      : "bg-gradient-to-tr from-indigo-500 to-purple-600"
                  }`}>
                    {result.deterministic ? <Zap className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
                  </div>
                  <div>
                    <h3 className="font-bold text-sm text-slate-800 dark:text-slate-100 flex items-center gap-2">
                      <span>{result.deterministic ? "Deterministic Graph Answer" : "AI Generated Answer"}</span>
                      {/* Provider Badge */}
                      <span
                        className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border ${
                          result.deterministic
                            ? "bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border-cyan-500/30"
                            : result.llm_provider.toLowerCase() === "groq"
                            ? "bg-amber-500/10 text-amber-700 dark:text-amber-300 border-amber-500/30"
                            : "bg-emerald-500/10 text-emerald-700 dark:text-emerald-300 border-emerald-500/30"
                        }`}
                      >
                        {result.deterministic ? <Zap className="w-3 h-3 text-cyan-500" /> : <Cpu className="w-3 h-3" />}
                        <span>
                          {result.deterministic
                            ? `JEV: ${result.model_used} (0 tokens)`
                            : `${result.llm_provider.toUpperCase()}: ${result.model_used}`}
                        </span>
                      </span>
                    </h3>
                    <p className="text-[11px] text-slate-500 dark:text-slate-400">
                      Grounded strictly in Neo4j facts ({result.facts_count} relationships analyzed)
                      {result.deterministic && " • Sub-millisecond deterministic resolution"}
                    </p>
                  </div>
                </div>

                <button
                  onClick={handleCopy}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors"
                >
                  {copied ? (
                    <>
                      <Check className="w-3.5 h-3.5 text-emerald-500" />
                      <span className="text-emerald-500 font-semibold">Copied!</span>
                    </>
                  ) : (
                    <>
                      <Copy className="w-3.5 h-3.5" />
                      <span>Copy</span>
                    </>
                  )}
                </button>
              </div>

              {/* Answer Text */}
              <div className={`text-slate-800 dark:text-slate-100 text-base leading-relaxed font-normal p-4 rounded-2xl border ${
                result.deterministic
                  ? "bg-gradient-to-r from-cyan-500/10 via-teal-500/5 to-transparent border-cyan-500/20"
                  : "bg-gradient-to-r from-purple-500/5 to-indigo-500/5 border-purple-500/10"
              }`}>
                {result.answer}
              </div>

              {/* LangGraph Orchestration Trail */}
              {result.workflow_steps && result.workflow_steps.length > 0 && (
                <div className="p-3 rounded-xl bg-slate-50/80 dark:bg-slate-900/60 border border-slate-200/60 dark:border-slate-800/60 flex items-center gap-2 flex-wrap text-xs">
                  <div className="flex items-center gap-1.5 text-purple-600 dark:text-purple-400 font-semibold shrink-0">
                    <GitBranch className="w-3.5 h-3.5" />
                    <span>LangGraph Workflow:</span>
                  </div>
                  <div className="flex items-center gap-1.5 flex-wrap">
                    {result.workflow_steps.map((step, idx) => (
                      <React.Fragment key={idx}>
                        <span
                          className={`px-2 py-0.5 rounded-lg font-mono text-[11px] font-semibold border ${
                            step.includes("jev")
                              ? "bg-cyan-500/15 text-cyan-700 dark:text-cyan-300 border-cyan-500/30 font-bold"
                              : step.includes("fallback")
                              ? "bg-amber-500/15 text-amber-700 dark:text-amber-300 border-amber-500/30"
                              : "bg-purple-500/10 text-purple-700 dark:text-purple-300 border-purple-500/20"
                          }`}
                        >
                          {step}
                        </span>
                        {idx < result.workflow_steps!.length - 1 && (
                          <span className="text-slate-400 font-bold">➔</span>
                        )}
                      </React.Fragment>
                    ))}
                  </div>
                </div>
              )}

              {/* Collapsible Graph Facts Context */}
              <div className="pt-2">
                <button
                  onClick={() => setShowFacts(!showFacts)}
                  className="flex items-center justify-between w-full py-2 px-3 rounded-xl bg-slate-100/60 dark:bg-slate-900/60 text-xs font-medium text-slate-600 dark:text-slate-300 hover:bg-slate-200/60 dark:hover:bg-slate-800/60 transition-colors"
                >
                  <div className="flex items-center gap-2">
                    <Share2 className="w-3.5 h-3.5 text-indigo-500" />
                    <span>
                      Retrieved Graph Context ({result.facts.length} facts)
                    </span>
                  </div>
                  {showFacts ? (
                    <ChevronUp className="w-4 h-4" />
                  ) : (
                    <ChevronDown className="w-4 h-4" />
                  )}
                </button>

                {showFacts && (
                  <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2 max-h-64 overflow-y-auto p-1">
                    {result.facts.map((fact, index) => (
                      <div
                        key={index}
                        className="px-3 py-2 rounded-xl border border-slate-200/70 dark:border-slate-800/70 bg-white/50 dark:bg-slate-950/50 text-xs font-mono text-slate-700 dark:text-slate-300 flex items-center gap-2 hover:border-purple-400 dark:hover:border-purple-600/50 transition-colors"
                      >
                        <span className="w-1.5 h-1.5 rounded-full bg-purple-500 shrink-0" />
                        <span className="truncate">{fact}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
