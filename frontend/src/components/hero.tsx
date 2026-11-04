"use client";

import React from "react";
import { Sparkles, Network, ArrowRight } from "lucide-react";

interface HeroProps {
  onExploreFacts: () => void;
}

export function Hero({ onExploreFacts }: HeroProps) {
  return (
    <div className="relative pt-6 pb-8 text-center max-w-3xl mx-auto px-4">
      {/* Top gradient badge */}
      <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full border border-indigo-500/20 bg-gradient-to-r from-indigo-500/10 via-purple-500/10 to-pink-500/10 text-xs font-medium text-indigo-600 dark:text-indigo-300 backdrop-blur-md mb-4 shadow-sm hover:border-indigo-500/40 transition-colors">
        <Sparkles className="w-3.5 h-3.5 text-pink-500 animate-pulse" />
        <span>Graph RAG Intelligence System</span>
        <span className="w-1 h-1 rounded-full bg-slate-300 dark:bg-slate-600" />
        <span className="text-slate-500 dark:text-slate-400">Neo4j + OpenAI</span>
      </div>

      {/* Main Gradient Headline */}
      <h1 className="text-3xl sm:text-4xl md:text-5xl font-extrabold tracking-tight">
        Ask Questions Grounded in{" "}
        <span className="bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-500 bg-clip-text text-transparent">
          Knowledge Graphs
        </span>
      </h1>

      {/* Subtitle */}
      <p className="mt-4 text-sm sm:text-base text-slate-600 dark:text-slate-300 max-w-2xl mx-auto leading-relaxed">
        Harness graph-based retrieval augmented generation. Relationships
        extracted from Neo4j inform OpenAI to produce hallucination-free,
        factually verified answers.
      </p>

      {/* Quick stats or CTA bar */}
      <div className="mt-5 flex items-center justify-center gap-3">
        <button
          onClick={onExploreFacts}
          className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-xl border border-slate-200 dark:border-slate-800 bg-white/60 dark:bg-slate-900/60 text-xs font-medium text-slate-700 dark:text-slate-200 hover:border-indigo-400 dark:hover:border-indigo-500 shadow-sm transition-all"
        >
          <Network className="w-3.5 h-3.5 text-indigo-500" />
          <span>Explore Knowledge Graph Facts</span>
          <ArrowRight className="w-3 h-3 text-slate-400" />
        </button>
      </div>
    </div>
  );
}

