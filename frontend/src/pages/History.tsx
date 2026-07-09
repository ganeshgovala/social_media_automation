import { useQuery } from "@tanstack/react-query";
import { ExternalLink } from "lucide-react";
import { api } from "../lib/api";
import SocialIcon from "../components/SocialIcon";

export default function History() {
  const posts = useQuery({
    queryKey: ["history"],
    queryFn: () => api.listPosts("published"),
  });

  if (posts.isLoading) return <p>Loading…</p>;
  if (posts.isError || !posts.data)
    return <p className="text-red-600">Failed to load history.</p>;

  return (
    <div>
      <h1 className="text-2xl font-bold mb-6">History</h1>
      {posts.data.length === 0 && <p className="text-brand-muted">No published posts yet.</p>}
      <div className="flex flex-col gap-3">
        {posts.data.map((p) => (
          <div key={p.id} className="bg-white rounded-lg border border-black/5 p-4">
            <div className="flex items-center justify-between">
              <div className="font-medium">{p.topic || "Untitled"}</div>
              <div className="text-xs text-brand-muted">
                {p.published_time ? new Date(p.published_time).toLocaleString() : ""}
              </div>
            </div>
            <div className="text-sm text-brand-muted line-clamp-2 mt-1">{p.content}</div>
            {p.external_url && (
              <a
                href={p.external_url}
                target="_blank"
                rel="noreferrer"
                className="text-xs text-brand mt-2 inline-flex items-center gap-1"
              >
                <SocialIcon platform="linkedin" size={12} /> View on LinkedIn
                <ExternalLink size={12} />
              </a>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
