"use client";

import React, { useState, useRef, useEffect } from "react";
import {
  Sprout,
  ClipboardCheck,
  FileEdit,
  HelpCircle,
  ArrowUpRight,
  Paperclip,
  Mic,
  Send,
  Globe,
  Sparkles,
  Info,
  Leaf,
  Loader2,
  BookOpen,
  ChevronDown,
  ChevronUp,
  RotateCcw,
  SlidersHorizontal,
  Bot,
  Copy,
  Check,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";

interface SourceItem {
  [key: string]: unknown;
}

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: SourceItem[];
  isError?: boolean;
}

const QUICK_ACTIONS = [
  {
    title: "View Available Schemes",
    subtitle: "Explore subsidies & grants",
    query: "What are the available Tamil Nadu agriculture schemes?",
    icon: Sprout,
    accent: "from-emerald-500 to-green-600",
  },
  {
    title: "Check Eligibility",
    subtitle: "Farmer & land criteria",
    query: "What are the eligibility criteria for Tamil Nadu agricultural schemes?",
    icon: ClipboardCheck,
    accent: "from-teal-500 to-emerald-600",
  },
  {
    title: "Application Process",
    subtitle: "Step-by-step guide",
    query: "How do I apply for a Tamil Nadu agriculture scheme?",
    icon: FileEdit,
    accent: "from-green-500 to-lime-600",
  },
  {
    title: "FAQs",
    subtitle: "Common questions",
    query: "What are the frequently asked questions about TN Agri schemes?",
    icon: HelpCircle,
    accent: "from-sky-500 to-teal-600",
  },
];

const SUGGESTIONS = [
  "Am I eligible for a scheme?",
  "What is the subsidy amount?",
  "How to apply for a scheme?",
];

const SEARCH_MODES = [
  { label: "Combined Hybrid", value: "combined" },
  { label: "FAISS + BM25", value: "traditional" },
  { label: "Neo4j Graph", value: "graph" },
] as const;

