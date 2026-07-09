import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate } from "react-router-dom";
import {
  Sparkles,
  TrendingUp,
  ArrowRight,
  Wand2,
  RefreshCw,
  Loader2,
  CheckCircle2,
  Target,
  AlertTriangle,
} from "lucide-react";
import { api } from "../lib/api";
import type { GenerateResponse } from "../types";

export default function Generate() {
  const qc = useQueryClient();
  const navigate = useNavigate();
  const [topic, setTopic] = useState("");
  const [useCritic, setUseCritic] = useState(true);
  const [result, setResult] = useState<GenerateResponse | null>(null);

  const trends = useQuery({ queryKey: ["trends"], queryFn: api.getTrends });
  const strategy = useQuery({ queryKey: ["strategy"], queryFn: api.getStrategy });

  const gen = useMutation({
    mutationFn: () => api.generate(topic, useCritic),
    onSuccess: (res) => {
      setResult(res);
      qc.invalidateQueries({ queryKey: ["drafts"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: (e: unknown) => {
      const detail =
        (e as { response?: { data?: { detail?: string } } })?.response?.data?.detail ??
        "Generation failed.";
      alert(detail);
    },
  });

  return (
    <div>
      <h1 className="text-2xl font-bold mb-1">Generate Content</h1>
      <p className="text-brand-muted mb-4">
        Turn a topic or trend into an algorithm-optimized LinkedIn draft.
      </p>

      {strategy.data && (
        <Link
          to="/strategy"
          className={`inline-flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-full mb-6 ${
            strategy.data.active
              ? "bg-green-50 text-green-700"
              : "bg-amber-50 text-amber-700"
          }`}
        >
          {strategy.data.active ? <Target size={13} /> : <AlertTriangle size={13} />}
          {strategy.data.active
            ? `Using current LinkedIn best practices (refreshed ${
                strategy.data.age_days === 0 ? "today" : `${strategy.data.age_days}d ago`
              })`
            : "Best-practices playbook is stale — refresh in Strategy"}
        </Link>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Composer + result */}
        <div className="lg:col-span-2 flex flex-col gap-6">
          <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-6">
            <label className="block text-sm font-medium mb-1.5">Topic</label>
            <div className="flex gap-2">
              <input
                className="flex-1 border border-black/10 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand/30"
                placeholder="e.g. Why voice AI adoption is accelerating in 2026"
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && topic.trim() && !gen.isPending) gen.mutate();
                }}
              />
              <button
                className="px-5 py-2.5 rounded-lg bg-brand text-white text-sm font-medium flex items-center gap-1.5 hover:bg-brand-dark transition-colors disabled:opacity-50"
                onClick={() => gen.mutate()}
                disabled={gen.isPending || !topic.trim()}
              >
                {gen.isPending ? <Loader2 size={16} className="animate-spin" /> : <Sparkles size={16} />}
                {gen.isPending ? "Generating…" : "Generate"}
              </button>
            </div>

            {/* Self-improving toggle */}
            <button
              type="button"
              onClick={() => setUseCritic((v) => !v)}
              className="mt-4 w-full flex items-center gap-3 rounded-xl border border-black/5 bg-brand-paper/60 p-3 text-left"
            >
              <span className="w-9 h-9 rounded-lg grid place-items-center bg-brand/10 text-brand shrink-0">
                <Wand2 size={18} />
              </span>
              <span className="flex-1">
                <span className="block text-sm font-medium">Self-improving mode</span>
                <span className="block text-xs text-brand-muted">
                  Runs Writer → Critic → Rewriter and keeps the higher-scoring draft.
                </span>
              </span>
              <span
                className={`relative w-10 h-6 rounded-full transition-colors shrink-0 ${
                  useCritic ? "bg-brand" : "bg-black/20"
                }`}
              >
                <span
                  className={`absolute top-0.5 left-0.5 w-5 h-5 rounded-full bg-white transition-transform ${
                    useCritic ? "translate-x-4" : ""
                  }`}
                />
              </span>
            </button>
          </div>

          {/* Result */}
          {gen.isPending && (
            <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-10 flex flex-col items-center justify-center text-brand-muted">
              <Loader2 size={28} className="animate-spin mb-3 text-brand" />
              <p className="text-sm">Writing your post{useCritic ? " and critiquing it" : ""}…</p>
            </div>
          )}

          {result && !gen.isPending && (
            <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-6">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2 text-green-700 text-sm font-medium">
                  <CheckCircle2 size={16} /> Draft created
                </div>
                {result.score && (
                  <div className="flex items-center gap-2 text-xs">
                    <span className="px-2 py-0.5 rounded-full bg-black/5 text-brand-muted">
                      Before {result.score.original_score}
                    </span>
                    <ArrowRight size={12} className="text-brand-muted" />
                    <span className="px-2 py-0.5 rounded-full bg-brand/10 text-brand font-medium">
                      After {result.score.final_score}
                    </span>
                    {result.score.improved && (
                      <span className="px-2 py-0.5 rounded-full bg-green-100 text-green-700 font-medium">
                        Improved ✨
                      </span>
                    )}
                  </div>
                )}
              </div>

              <div className="font-semibold mb-2">{result.post.topic}</div>
              <pre className="whitespace-pre-wrap text-sm leading-relaxed bg-brand-paper/60 border border-black/5 rounded-xl p-4 max-h-96 overflow-auto">
                {result.post.content}
              </pre>

              <button
                className="mt-4 px-4 py-2 rounded-lg bg-brand text-white text-sm font-medium flex items-center gap-1.5 hover:bg-brand-dark transition-colors"
                onClick={() => navigate(`/drafts/${result.post.id}`)}
              >
                Open draft <ArrowRight size={15} />
              </button>
            </div>
          )}
        </div>

        {/* Trending topics */}
        <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5 self-start">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold flex items-center gap-2">
              <TrendingUp size={18} className="text-brand" /> Trending
            </h2>
            <button
              className="p-1.5 rounded-md hover:bg-black/5 text-brand-muted disabled:opacity-50"
              onClick={() => trends.refetch()}
              disabled={trends.isFetching}
              title="Refresh trends"
              aria-label="Refresh trends"
            >
              <RefreshCw size={15} className={trends.isFetching ? "animate-spin" : ""} />
            </button>
          </div>

          {trends.isLoading && <p className="text-sm text-brand-muted">Loading trends…</p>}
          {trends.isError && <p className="text-sm text-red-600">Couldn't load trends.</p>}

          <div className="flex flex-col gap-1.5 max-h-[70vh] overflow-auto">
            {trends.data?.map((t) => {
              const active = topic === t;
              return (
                <button
                  key={t}
                  className={`text-left rounded-lg p-2.5 text-sm border transition-colors ${
                    active
                      ? "border-brand bg-brand/5 text-brand"
                      : "border-transparent hover:bg-black/5"
                  }`}
                  onClick={() => setTopic(t)}
                >
                  {t}
                </button>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}
