import { useEffect, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useNavigate, useParams } from "react-router-dom";
import { ArrowLeft, Send, Trash2, Sparkles, Check, Save, Settings2 } from "lucide-react";
import { api } from "../lib/api";

export default function DraftDetail() {
  const { id } = useParams();
  const pid = Number(id);
  const nav = useNavigate();
  const qc = useQueryClient();

  const post = useQuery({ queryKey: ["post", pid], queryFn: () => api.getPost(pid) });
  const creatives = useQuery({
    queryKey: ["creatives", pid],
    queryFn: () => api.listCreatives(pid),
  });

  const [topic, setTopic] = useState("");
  const [content, setContent] = useState("");
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    if (post.data && !loaded) {
      setTopic(post.data.topic ?? "");
      setContent(post.data.content ?? "");
      setLoaded(true);
    }
  }, [post.data, loaded]);

  const dirty =
    !!post.data && (topic !== (post.data.topic ?? "") || content !== (post.data.content ?? ""));

  const save = useMutation({
    mutationFn: () => api.editPost(pid, { topic, content }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["post", pid] });
      qc.invalidateQueries({ queryKey: ["drafts"] });
    },
  });

  const publish = useMutation({
    mutationFn: () => api.publishNow(pid),
    onSuccess: (res) => {
      qc.invalidateQueries({ queryKey: ["drafts"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      if (res.published) nav("/history");
      else alert(`Publish failed: ${res.error}`);
    },
    onError: () => alert("Publish request failed."),
  });

  const remove = useMutation({
    mutationFn: () => api.deletePost(pid),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["drafts"] });
      qc.invalidateQueries({ queryKey: ["dashboard"] });
      nav("/drafts");
    },
  });

  const select = useMutation({
    mutationFn: (creativeId: number) => api.selectCreative(pid, creativeId),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["creatives", pid] });
      qc.invalidateQueries({ queryKey: ["post", pid] });
      qc.invalidateQueries({ queryKey: ["drafts"] });
    },
  });

  const generate = useMutation({
    mutationFn: () => api.generateCreatives(pid, "all"),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["creatives", pid] }),
    onError: () => alert("Creative generation failed. Check the server logs / API keys."),
  });

  if (post.isLoading) return <p>Loading…</p>;
  if (post.isError || !post.data) return <p className="text-red-600">Draft not found.</p>;

  return (
    <div>
      <Link to="/drafts" className="text-sm text-brand flex items-center gap-1 w-fit mb-4">
        <ArrowLeft size={14} /> Back to Drafts
      </Link>

      <div className="flex flex-col lg:flex-row gap-6">
        {/* LEFT: actions + image selection */}
        <aside className="lg:w-80 shrink-0 flex flex-col gap-4">
          <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-4 flex flex-col gap-2">
            <button
              className="w-full px-3 py-2.5 rounded-lg bg-brand text-white text-sm font-medium flex items-center justify-center gap-1.5 hover:bg-brand-dark transition-colors disabled:opacity-50"
              onClick={() => publish.mutate()}
              disabled={publish.isPending}
            >
              <Send size={16} /> {publish.isPending ? "Publishing…" : "Post now"}
            </button>
            <button
              className="w-full px-3 py-2.5 rounded-lg border border-red-200 text-red-600 text-sm font-medium flex items-center justify-center gap-1.5 hover:bg-red-50 disabled:opacity-50"
              onClick={() => remove.mutate()}
              disabled={remove.isPending}
            >
              <Trash2 size={16} /> Delete
            </button>
          </div>

          <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-4">
            <div className="flex items-center justify-between mb-3">
              <h2 className="font-semibold text-sm">Image</h2>
              <Link
                to={`/posts/${pid}/creatives`}
                className="text-xs text-brand flex items-center gap-1"
                title="Manage creatives (layouts, regenerate)"
              >
                <Settings2 size={13} /> Manage
              </Link>
            </div>

            {creatives.isLoading && <p className="text-sm text-brand-muted">Loading…</p>}

            {creatives.data && creatives.data.length === 0 && (
              <div className="text-center py-4">
                <p className="text-sm text-brand-muted mb-3">No creatives yet.</p>
                <button
                  className="px-3 py-2 rounded-lg bg-brand text-white text-sm font-medium inline-flex items-center gap-1.5 hover:bg-brand-dark disabled:opacity-50"
                  onClick={() => generate.mutate()}
                  disabled={generate.isPending}
                >
                  <Sparkles size={15} /> {generate.isPending ? "Generating…" : "Generate 4"}
                </button>
              </div>
            )}

            {creatives.data && creatives.data.length > 0 && (
              <div className="grid grid-cols-2 gap-2">
                {creatives.data.map((c) => (
                  <button
                    key={c.id}
                    onClick={() => select.mutate(c.id)}
                    disabled={select.isPending}
                    className={`relative rounded-lg overflow-hidden border-2 transition-colors ${
                      c.selected ? "border-brand" : "border-transparent hover:border-black/10"
                    }`}
                    title={c.selected ? "Selected" : "Use this image"}
                  >
                    {c.image_url ? (
                      <img src={c.image_url} alt={c.headline ?? ""} className="w-full aspect-square object-cover" />
                    ) : (
                      <div className="w-full aspect-square bg-black/5" />
                    )}
                    {c.selected && (
                      <span className="absolute top-1 right-1 bg-brand text-white rounded-full p-0.5">
                        <Check size={12} />
                      </span>
                    )}
                  </button>
                ))}
              </div>
            )}
          </div>
        </aside>

        {/* RIGHT: editable content (default) */}
        <section className="flex-1 min-w-0">
          <div className="bg-white rounded-2xl border border-black/5 shadow-sm p-5">
            <label className="block text-xs font-medium text-brand-muted mb-1">Topic</label>
            <input
              className="w-full border border-black/10 rounded-lg p-2.5 text-sm mb-4 focus:outline-none focus:ring-2 focus:ring-brand/30"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
            />

            <label className="block text-xs font-medium text-brand-muted mb-1">Content</label>
            <textarea
              className="w-full h-[55vh] resize-none border border-black/10 rounded-lg p-3 text-sm leading-relaxed focus:outline-none focus:ring-2 focus:ring-brand/30"
              value={content}
              onChange={(e) => setContent(e.target.value)}
            />

            <div className="flex items-center gap-3 mt-4">
              <button
                className="px-4 py-2 rounded-lg bg-brand text-white text-sm font-medium flex items-center gap-1.5 hover:bg-brand-dark disabled:opacity-50"
                onClick={() => save.mutate()}
                disabled={save.isPending || !dirty}
              >
                <Save size={16} /> {save.isPending ? "Saving…" : "Save changes"}
              </button>
              {dirty && <span className="text-xs text-brand-muted">Unsaved changes</span>}
              {!dirty && save.isSuccess && <span className="text-xs text-green-700">Saved</span>}
            </div>
          </div>
        </section>
      </div>
    </div>
  );
}