export default function Home() {
  const [language, setLanguage] = useState<"English" | "தமிழ்">("English");
  const [searchMode, setSearchMode] = useState<"traditional" | "graph" | "combined">("combined");
  const [topK, setTopK] = useState<number>(5);
  const [showSettings, setShowSettings] = useState(false);
  const [query, setQuery] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [expandedSources, setExpandedSources] = useState<Record<string, boolean>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (messages.length > 0) {
      chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, isLoading]);

  const sendQuery = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || isLoading) return;

    const userMsg: ChatMessage = {
      id: `user-${Date.now()}`,
      role: "user",
      content: trimmed,
    };

    setMessages((prev) => [...prev, userMsg]);
    setQuery("");
    setIsLoading(true);

    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: trimmed,
          search_mode: searchMode,
          top_k: topK,
        }),
      });

      const data = await res.json();

      if (!res.ok) {
        setMessages((prev) => [
          ...prev,
          {
            id: `err-${Date.now()}`,
            role: "assistant",
            content: data.error || "Unable to get a response from the RAG server.",
            isError: true,
          },
        ]);
      } else {
        setMessages((prev) => [
          ...prev,
          {
            id: `bot-${Date.now()}`,
            role: "assistant",
            content: data.answer || "No answer was generated.",
            sources: Array.isArray(data.sources) ? data.sources : [],
          },
        ]);
      }
    } catch {
      setMessages((prev) => [
        ...prev,
        {
          id: `err-${Date.now()}`,
          role: "assistant",
          content: "Network error: Could not reach the RAG backend.",
          isError: true,
        },
      ]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendQuery(query);
  };

  const toggleSource = (id: string) => {
    setExpandedSources((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const copyAnswer = async (id: string, text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopiedId(id);
      setTimeout(() => setCopiedId(null), 1800);
    } catch {
      // ignore clipboard errors
    }
  };

  return (
    <div className="min-h-screen flex flex-col bg-[#f6faf7] text-slate-900 selection:bg-emerald-200 selection:text-emerald-950">
      {/* Ambient Background Mesh */}
      <div className="fixed inset-0 pointer-events-none overflow-hidden z-0">
        <div className="absolute -top-32 -left-32 w-96 h-96 rounded-full bg-emerald-200/40 blur-3xl" />
        <div className="absolute top-20 right-0 w-[28rem] h-[28rem] rounded-full bg-sky-200/35 blur-3xl" />
        <div className="absolute bottom-0 left-1/3 w-96 h-96 rounded-full bg-lime-200/30 blur-3xl" />
      </div>

      {/* Top Glass Header */}
      <header className="sticky top-0 z-30 bg-white/80 backdrop-blur-xl border-b border-emerald-900/10">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-11 h-11 rounded-2xl bg-gradient-to-br from-emerald-600 to-green-700 text-white flex items-center justify-center shadow-md shadow-emerald-600/20 shrink-0">
              <Leaf className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-emerald-700 bg-emerald-50 border border-emerald-200/80 px-2 py-0.5 rounded-full">
                  Government of Tamil Nadu
                </span>
              </div>
              <h1 className="text-lg sm:text-xl font-bold tracking-tight text-slate-900 leading-tight mt-0.5">
                TN Agri Schemes Portal
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setShowSettings((prev) => !prev)}
              className={`flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs sm:text-sm font-medium border transition cursor-pointer ${
                showSettings
                  ? "bg-emerald-700 text-white border-emerald-700 shadow-sm"
                  : "bg-white/90 text-slate-700 border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/60"
              }`}
            >
              <SlidersHorizontal className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Retrieval</span>
            </button>

            <button
              type="button"
              onClick={() =>
                setLanguage((prev) => (prev === "English" ? "தமிழ்" : "English"))
              }
              className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/90 border border-slate-200 hover:border-emerald-300 hover:bg-emerald-50/60 text-xs sm:text-sm font-medium text-slate-700 transition cursor-pointer"
            >
              <Globe className="w-3.5 h-3.5 text-emerald-700" />
              <span>{language}</span>
            </button>
          </div>
        </div>

        {/* Collapsible Retrieval Settings Bar */}
        {showSettings && (
          <div className="border-t border-emerald-900/10 bg-white/90 backdrop-blur-md">
            <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3 flex flex-wrap items-center justify-between gap-4">
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs font-semibold text-slate-500 uppercase tracking-wider mr-1">
                  Search Mode
                </span>
                {SEARCH_MODES.map((mode) => (
                  <button
                    key={mode.value}
                    type="button"
                    onClick={() => setSearchMode(mode.value)}
                    className={`px-3 py-1 rounded-full text-xs font-medium transition cursor-pointer ${
                      searchMode === mode.value
                        ? "bg-emerald-700 text-white shadow-sm"
                        : "bg-slate-100 text-slate-700 hover:bg-emerald-50 hover:text-emerald-800"
                    }`}
                  >
                    {mode.label}
                  </button>
                ))}
              </div>

              <div className="flex items-center gap-3">
                <label
                  htmlFor="top-k-slider"
                  className="text-xs font-medium text-slate-600"
                >
                  Top K Docs:{" "}
                  <span className="font-bold text-emerald-700">{topK}</span>
                </label>
                <input
                  id="top-k-slider"
                  type="range"
                  min={1}
                  max={10}
                  value={topK}
                  onChange={(e) => setTopK(Number(e.target.value))}
                  className="w-32 accent-emerald-700 cursor-pointer"
                />
              </div>
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="relative z-10 flex-1 max-w-5xl w-full mx-auto px-4 sm:px-6 py-6 sm:py-8 space-y-6">
        {/* Modern Hero Card */}
        <Card className="relative overflow-hidden border-0 ring-1 ring-emerald-900/10 bg-gradient-to-br from-white/95 via-emerald-50/70 to-sky-50/70 backdrop-blur-xl shadow-xl shadow-emerald-950/5 rounded-3xl p-6 sm:p-8">
          <div className="flex flex-col md:flex-row items-center gap-6 md:gap-8">
            <div className="relative shrink-0">
              <div className="w-24 h-24 sm:w-28 sm:h-28 rounded-3xl bg-gradient-to-br from-emerald-600 to-teal-700 p-0.5 shadow-lg shadow-emerald-700/25">
                <div className="w-full h-full rounded-[22px] bg-slate-950 flex items-center justify-center relative overflow-hidden">
                  <Bot className="w-12 h-12 text-emerald-400" />
                  <span className="absolute bottom-2 right-2 w-3 h-3 rounded-full bg-emerald-400 ring-2 ring-slate-950 animate-pulse" />
                </div>
              </div>
              <Badge className="absolute -bottom-2.5 left-1/2 -translate-x-1/2 bg-emerald-700 hover:bg-emerald-700 text-white text-[11px] font-semibold px-2.5 py-0.5 rounded-full shadow whitespace-nowrap">
                AI Assistant
              </Badge>
            </div>

            <div className="text-center md:text-left space-y-2">
              <div className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-800 bg-emerald-100/80 px-3 py-1 rounded-full">
                <Sparkles className="w-3.5 h-3.5" />
                <span>Empowering Farmers, Enriching Tamil Nadu</span>
              </div>
              <h2 className="text-2xl sm:text-3xl font-extrabold tracking-tight text-slate-900">
                Vanakkam! 👋 How can I help you today?
              </h2>
              <p className="text-sm sm:text-base text-slate-600 max-w-2xl leading-relaxed">
                Ask anything about Tamil Nadu agriculture schemes, subsidies,
                eligibility criteria, and step-by-step application procedures.
              </p>
            </div>
          </div>
        </Card>

        {/* Quick Actions Bento Grid */}
        <section className="space-y-3">
          <div className="flex items-center justify-between px-1">
            <h3 className="text-sm font-semibold text-slate-700 flex items-center gap-2">
              <Leaf className="w-4 h-4 text-emerald-600" />
              Quick Actions
            </h3>
            {messages.length > 0 && (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setMessages([])}
                className="text-xs text-slate-500 hover:text-emerald-800 hover:bg-emerald-50 h-7 px-2.5 rounded-full"
              >
                <RotateCcw className="w-3 h-3 mr-1" />
                New Chat
              </Button>
            )}
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            {QUICK_ACTIONS.map((action) => {
              const Icon = action.icon;
              return (
                <button
                  key={action.title}
                  type="button"
                  onClick={() => sendQuery(action.query)}
                  disabled={isLoading}
                  className="group relative flex flex-col justify-between p-4 rounded-2xl bg-white/90 backdrop-blur border border-slate-200/80 hover:border-emerald-400 hover:shadow-lg hover:shadow-emerald-900/5 hover:-translate-y-0.5 transition-all duration-200 text-left cursor-pointer disabled:opacity-60"
                >
                  <div className="flex items-start justify-between w-full mb-3">
                    <div
                      className={`w-10 h-10 rounded-xl bg-gradient-to-br ${action.accent} text-white flex items-center justify-center shadow-sm`}
                    >
                      <Icon className="w-5 h-5" />
                    </div>
                    <ArrowUpRight className="w-4 h-4 text-slate-400 group-hover:text-emerald-600 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 transition-transform" />
                  </div>
                  <div>
                    <div className="font-semibold text-sm text-slate-900">
                      {action.title}
                    </div>
                    <div className="text-xs text-slate-500 mt-0.5">
                      {action.subtitle}
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Chat Conversation */}
        {(messages.length > 0 || isLoading) && (
          <Card className="border-0 ring-1 ring-slate-200/80 bg-white/90 backdrop-blur-xl shadow-lg rounded-3xl p-4 sm:p-6 space-y-4 max-h-[480px] overflow-y-auto">
            {messages.map((msg) => (
              <div
                key={msg.id}
                className={`flex ${
                  msg.role === "user" ? "justify-end" : "justify-start"
                }`}
              >
                <div
                  className={`max-w-[85%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                    msg.role === "user"
                      ? "bg-gradient-to-br from-emerald-600 to-green-700 text-white rounded-br-sm shadow-sm"
                      : msg.isError
                      ? "bg-red-50 border border-red-200 text-red-800 rounded-bl-sm"
                      : "bg-slate-50 border border-slate-200/80 text-slate-800 rounded-bl-sm"
                  }`}
                >
                  <div className="whitespace-pre-wrap">{msg.content}</div>

                  {msg.role === "assistant" && !msg.isError && (
                    <div className="mt-2.5 pt-2 border-t border-slate-200/70 flex items-center justify-between gap-3">
                      {msg.sources && msg.sources.length > 0 ? (
                        <button
                          type="button"
                          onClick={() => toggleSource(msg.id)}
                          className="flex items-center gap-1.5 text-xs font-semibold text-emerald-700 hover:text-emerald-900 cursor-pointer"
                        >
                          <BookOpen className="w-3.5 h-3.5" />
                          <span>Sources ({msg.sources.length})</span>
                          {expandedSources[msg.id] ? (
                            <ChevronUp className="w-3.5 h-3.5" />
                          ) : (
                            <ChevronDown className="w-3.5 h-3.5" />
                          )}
                        </button>
                      ) : (
                        <span />
                      )}

                      <button
                        type="button"
                        onClick={() => copyAnswer(msg.id, msg.content)}
                        className="flex items-center gap-1 text-xs text-slate-400 hover:text-slate-700 cursor-pointer"
                      >
                        {copiedId === msg.id ? (
                          <>
                            <Check className="w-3.5 h-3.5 text-emerald-600" />
                            <span className="text-emerald-600">Copied</span>
                          </>
                        ) : (
                          <>
                            <Copy className="w-3.5 h-3.5" />
                            <span>Copy</span>
                          </>
                        )}
                      </button>
                    </div>
                  )}

                  {msg.sources &&
                    msg.sources.length > 0 &&
                    expandedSources[msg.id] && (
                      <div className="mt-2.5 space-y-2">
                        {msg.sources.map((src, idx) => (
                          <div
                            key={idx}
                            className="text-xs bg-white border border-slate-200 rounded-xl p-2.5 text-slate-700 overflow-x-auto"
                          >
                            {typeof src === "string"
                              ? src
                              : JSON.stringify(src, null, 2)}
                          </div>
                        ))}
                      </div>
                    )}
                </div>
              </div>
            ))}

            {isLoading && (
              <div className="flex justify-start">
                <div className="bg-emerald-50/80 border border-emerald-200/70 rounded-2xl px-4 py-3 text-sm text-emerald-800 flex items-center gap-2.5">
                  <Loader2 className="w-4 h-4 animate-spin text-emerald-600" />
                  <span>Searching agricultural schemes...</span>
                </div>
              </div>
            )}
            <div ref={chatEndRef} />
          </Card>
        )}

        {/* Composer Bar */}
        <div className="space-y-3">
          <form
            onSubmit={handleSubmit}
            className="bg-white/95 backdrop-blur-xl rounded-full shadow-lg shadow-emerald-950/5 ring-1 ring-slate-200 focus-within:ring-2 focus-within:ring-emerald-600 px-3 py-2 flex items-center gap-2 transition"
          >
            <button
              type="button"
              aria-label="Attach document"
              className="w-9 h-9 rounded-full flex items-center justify-center text-slate-500 hover:text-emerald-700 hover:bg-emerald-50 transition shrink-0"
            >
              <Paperclip className="w-4 h-4" />
            </button>

            <Input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Ask anything about TN Agri schemes, subsidies, or eligibility..."
              disabled={isLoading}
              className="border-0 shadow-none focus-visible:ring-0 text-sm sm:text-base bg-transparent px-2"
            />

            <button
              type="button"
              aria-label="Voice input"
              className="w-9 h-9 rounded-full bg-slate-100 text-slate-600 hover:bg-emerald-50 hover:text-emerald-700 flex items-center justify-center transition shrink-0"
            >
              <Mic className="w-4 h-4" />
            </button>

            <Button
              type="submit"
              disabled={isLoading || !query.trim()}
              className="w-10 h-10 rounded-full bg-gradient-to-br from-emerald-600 to-green-700 hover:from-emerald-700 hover:to-green-800 text-white p-0 flex items-center justify-center shrink-0 shadow-md shadow-emerald-700/20 cursor-pointer"
            >
              <Send className="w-4 h-4" />
            </Button>
          </form>

          {/* Suggested Prompts */}
          <div className="flex flex-wrap items-center justify-center gap-2">
            <span className="text-xs font-medium text-slate-500 mr-1">
              Try asking:
            </span>
            {SUGGESTIONS.map((suggestion) => (
              <button
                key={suggestion}
                type="button"
                onClick={() => sendQuery(suggestion)}
                disabled={isLoading}
                className="flex items-center gap-1.5 px-3.5 py-1.5 rounded-full bg-white/90 border border-emerald-200/80 hover:border-emerald-400 hover:bg-emerald-50 text-emerald-900 text-xs font-medium shadow-xs transition cursor-pointer disabled:opacity-60"
              >
                <Sparkles className="w-3 h-3 text-emerald-600" />
                <span>{suggestion}</span>
              </button>
            ))}
          </div>

          <p className="flex items-center justify-center gap-1.5 text-[11px] text-slate-500 text-center">
            <Info className="w-3.5 h-3.5 shrink-0" />
            <span>
              This AI Assistant provides information about Tamil Nadu Agri
              Schemes. For further assistance, contact the concerned department.
            </span>
          </p>
        </div>
      </main>

      {/* Footer */}
      <footer className="relative z-10 w-full border-t border-emerald-900/10 bg-white/70 backdrop-blur-md py-3.5 px-6 mt-auto">
        <div className="max-w-6xl mx-auto flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-slate-600">
          <p className="italic font-medium text-emerald-800">
            Namma Vivasayam... Namma Valarchi...
          </p>
          <span>Powered by TNAU Hybrid RAG</span>
        </div>
      </footer>
    </div>
  );
}
