"use client";

import React from "react";
import { ThemeToggle } from "./theme-toggle";
import { HealthResponse } from "@/types";
import {
  Share2,
  ExternalLink,
  CheckCircle2,
  AlertTriangle,
  RefreshCw,
  Database,
  Cpu,
  Search,
} from "lucide-react";

interface NavbarProps {
  health: HealthResponse | null;
  healthLoading: boolean;
  onRefreshHealth: () => void;
  onOpenStatusModal: () => void;
}

export function Navbar({
  health,
  healthLoading,
  onRefreshHealth,
  onOpenStatusModal,
}: NavbarProps) {
  const isHealthy = health?.status === "healthy";
  const isDegraded = health?.status === "degraded";
  const isLangSmithActive = health?.langsmith_tracing;

  return (
    <header className="sticky top-0 z-50 w-full border-b border-slate-200/60 dark:border-slate-800/60 bg-white/70 dark:bg-slate-950/70 backdrop-blur-xl transition-colors duration-300">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between gap-4">
        {/* Brand */}
        <div className="flex items-center gap-3">
          <div className="relative group">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-indigo-600 via-purple-600 to-pink-500 flex items-center justify-center text-white shadow-md shadow-indigo-500/20 group-hover:scale-105 transition-transform duration-300">
              <Share2 className="w-5 h-5 transform -rotate-45" />
            </div>
            <div className="absolute -inset-1 rounded-xl bg-gradient-to-r from-indigo-500 to-pink-500 opacity-0 group-hover:opacity-40 blur transition-opacity duration-300 -z-10" />
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className="font-bold text-lg tracking-tight bg-gradient-to-r from-indigo-600 via-purple-600 to-pink-500 bg-clip-text text-transparent">
                Graph RAG
              </span>
              <span className="text-[10px] uppercase font-semibold px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-600 dark:text-indigo-400 border border-indigo-500/20">
                Neo4j + LangSmith
              </span>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 hidden sm:block">
              Knowledge Graph Augmented Intelligence with DeepEval
            </p>
          </div>
        </div>

        {/* Right Action Items */}
        <div className="flex items-center gap-2 sm:gap-3">
          {/* LangSmith Badge */}
          <a
            href="https://smith.langchain.com"
            target="_blank"
            rel="noopener noreferrer"
            className={`hidden md:flex items-center gap-1.5 px-2.5 py-1.5 rounded-xl border text-xs font-semibold transition-all ${
              isLangSmithActive
                ? "bg-purple-500/10 border-purple-500/30 text-purple-700 dark:text-purple-300 hover:bg-purple-500/20"
                : "bg-slate-100 dark:bg-slate-900 border-slate-200 dark:border-slate-800 text-slate-500 hover:text-slate-700"
            }`}
            title="LangSmith Observability"
          >
            <span className={`w-2 h-2 rounded-full ${isLangSmithActive ? "bg-purple-500 animate-pulse" : "bg-slate-400"}`} />
            <span>LangSmith</span>
          </a>

          {/* Health Status Indicator */}
          <button
            onClick={onOpenStatusModal}
            className="flex items-center gap-2 px-3 py-1.5 rounded-xl border border-slate-200/80 dark:border-slate-800/80 bg-slate-50/80 dark:bg-slate-900/80 text-xs font-medium hover:border-indigo-400 dark:hover:border-indigo-500/50 transition-all duration-200 shadow-sm"
            title="Click to view detailed backend, database & LangSmith status"
          >
            {healthLoading ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin text-slate-400" />
                <span className="text-slate-500 hidden sm:inline">Connecting...</span>
              </>
            ) : isHealthy ? (
              <>
                <span className="relative flex h-2 w-2">
                  <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75" />
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-emerald-500" />
                </span>
                <span className="text-emerald-600 dark:text-emerald-400 font-semibold">
                  API Connected
                </span>
              </>
            ) : isDegraded ? (
              <>
                <AlertTriangle className="w-3.5 h-3.5 text-amber-500" />
                <span className="text-amber-600 dark:text-amber-400 font-semibold">
                  Config Warning
                </span>
              </>
            ) : (
              <>
                <span className="w-2 h-2 rounded-full bg-rose-500" />
                <span className="text-rose-600 dark:text-rose-400 font-semibold">
                  API Offline
                </span>
              </>
            )}
          </button>

          {/* Swagger UI link */}
          <a
            href="http://127.0.0.1:8000/docs"
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl border border-indigo-200 dark:border-indigo-900/60 bg-gradient-to-r from-indigo-50/80 to-purple-50/80 dark:from-indigo-950/40 dark:to-purple-950/40 text-indigo-700 dark:text-indigo-300 text-xs font-medium hover:shadow-md hover:from-indigo-100 hover:to-purple-100 dark:hover:from-indigo-900/60 dark:hover:to-purple-900/60 transition-all duration-200"
            title="Open Swagger UI interactive API documentation"
          >
            <span>Swagger Docs</span>
            <ExternalLink className="w-3.5 h-3.5" />
          </a>

          {/* Theme Switcher */}
          <ThemeToggle />
        </div>
      </div>
    </header>
  );
}
