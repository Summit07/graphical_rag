"use client";

import React, { useState, useEffect, useCallback } from "react";
import { Navbar } from "@/components/navbar";
import { Hero } from "@/components/hero";
import { AskSection } from "@/components/ask-section";
import { FactsExplorer } from "@/components/facts-explorer";
import { StatusModal } from "@/components/status-modal";
import { api } from "@/services/api";
import { HealthResponse, FactsResponse, AskResponse } from "@/types";
import {
  MessageSquareText,
  Network,
  Share2,
  Sparkles,
  ExternalLink,
  ShieldCheck,
} from "lucide-react";

export default function Home() {
  const [activeTab, setActiveTab] = useState<"ask" | "facts">("ask");

  // Health check state
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(true);
  const [healthError, setHealthError] = useState<string | null>(null);
  const [statusModalOpen, setStatusModalOpen] = useState(false);

  // Facts explorer state
  const [factsData, setFactsData] = useState<FactsResponse | null>(null);
  const [factsLoading, setFactsLoading] = useState(false);
  const [factsError, setFactsError] = useState<string | null>(null);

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

  // Initial load
  useEffect(() => {
    fetchHealth();
    fetchFacts();
  }, [fetchHealth, fetchFacts]);

  // Handle Ask Question
  const handleAskQuestion = async (
    question: string,
    limit: number
  ): Promise<AskResponse> => {
    return await api.askQuestion({ question, limit });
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
        <div className="max-w-md mx-auto px-4 mb-8">
          <div className="p-1 rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 flex gap-1 shadow-sm">
            <button
              onClick={() => setActiveTab("ask")}
              className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-xs font-semibold transition-all duration-300 ${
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
              className={`flex-1 flex items-center justify-center gap-2 py-2.5 rounded-xl text-xs font-semibold transition-all duration-300 ${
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
          </div>
        </div>

        {/* Active Tab View */}
        {activeTab === "ask" ? (
          <AskSection onAsk={handleAskQuestion} />
        ) : (
          <FactsExplorer
            factsData={factsData}
            loading={factsLoading}
            error={factsError}
            onRefresh={fetchFacts}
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
            <span>Next.js 14 App Router + Tailwind CSS + FastAPI</span>
          </div>

          <div className="flex items-center gap-4">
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
              <span>Service Health</span>
            </button>
          </div>
        </div>
      </footer>
    </div>
  );
}

