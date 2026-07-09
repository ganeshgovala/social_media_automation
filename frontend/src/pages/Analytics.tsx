import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { RefreshCw } from "lucide-react";
import { api } from "../lib/api";

function Kpi({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="bg-white rounded-xl border border-black/5 p-5">
      <div className="text-2xl font-bold text-brand">{value}</div>
      <div className="text-sm text-brand-muted mt-1">{label}</div>
    </div>
  );
}

export default function Analytics() {
  const qc = useQueryClient();
  const summary = useQuery({ queryKey: ["an", "summary"], queryFn: api.getAnalyticsSummary });
  const trends = useQuery({ queryKey: ["an", "trends"], queryFn: () => api.getAnalyticsTrends(30) });
  const top = useQuery({ queryKey: ["an", "top"], queryFn: () => api.getTopPosts("impressions", 10) });

  const sync = useMutation({
    mutationFn: api.syncNow,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["an"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
    },
    onError: () => alert("Sync failed. Check the server logs / LinkedIn connection."),
  });

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Analytics</h1>
        <button
          className="px-4 py-2 rounded-md bg-brand text-white text-sm flex items-center gap-1 disabled:opacity-50"
          onClick={() => sync.mutate()}
          disabled={sync.isPending}
        >
          <RefreshCw size={16} className={sync.isPending ? "animate-spin" : ""} />
          {sync.isPending ? "Syncing…" : "Sync now"}
        </button>
      </div>

      {summary.data && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
          <Kpi label="Analysed posts" value={summary.data.analysed_posts} />
          <Kpi label="Impressions" value={summary.data.total_impressions.toLocaleString()} />
          <Kpi label="Engagements" value={summary.data.total_engagements.toLocaleString()} />
          <Kpi label="Avg eng. rate" value={`${summary.data.average_engagement_rate}%`} />
        </div>
      )}

      <h2 className="text-lg font-semibold mb-3">Trends (30 days)</h2>
      <div className="bg-white rounded-xl border border-black/5 p-4 mb-8 h-72">
        {trends.data && trends.data.length > 0 ? (
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={trends.data}>
              <CartesianGrid strokeDasharray="3 3" stroke="#eee" />
              <XAxis dataKey="date" fontSize={12} />
              <YAxis fontSize={12} />
              <Tooltip />
              <Line type="monotone" dataKey="impressions" stroke="#2563eb" dot={false} />
              <Line type="monotone" dataKey="engagement" stroke="#0f172a" dot={false} />
            </LineChart>
          </ResponsiveContainer>
        ) : (
          <p className="text-brand-muted">No snapshot data yet — run a sync.</p>
        )}
      </div>

      <h2 className="text-lg font-semibold mb-3">Top posts</h2>
      <div className="bg-white rounded-xl border border-black/5 overflow-hidden">
        <table className="w-full text-sm">
          <thead className="bg-black/5 text-left">
            <tr>
              <th className="p-3">Topic</th>
              <th className="p-3">Impressions</th>
              <th className="p-3">Comments</th>
              <th className="p-3">Eng. rate</th>
            </tr>
          </thead>
          <tbody>
            {top.data?.map((p) => (
              <tr key={p.post_id} className="border-t border-black/5">
                <td className="p-3">{p.topic || "Untitled"}</td>
                <td className="p-3">{p.impressions ?? "—"}</td>
                <td className="p-3">{p.comments ?? "—"}</td>
                <td className="p-3">{p.engagement_rate != null ? `${p.engagement_rate}%` : "—"}</td>
              </tr>
            ))}
            {(!top.data || top.data.length === 0) && (
              <tr>
                <td className="p-3 text-brand-muted" colSpan={4}>
                  No analysed posts yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
