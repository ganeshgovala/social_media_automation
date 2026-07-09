import { useState, useMemo } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import {
  CheckCircle2,
  XCircle,
  Link2,
  Trash2,
  Search,
  Cpu,
  Check,
  Loader2,
} from "lucide-react";
import { api } from "../lib/api";
import SocialIcon, {
  PLATFORM_COLORS,
  PLATFORM_LABELS,
  type Platform,
} from "../components/SocialIcon";
import type { OpenRouterModel } from "../types";

const PLATFORMS: { key: Platform; live: boolean }[] = [
  { key: "linkedin", live: true },
  { key: "x", live: false },
  { key: "instagram", live: false },
  { key: "facebook", live: false },
  { key: "threads", live: false },
];

function Badge({ tone, label }: { tone: "green" | "blue" | "muted"; label: string }) {
  const tones = {
    green: "bg-green-100 text-green-700",
    blue: "bg-brand/10 text-brand",
    muted: "bg-black/5 text-brand-muted",
  };
  return (
    <span className={`text-[11px] font-medium px-2 py-0.5 rounded-full ${tones[tone]}`}>
      {label}
    </span>
  );
}

function isFree(model: OpenRouterModel): boolean {
  const p = model.pricing?.prompt ?? "";
  return p === "0" || p === "0.0" || model.id.endsWith(":free");
}

function formatCtx(ctx?: number): string {
  if (!ctx) return "";
  return ctx >= 1000 ? `${Math.round(ctx / 1000)}k ctx` : `${ctx} ctx`;
}

