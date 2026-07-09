import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, XCircle, Link2, Trash2 } from "lucide-react";
import { api } from "../lib/api";
import SocialIcon, {
  PLATFORM_COLORS,
  PLATFORM_LABELS,
  type Platform,
} from "../components/SocialIcon";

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

export default function Accounts() {
  const qc = useQueryClient();
  const [params, setParams] = useSearchParams();
  const accounts = useQuery({ queryKey: ["accounts"], queryFn: api.listAccounts });

  const connect = useMutation({
    mutationFn: api.linkedinAuthorize,
    onSuccess: (res) => {
      if (!res.configured) {
        alert("LinkedIn is not configured. Set LINKEDIN_CLIENT_ID / SECRET / REDIRECT_URI in .env.");
        return;
      }
      window.location.href = res.auth_url; // full-page nav to LinkedIn
    },
  });

  const remove = useMutation({
    mutationFn: (id: number) => api.deleteAccount(id),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["accounts"] }),
  });

  const connected = params.get("connected");
  const error = params.get("error");

  return (
    <div>
      <h1 className="text-2xl font-bold mb-1">Accounts</h1>
      <p className="text-brand-muted mb-6">Connect the platforms you want to publish to.</p>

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

      {/* Platform cards — a connected account renders inside its own platform card */}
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
              {/* colored accent strip */}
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
    </div>
  );
}
