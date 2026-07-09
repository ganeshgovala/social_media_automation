import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import {
  Send,
  CalendarClock,
  Sparkles,
  FileText,
  Eye,
  Heart,
  ArrowRight,
  type LucideIcon,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";

const STATUS_COLORS: Record<string, string> = {
  draft: "#94a3b8",
  approved: "#2563eb",
  published: "#22c55e",
  failed: "#ef4444",
};

function Kpi({
  label,
  value,
  icon: Icon,
  accent,
}: {
  label: string;
  value: string | number;
  icon: LucideIcon;
  accent: string;
}) {
  return (
    <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5">
      <div className="flex items-center justify-between">
        <div
          className="w-10 h-10 rounded-xl grid place-items-center"
          style={{ background: `${accent}1a`, color: accent }}
        >
          <Icon size={20} />
        </div>
      </div>
      <div className="text-3xl font-bold mt-3">{value}</div>
      <div className="text-sm text-brand-muted mt-0.5">{label}</div>
    </div>
  );
}

const fmtDay = (iso: string) => {
  const d = new Date(iso + "T00:00:00");
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric" });
};

export default function Dashboard() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["dashboard"],
    queryFn: api.getDashboard,
  });

  if (isLoading) return <p>Loading…</p>;
  if (isError || !data) return <p className="text-red-600">Failed to load dashboard.</p>;

  const t = data.totals;
  const pie = data.status_breakdown.filter((s) => s.count > 0);
  const totalForPie = pie.reduce((a, s) => a + s.count, 0);

  return (
    <div>
      <h1 className="text-2xl font-bold mb-1">Dashboard</h1>
      <p className="text-brand-muted mb-6">Your publishing pipeline and performance at a glance.</p>

      {/* KPI row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <Kpi label="Posted so far" value={data.posted_so_far} icon={Send} accent="#22c55e" />
        <Kpi label="Published today" value={data.published_today} icon={Sparkles} accent="#2563eb" />
        <Kpi label="Scheduled" value={data.summary.approved_count} icon={CalendarClock} accent="#f59e0b" />
        <Kpi label="Drafts" value={data.summary.draft_count} icon={FileText} accent="#94a3b8" />
      </div>

      {/* Analytics totals row */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
        <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5 flex items-center gap-4">
          <div className="w-11 h-11 rounded-xl grid place-items-center bg-brand/10 text-brand">
            <Eye size={22} />
          </div>
          <div>
            <div className="text-2xl font-bold">{t.impressions.toLocaleString()}</div>
            <div className="text-sm text-brand-muted">Total impressions</div>
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5 flex items-center gap-4">
          <div className="w-11 h-11 rounded-xl grid place-items-center bg-pink-50 text-pink-500">
            <Heart size={22} />
          </div>
          <div>
            <div className="text-2xl font-bold">{t.engagements.toLocaleString()}</div>
            <div className="text-sm text-brand-muted">Total engagements</div>
          </div>
        </div>
        <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5 flex items-center gap-4">
          <div className="w-11 h-11 rounded-xl grid place-items-center bg-green-50 text-green-600">
            <Sparkles size={22} />
          </div>
          <div>
            <div className="text-2xl font-bold">{t.average_engagement_rate}%</div>
            <div className="text-sm text-brand-muted">Avg engagement rate</div>
          </div>
        </div>
      </div>

      {/* Charts row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
        {/* Activity area chart */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-black/5 shadow-sm p-5">
          <h2 className="font-semibold mb-4">Publishing activity (14 days)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.activity} margin={{ left: -20 }}>
                <defs>
                  <linearGradient id="pub" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#2563eb" stopOpacity={0.35} />
                    <stop offset="100%" stopColor="#2563eb" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <XAxis dataKey="date" tickFormatter={fmtDay} fontSize={11} tickLine={false} axisLine={false} />
                <YAxis allowDecimals={false} fontSize={11} tickLine={false} axisLine={false} />
                <Tooltip labelFormatter={(l) => fmtDay(String(l))} />
                <Area
                  type="monotone"
                  dataKey="published"
                  stroke="#2563eb"
                  strokeWidth={2}
                  fill="url(#pub)"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Status donut */}
        <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5">
          <h2 className="font-semibold mb-4">Pipeline</h2>
          {totalForPie === 0 ? (
            <p className="text-brand-muted text-sm">No posts yet.</p>
          ) : (
            <>
              <div className="h-44">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={pie}
                      dataKey="count"
                      nameKey="label"
                      innerRadius={48}
                      outerRadius={72}
                      paddingAngle={2}
                    >
                      {pie.map((s) => (
                        <Cell key={s.status} fill={STATUS_COLORS[s.status] ?? "#94a3b8"} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex flex-col gap-1.5 mt-2">
                {pie.map((s) => (
                  <div key={s.status} className="flex items-center gap-2 text-sm">
                    <span
                      className="w-2.5 h-2.5 rounded-full"
                      style={{ background: STATUS_COLORS[s.status] ?? "#94a3b8" }}
                    />
                    <span className="flex-1 text-brand-muted">{s.label}</span>
                    <span className="font-medium">{s.count}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>

      {/* Upcoming + recent drafts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold flex items-center gap-2">
              <CalendarClock size={18} className="text-brand" /> Upcoming
            </h2>
            <Link to="/calendar" className="text-xs text-brand flex items-center gap-1">
              Calendar <ArrowRight size={12} />
            </Link>
          </div>
          {data.upcoming.length === 0 ? (
            <p className="text-brand-muted text-sm">Nothing scheduled.</p>
          ) : (
            <div className="flex flex-col gap-2">
              {data.upcoming.map((p) => (
                <Link
                  key={p.id}
                  to={`/drafts/${p.id}`}
                  className="flex items-center gap-3 rounded-lg border border-black/5 p-2.5 hover:border-brand"
                >
                  <span className="text-xs font-medium text-brand bg-brand/10 rounded px-2 py-1 shrink-0">
                    {p.scheduled_time
                      ? new Date(p.scheduled_time).toLocaleString(undefined, {
                          month: "short",
                          day: "numeric",
                          hour: "2-digit",
                          minute: "2-digit",
                        })
                      : "—"}
                  </span>
                  <span className="text-sm truncate">{p.topic || "Untitled"}</span>
                </Link>
              ))}
            </div>
          )}
        </div>

        <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold flex items-center gap-2">
              <FileText size={18} className="text-brand" /> Recent drafts
            </h2>
            <Link to="/drafts" className="text-xs text-brand flex items-center gap-1">
              All drafts <ArrowRight size={12} />
            </Link>
          </div>
          {data.recent_drafts.length === 0 ? (
            <p className="text-brand-muted text-sm">No drafts yet.</p>
          ) : (
            <div className="flex flex-col gap-2">
              {data.recent_drafts.map((p) => (
                <Link
                  key={p.id}
                  to={`/drafts/${p.id}`}
                  className="rounded-lg border border-black/5 p-2.5 hover:border-brand"
                >
                  <div className="font-medium text-sm truncate">{p.topic || "Untitled"}</div>
                  <div className="text-xs text-brand-muted line-clamp-1">{p.content}</div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
