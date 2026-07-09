import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarRange } from "lucide-react";
import { api } from "../lib/api";

export default function Reports() {
  const qc = useQueryClient();
  const reports = useQuery({ queryKey: ["reports"], queryFn: api.getReports });

  const generate = useMutation({
    mutationFn: api.generateReport,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["reports"] }),
    onError: () => alert("Report generation failed. Check the server logs."),
  });

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <h1 className="text-2xl font-bold">Weekly Reports</h1>
        <button
          className="px-4 py-2 rounded-md bg-brand text-white text-sm flex items-center gap-1 disabled:opacity-50"
          onClick={() => generate.mutate()}
          disabled={generate.isPending}
        >
          <CalendarRange size={16} /> {generate.isPending ? "Generating…" : "Generate report"}
        </button>
      </div>

      {reports.isLoading && <p>Loading…</p>}
      {reports.data && reports.data.length === 0 && (
        <p className="text-brand-muted">No reports yet — click "Generate report".</p>
      )}

      <div className="flex flex-col gap-4">
        {reports.data?.map((r) => (
          <div key={r.id} className="bg-white rounded-xl border border-black/5 p-5">
            <div className="font-medium mb-2">
              {r.week_start ? new Date(r.week_start).toLocaleDateString() : "?"} –{" "}
              {r.week_end ? new Date(r.week_end).toLocaleDateString() : "?"}
            </div>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-sm mb-3">
              <div><span className="text-brand-muted">Posts</span><div className="font-bold">{r.total_posts}</div></div>
              <div><span className="text-brand-muted">Impressions</span><div className="font-bold">{r.total_impressions.toLocaleString()}</div></div>
              <div><span className="text-brand-muted">Engagements</span><div className="font-bold">{r.total_engagements.toLocaleString()}</div></div>
              <div><span className="text-brand-muted">Avg eng. rate</span><div className="font-bold">{r.average_engagement_rate}%</div></div>
            </div>
            {r.recommendations.length > 0 && (
              <ul className="list-disc pl-5 text-sm text-brand-muted">
                {r.recommendations.map((rec, i) => (
                  <li key={i}>{rec}</li>
                ))}
              </ul>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