export default function Profile() {
  const qc = useQueryClient();
  const [params, setParams] = useSearchParams();
  const [modelSearch, setModelSearch] = useState("");
  const [freeOnly, setFreeOnly] = useState(false);
  const [pendingModel, setPendingModel] = useState<string | null>(null);
  const [saved, setSaved] = useState(false);

  const accounts = useQuery({ queryKey: ["accounts"], queryFn: api.listAccounts });
  const modelsQuery = useQuery({
    queryKey: ["openrouter-models"],
    queryFn: api.getOpenRouterModels,
    staleTime: 5 * 60 * 1000,
  });
  const settingsQuery = useQuery({
    queryKey: ["profile-settings"],
    queryFn: api.getProfileSettings,
  });

  const connect = useMutation({
    mutationFn: api.linkedinAuthorize,
    onSuccess: (res) => {
      if (!res.configured) {
        alert("LinkedIn is not configured. Set LINKEDIN_CLIENT_ID / SECRET / REDIRECT_URI in .env.");
        return;
      }
      window.location.href = res.auth_url;
    },
  });

  const remove = useMutation({
    mutationFn: (id: number) => api.deleteAccount(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });

  const saveModel = useMutation({
    mutationFn: (model: string) => api.updateProfileSettings(model),
    onSuccess: (data) => {
      qc.setQueryData(["profile-settings"], data);
      setSaved(true);
      setTimeout(() => setSaved(false), 2000);
      setPendingModel(null);
    },
  });

  const currentModel = settingsQuery.data?.model ?? "";
  const selectedModel = pendingModel ?? currentModel;

  const filteredModels = useMemo(() => {
    const all = modelsQuery.data?.data ?? [];
    return all.filter((m) => {
      if (freeOnly && !isFree(m)) return false;
      const q = modelSearch.toLowerCase();
      return !q || m.id.toLowerCase().includes(q) || (m.name ?? "").toLowerCase().includes(q);
    });
  }, [modelsQuery.data, modelSearch, freeOnly]);

  const connected = params.get("connected");
  const error = params.get("error");

  return (
    <div className="space-y-10">
      <div>
        <h1 className="text-2xl font-bold mb-1">Profile</h1>
        <p className="text-brand-muted">Manage your AI model and connected social accounts.</p>
      </div>

      {/* ── AI Model ────────────────────────────────────── */}
      <section>
        <div className="flex items-center gap-2 mb-4">
          <Cpu size={18} className="text-brand" />
          <h2 className="text-lg font-semibold">AI Model</h2>
        </div>

        {settingsQuery.data && (
          <p className="text-sm text-brand-muted mb-4">
            Currently using:{" "}
            <span className="font-mono text-brand font-medium">{currentModel}</span>
          </p>
        )}

        <div className="bg-white border border-black/5 rounded-2xl shadow-sm p-5">
          {/* search + filter */}
          <div className="flex items-center gap-3 mb-4">
            <div className="relative flex-1">
              <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-brand-muted pointer-events-none" />
              <input
                type="text"
                placeholder="Search models…"
                value={modelSearch}
                onChange={(e) => setModelSearch(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-sm border border-black/10 rounded-lg focus:outline-none focus:ring-2 focus:ring-brand/30"
              />
            </div>
            <label className="flex items-center gap-2 text-sm text-brand-muted cursor-pointer select-none">
              <input
                type="checkbox"
                checked={freeOnly}
                onChange={(e) => setFreeOnly(e.target.checked)}
                className="accent-brand"
              />
              Free only
            </label>
          </div>

          {/* model list */}
          {modelsQuery.isLoading ? (
            <div className="flex items-center gap-2 text-sm text-brand-muted py-6 justify-center">
              <Loader2 size={16} className="animate-spin" /> Loading models…
            </div>
          ) : modelsQuery.isError ? (
            <p className="text-sm text-red-600 py-4 text-center">
              Failed to load models. Check your OPENROUTER_API_KEY.
            </p>
          ) : (
            <>
              <div className="h-72 overflow-y-auto rounded-lg border border-black/5 divide-y divide-black/5">
                {filteredModels.length === 0 ? (
                  <p className="text-sm text-brand-muted p-4 text-center">No models match your search.</p>
                ) : (
                  filteredModels.map((m) => {
                    const active = m.id === selectedModel;
                    const free = isFree(m);
                    return (
                      <button
                        key={m.id}
                        onClick={() => setPendingModel(m.id)}
                        className={`w-full text-left px-4 py-3 flex items-center gap-3 transition-colors ${
                          active ? "bg-brand/5" : "hover:bg-black/[0.02]"
                        }`}
                      >
                        <div
                          className={`w-4 h-4 rounded-full border-2 shrink-0 flex items-center justify-center ${
                            active ? "border-brand bg-brand" : "border-black/20"
                          }`}
                        >
                          {active && <Check size={10} className="text-white" strokeWidth={3} />}
                        </div>
                        <div className="flex-1 min-w-0">
                          <div className="text-sm font-medium truncate">{m.name || m.id}</div>
                          <div className="text-xs text-brand-muted font-mono truncate">{m.id}</div>
                        </div>
                        <div className="flex items-center gap-2 shrink-0">
                          {m.context_length && (
                            <span className="text-[11px] text-brand-muted">{formatCtx(m.context_length)}</span>
                          )}
                          {free && (
                            <span className="text-[11px] font-medium px-1.5 py-0.5 rounded-full bg-green-100 text-green-700">
                              free
                            </span>
                          )}
                        </div>
                      </button>
                    );
                  })
                )}
              </div>

              <div className="mt-4 flex items-center justify-between">
                <span className="text-xs text-brand-muted">
                  {filteredModels.length} model{filteredModels.length !== 1 ? "s" : ""}
                  {modelsQuery.data ? ` of ${modelsQuery.data.data.length} total` : ""}
                </span>
                <button
                  onClick={() => pendingModel && saveModel.mutate(pendingModel)}
                  disabled={!pendingModel || saveModel.isPending}
                  className="flex items-center gap-2 px-4 py-2 rounded-lg bg-brand text-white text-sm font-medium hover:bg-brand-dark transition-colors disabled:opacity-40"
                >
                  {saveModel.isPending ? (
                    <><Loader2 size={14} className="animate-spin" /> Saving…</>
                  ) : saved ? (
                    <><CheckCircle2 size={14} /> Saved</>
                  ) : (
                    "Save model"
                  )}
                </button>
              </div>
            </>
          )}
        </div>
      </section>

      {/* ── Connected Accounts ──────────────────────────── */}
      <section>
        <h2 className="text-lg font-semibold mb-4">Connected Accounts</h2>
        <p className="text-sm text-brand-muted mb-5">
          Connect the platforms you want to publish to.
        </p>

        {connected && (
          <div className="bg-green-50 text-green-800 rounded-lg p-3 mb-4 text-sm flex items-center justify-between">
            <span className="flex items-center gap-2">
              <CheckCircle2 size={16} /> LinkedIn account connected.
            </span>
            <button onClick={() => setParams({})} aria-label="Dismiss"><XCircle size={16} /></button>
          </div>
        )}
        {error && (
          <div className="bg-red-50 text-red-700 rounded-lg p-3 mb-4 text-sm flex items-center justify-between">
            <span className="flex items-center gap-2">
              <XCircle size={16} /> Connection failed: {error}
            </span>
            <button onClick={() => setParams({})} aria-label="Dismiss"><XCircle size={16} /></button>
          </div>
        )}

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {PLATFORMS.map((p) => {
            const color = PLATFORM_COLORS[p.key];
            const connectedHere =
              accounts.data?.filter((a) => (a.platform || "").toLowerCase() === p.key) ?? [];
            const isConnected = connectedHere.length > 0;
            return (
              <div
                key={p.key}
                className="group relative bg-white rounded-2xl border border-black/5 shadow-sm hover:shadow-md transition-shadow overflow-hidden flex flex-col"
              >
                <div className="h-1 w-full" style={{ background: color }} />
                <div className="p-5 flex flex-col flex-1">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-3">
                      <div
                        className="w-12 h-12 rounded-xl grid place-items-center shrink-0"
                        style={{ background: `${color}1a`, color }}
                      >
                        <SocialIcon platform={p.key} size={24} />
                      </div>
                      <div className="font-semibold">{PLATFORM_LABELS[p.key]}</div>
                    </div>
                    {isConnected ? (
                      <Badge tone="green" label="Connected" />
                    ) : p.live ? (
                      <Badge tone="blue" label="Available" />
                    ) : (
                      <Badge tone="muted" label="Coming soon" />
                    )}
                  </div>

                  {isConnected ? (
                    <div className="mt-4 flex flex-col gap-2">
                      {connectedHere.map((a) => (
                        <div
                          key={a.id}
                          className="flex items-center gap-3 rounded-xl border border-black/5 bg-brand-paper/60 p-2.5"
                        >
                          {a.profile_picture ? (
                            <img src={a.profile_picture} alt="" className="w-9 h-9 rounded-full object-cover" />
                          ) : (
                            <div
                              className="w-9 h-9 rounded-full grid place-items-center text-white shrink-0"
                              style={{ background: color }}
                            >
                              <SocialIcon platform={p.key} size={16} />
                            </div>
                          )}
                          <div className="flex-1 min-w-0">
                            <div className="font-medium text-sm truncate">{a.account_name}</div>
                            <div className="text-xs text-brand-muted truncate">{a.platform_user_id}</div>
                          </div>
                          <button
                            className="p-1.5 rounded-md text-red-600 hover:bg-red-50 shrink-0"
                            onClick={() => remove.mutate(a.id)}
                            title="Disconnect"
                            aria-label="Disconnect"
                          >
                            <Trash2 size={16} />
                          </button>
                        </div>
                      ))}
                    </div>
                  ) : p.live ? (
                    <button
                      className="mt-5 w-full px-3 py-2 rounded-lg bg-brand text-white text-sm font-medium flex items-center justify-center gap-1.5 hover:bg-brand-dark transition-colors disabled:opacity-50"
                      onClick={() => connect.mutate()}
                      disabled={connect.isPending}
                    >
                      <Link2 size={15} /> {connect.isPending ? "Redirecting…" : "Connect"}
                    </button>
                  ) : (
                    <p className="mt-4 text-sm text-brand-muted">
                      Support for {PLATFORM_LABELS[p.key]} is on the way.
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </section>
    </div>
  );
}
