"use client";

import React, { useState, useMemo } from "react";
import { FactsResponse, FactItem } from "@/types";
import {
  Network,
  Search,
  RefreshCw,
  ArrowRight,
  Database,
  Filter,
  Layers,
  AlertCircle,
} from "lucide-react";

interface FactsExplorerProps {
  factsData: FactsResponse | null;
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export function FactsExplorer({
  factsData,
  loading,
  error,
  onRefresh,
}: FactsExplorerProps) {
  const [searchTerm, setSearchTerm] = useState("");
  const [selectedRel, setSelectedRel] = useState<string | null>(null);

  // Extract structured facts or fallback to parsing string facts
  const items: FactItem[] = useMemo(() => {
    if (!factsData) return [];
    if (factsData.structured_facts && factsData.structured_facts.length > 0) {
      return factsData.structured_facts;
    }
    // Fallback parsing: "source -[RELATIONSHIP]-> target"
    return factsData.facts.map((factStr) => {
      const match = factStr.match(/^(.*?)\s*-\[(.*?)\]->\s*(.*)$/);
      if (match) {
        return {
          source: match[1].trim(),
          relationship: match[2].trim(),
          target: match[3].trim(),
          text: factStr,
        };
      }
      return {
        source: factStr,
        relationship: "RELATED_TO",
        target: "",
        text: factStr,
      };
    });
  }, [factsData]);

  // Unique relationship types for filtering
  const relationshipTypes = useMemo(() => {
    const set = new Set<string>();
    items.forEach((item) => {
      if (item.relationship) set.add(item.relationship);
    });
    return Array.from(set);
  }, [items]);

  // Filtered items based on search and selected relationship
  const filteredItems = useMemo(() => {
    return items.filter((item) => {
      const matchesSearch =
        item.source.toLowerCase().includes(searchTerm.toLowerCase()) ||
        item.target.toLowerCase().includes(searchTerm.toLowerCase()) ||
        item.relationship.toLowerCase().includes(searchTerm.toLowerCase());
      const matchesRel = selectedRel ? item.relationship === selectedRel : true;
      return matchesSearch && matchesRel;
    });
  }, [items, searchTerm, selectedRel]);

  return (
    <div className="w-full max-w-5xl mx-auto px-4 space-y-6">
      {/* Section Header */}
      <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4 pb-2">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-cyan-500 to-indigo-600 flex items-center justify-center text-white shadow-md shadow-cyan-500/20">
            <Network className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-xl font-bold text-slate-800 dark:text-slate-100 flex items-center gap-2">
              <span>Knowledge Graph Facts</span>
              <span className="text-xs px-2.5 py-0.5 rounded-full bg-cyan-500/10 text-cyan-600 dark:text-cyan-400 font-semibold border border-cyan-500/20">
                {items.length} Relationships
              </span>
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Live nodes and relationships synchronized directly from Neo4j
            </p>
          </div>
        </div>

        <button
          onClick={onRefresh}
          disabled={loading}
          className="flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-white/70 dark:bg-slate-900/70 text-xs font-semibold text-slate-700 dark:text-slate-200 hover:border-cyan-400 dark:hover:border-cyan-500 shadow-sm transition-all disabled:opacity-50"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? "animate-spin text-cyan-500" : ""}`} />
          <span>Refresh Graph</span>
        </button>
      </div>

      {/* Filter and Search Bar */}
      <div className="glass-panel rounded-2xl p-4 shadow-sm border border-slate-200/80 dark:border-slate-800/80 space-y-3">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search facts by node, product, brand, or relation..."
              className="w-full px-4 py-2.5 pl-10 rounded-xl border border-slate-200 dark:border-slate-800 bg-white/80 dark:bg-slate-900/80 text-xs focus:outline-none focus:ring-2 focus:ring-cyan-500/40 text-slate-800 dark:text-slate-100 placeholder:text-slate-400"
            />
            <Search className="absolute left-3.5 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          </div>

          {selectedRel && (
            <button
              onClick={() => setSelectedRel(null)}
              className="px-3 py-2 rounded-xl text-xs bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20 hover:bg-rose-500/20 transition-colors"
            >
              Clear Filter: {selectedRel}
            </button>
          )}
        </div>

        {/* Relationship Tag Pills */}
        {relationshipTypes.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5 pt-1">
            <span className="text-[11px] font-medium text-slate-400 flex items-center gap-1 mr-1">
              <Filter className="w-3 h-3" /> Types:
            </span>
            <button
              onClick={() => setSelectedRel(null)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-mono transition-colors ${
                selectedRel === null
                  ? "bg-cyan-500 text-white font-semibold shadow-sm"
                  : "bg-slate-100 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-800"
              }`}
            >
              All ({items.length})
            </button>
            {relationshipTypes.map((rel) => (
              <button
                key={rel}
                onClick={() => setSelectedRel(selectedRel === rel ? null : rel)}
                className={`px-2.5 py-1 rounded-lg text-[11px] font-mono transition-colors ${
                  selectedRel === rel
                    ? "bg-cyan-500 text-white font-semibold shadow-sm"
                    : "bg-slate-100 dark:bg-slate-800/70 text-slate-600 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-800"
                }`}
              >
                {rel}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Loading State */}
      {loading && (
        <div className="p-12 text-center space-y-3">
          <div className="w-10 h-10 border-3 border-cyan-500 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-xs text-slate-500 dark:text-slate-400 font-medium">
            Querying Neo4j relationships...
          </p>
        </div>
      )}

      {/* Error State */}
      {error && !loading && (
        <div className="p-4 rounded-2xl bg-rose-500/10 border border-rose-500/20 text-rose-700 dark:text-rose-300 text-xs flex items-start gap-3">
          <AlertCircle className="w-5 h-5 shrink-0 text-rose-500" />
          <div>
            <p className="font-semibold text-sm">Failed to load facts</p>
            <p className="mt-1">{error}</p>
          </div>
        </div>
      )}

      {/* Facts Grid */}
      {!loading && !error && (
        <>
          {filteredItems.length === 0 ? (
            <div className="p-12 text-center rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 space-y-2">
              <Database className="w-8 h-8 text-slate-400 mx-auto" />
              <p className="text-sm font-semibold text-slate-700 dark:text-slate-300">
                No matching facts found
              </p>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                {searchTerm
                  ? `No relationships matched "${searchTerm}"`
                  : "Add graph data in Neo4j (e.g. from graph.md) to populate facts."}
              </p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
              {filteredItems.map((item, index) => (
                <div
                  key={index}
                  className="group relative p-4 rounded-2xl glass-panel border border-slate-200/80 dark:border-slate-800/80 hover:border-cyan-400 dark:hover:border-cyan-500/60 shadow-sm hover:shadow-md transition-all duration-300 flex items-center justify-between gap-3 overflow-hidden"
                >
                  {/* Subtle hover gradient accent */}
                  <div className="absolute top-0 left-0 w-1 h-full bg-gradient-to-b from-cyan-500 to-indigo-600 opacity-60 group-hover:w-1.5 transition-all" />

                  {/* Source Node */}
                  <div className="flex-1 min-w-0 pl-1">
                    <span className="text-[10px] uppercase font-bold text-slate-400 block tracking-wider">
                      Source
                    </span>
                    <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate block">
                      {item.source}
                    </span>
                  </div>

                  {/* Relationship Link */}
                  <div className="flex flex-col items-center shrink-0 px-2">
                    <span className="text-[10px] font-mono font-bold px-2 py-0.5 rounded-full bg-cyan-500/10 text-cyan-700 dark:text-cyan-300 border border-cyan-500/20 group-hover:scale-105 transition-transform">
                      {item.relationship}
                    </span>
                    <div className="flex items-center gap-1 text-slate-400 mt-0.5">
                      <div className="w-6 h-[1.5px] bg-slate-300 dark:bg-slate-700" />
                      <ArrowRight className="w-3 h-3 text-cyan-500" />
                    </div>
                  </div>

                  {/* Target Node */}
                  <div className="flex-1 min-w-0 text-right">
                    <span className="text-[10px] uppercase font-bold text-slate-400 block tracking-wider">
                      Target
                    </span>
                    <span className="text-xs font-semibold text-slate-800 dark:text-slate-100 truncate block">
                      {item.target}
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </>
      )}
    </div>
  );
}

