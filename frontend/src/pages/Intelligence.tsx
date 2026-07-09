import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { RefreshCw } from "lucide-react";
import { api } from "../lib/api";

function pickBest(obj: Record<string, unknown>): string {
  // The analyze_dimension result stores the winner under a best_* key.
  const entry = Object.entries(obj).find(([k]) => k.startsWith("best_"));
  const v = entry?.[1];
  return v ? String(v) : "—";
}

function Card({ title, value }: { title: string; value: string }) {
  return (
    <div className="bg-white rounded-xl border border-black/5 p-5">
      <div className="text-sm text-brand-muted">{title}</div>
      <div className="text-xl font-bold mt-1">{value}</div>
    </div>
  );
}

export default function Intelligence() {
  const qc = useQueryClient();
  const intel = useQuery({ queryKey: ["intelligence"], queryFn: api.getIntelligence });

  const recompute = useMutation({
    mutationFn: api.recomputeIntelligence,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["intelligence"] }),
    onError: () => alert("Recompute failed. Check the server logs."),
  });

  if (intel.isLoading) return <p>Loading…</p>;
  if (intel.isError || !intel.data)
    return <p className="text-red-600">Failed to load content intelligence.</p>;

  const d = intel.data;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Content Intelligence</h1>
        <button
          className="px-4 py-2 rounded-md bg-brand text-white text-sm flex items-center gap-1 disabled:opacity-50"
          onClick={() => recompute.mutate()}
          disabled={recompute.isPending}
        >
          <RefreshCw size={16} className={recompute.isPending ? "animate-spin" : ""} />
          {recompute.isPending ? "Recomputing…" : "Recompute"}
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <Card title="Best hook" value={pickBest(d.best_hooks)} />
        <Card title="Best CTA" value={pickBest(d.best_ctas)} />
        <Card title="Best length" value={pickBest(d.best_lengths)} />
      </div>

      <h2 className="text-lg font-semibold mb-3">AI recommendations</h2>
      <div className="flex flex-col gap-2 mb-8">
        {d.recommendations.length === 0 && (
          <p className="text-brand-muted">No recommendations yet — recompute after more posts are published.</p>
        )}
        {d.recommendations.map((r) => (
          <div key={`${r.type}-${r.key}`} className="bg-white rounded-lg border border-black/5 p-4">
            <div className="text-sm">{r.statement}</div>
            <div className="text-xs text-brand-muted mt-1">
              confidence {Math.round(r.confidence * 100)}% · sample {r.sample_size}
            </div>
          </div>
        ))}
      </div>

      <h2 className="text-lg font-semibold mb-3">Comment insights</h2>
      <div className="bg-white rounded-xl border border-black/5 p-5 mb-8">
        <div className="text-sm text-brand-muted mb-2">
          {d.comments.comments_analyzed ?? 0} comments analysed
        </div>
        {(d.comments.top_questions ?? []).length > 0 ? (
          <ul className="list-disc pl-5 text-sm">
            {(d.comments.top_questions ?? []).map((q, i) => (
              <li key={i}>{q}</li>
            ))}
          </ul>
        ) : (
          <p className="text-brand-muted text-sm">No comment insights yet.</p>
        )}
      </div>

      <h2 className="text-lg font-semibold mb-3">Top performing posts</h2>
      <div className="bg-white rounded-xl border border-black/5 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-black/5 text-left">
            <tr>
              <th className="p-3">Hook</th>
              <th className="p-3">CTA</th>
              <th className="p-3">Length</th>
              <th className="p-3">Eng. rate</th>
              <th className="p-3">Comments</th>
            </tr>
          </thead>
          <tbody>
            {d.top_posts.map((p) => (
              <tr key={p.post_id} className="border-t border-black/5">
                <td className="p-3">{p.hook_type ?? "—"}</td>
                <td className="p-3">{p.cta_type ?? "—"}</td>
                <td className="p-3">{p.length_bucket ?? "—"}</td>
                <td className="p-3">{p.engagement_rate != null ? `${p.engagement_rate}%` : "—"}</td>
                <td className="p-3">{p.comments}</td>
              </tr>
            ))}
            {d.top_posts.length === 0 && (
              <tr>
                <td className="p-3 text-brand-muted" colSpan={5}>No analysed posts yet.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
