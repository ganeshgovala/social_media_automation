import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  RefreshCw,
  CheckCircle2,
  AlertTriangle,
  Anchor,
  LayoutList,
  AlignLeft,
  Ruler,
  Hash,
  TrendingUp,
  MessageSquareHeart,
  ExternalLink,
  type LucideIcon,
} from "lucide-react";
import { api } from "../lib/api";
import type { Playbook } from "../types";

function ListCard({
  title,
  icon: Icon,
  items,
}: {
  title: string;
  icon: LucideIcon;
  items?: string[];
}) {
  if (!items || items.length === 0) return null;
  return (
    <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5">
      <h3 className="font-semibold flex items-center gap-2 mb-3">
        <span className="w-8 h-8 rounded-lg grid place-items-center bg-brand/10 text-brand">
          <Icon size={16} />
        </span>
        {title}
      </h3>
      <ul className="space-y-2">
        {items.map((it, i) => (
          <li key={i} className="text-sm flex gap-2">
            <span className="text-brand mt-1">•</span>
            <span>{it}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

function PhraseCard({ title, icon: Icon, value }: { title: string; icon: LucideIcon; value?: string }) {
  if (!value) return null;
  return (
    <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5">
      <h3 className="font-semibold flex items-center gap-2 mb-2">
        <span className="w-8 h-8 rounded-lg grid place-items-center bg-brand/10 text-brand">
          <Icon size={16} />
        </span>
        {title}
      </h3>
      <p className="text-sm text-brand-ink/80">{value}</p>
    </div>
  );
}

export default function Strategy() {
  const qc = useQueryClient();
  const strategy = useQuery({ queryKey: ["strategy"], queryFn: api.getStrategy });

  const refresh = useMutation({
    mutationFn: api.refreshStrategy,
    onSuccess: () => qc.invalidateQueries({ queryKey: ["strategy"] }),
    onError: () => alert("Refresh failed. Check the server logs / OpenRouter key."),
  });

  if (strategy.isLoading) return <p>Loading…</p>;
  if (strategy.isError || !strategy.data)
    return <p className="text-red-600">Failed to load strategy.</p>;

  const d = strategy.data;
  const pb: Playbook = d.playbook ?? {};
  const kw = pb.trending_keywords ?? [];

  return (
    <div>
      <div className="flex items-start justify-between mb-2 gap-4">
        <div>
          <h1 className="text-2xl font-bold mb-1">Post Strategy</h1>
          <p className="text-brand-muted">
            Current LinkedIn best practices, researched from the web and distilled into a playbook
            that shapes every generated post.
          </p>
        </div>
        <button
          className="px-4 py-2 rounded-lg bg-brand text-white text-sm font-medium flex items-center gap-1.5 hover:bg-brand-dark disabled:opacity-50 shrink-0"
          onClick={() => refresh.mutate()}
          disabled={refresh.isPending}
        >
          <RefreshCw size={16} className={refresh.isPending ? "animate-spin" : ""} />
          {refresh.isPending ? "Researching…" : "Refresh from web"}
        </button>
      </div>

      {/* Freshness banner */}
      <div
        className={`rounded-xl p-3 mb-6 text-sm flex items-center gap-2 ${
          d.active ? "bg-green-50 text-green-800" : "bg-amber-50 text-amber-800"
        }`}
      >
        {d.active ? <CheckCircle2 size={16} /> : <AlertTriangle size={16} />}
        {d.playbook ? (
          d.active ? (
            <span>
              Active — refreshed {d.age_days === 0 ? "today" : `${d.age_days}d ago`} from{" "}
              {d.source_count} source{d.source_count === 1 ? "" : "s"}. Generation is using this now.
            </span>
          ) : (
            <span>
              Stale (refreshed {d.age_days}d ago). Generation has fallen back to defaults — refresh to
              reactivate.
            </span>
          )
        ) : (
          <span>No playbook yet. Click "Refresh from web" to research current best practices.</span>
        )}
        {refresh.isPending && (
          <span className="ml-1 text-brand-muted">(fetching + distilling, ~30s)</span>
        )}
      </div>

      {!d.playbook ? (
        <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-10 text-center text-brand-muted">
          Nothing here yet. A refresh fetches current social-media-marketing guidance and distills it
          into hooks, structures, formatting, length, hashtags, keywords, and engagement tactics.
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <ListCard title="High-performing hooks" icon={Anchor} items={pb.hooks} />
            <ListCard title="Post structures" icon={LayoutList} items={pb.structures} />
            <ListCard title="Formatting that works" icon={AlignLeft} items={pb.formatting} />
            <ListCard title="Engagement tactics" icon={MessageSquareHeart} items={pb.engagement_tips} />
            <PhraseCard title="Ideal length" icon={Ruler} value={pb.ideal_length} />
            <PhraseCard title="Hashtag norms" icon={Hash} value={pb.hashtag_norms} />
          </div>

          {kw.length > 0 && (
            <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5 mt-5">
              <h3 className="font-semibold flex items-center gap-2 mb-3">
                <span className="w-8 h-8 rounded-lg grid place-items-center bg-brand/10 text-brand">
                  <TrendingUp size={16} />
                </span>
                Trending keywords
              </h3>
              <div className="flex flex-wrap gap-2">
                {kw.map((k) => (
                  <span key={k} className="px-2.5 py-1 rounded-full bg-brand/10 text-brand text-sm">
                    {k}
                  </span>
                ))}
              </div>
            </div>
          )}

          {d.sources.length > 0 && (
            <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5 mt-5">
              <h3 className="font-semibold mb-3">Sources ({d.sources.length})</h3>
              <ul className="space-y-1.5">
                {d.sources.map((s, i) => (
                  <li key={i} className="text-sm">
                    {s.url ? (
                      <a
                        href={s.url}
                        target="_blank"
                        rel="noreferrer"
                        className="text-brand inline-flex items-center gap-1"
                      >
                        {s.title} <ExternalLink size={12} />
                      </a>
                    ) : (
                      <span>{s.title}</span>
                    )}
                    {s.source && <span className="text-brand-muted"> · {s.source}</span>}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </>
      )}
    </div>
  );
}
