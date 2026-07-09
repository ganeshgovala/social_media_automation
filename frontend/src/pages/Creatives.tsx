import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Link, useParams } from "react-router-dom";
import { ArrowLeft, Sparkles, Image, Type, Check } from "lucide-react";
import { api } from "../lib/api";
import type { Creative } from "../types";

const LAYOUTS = ["corporate", "center", "split", "premium"];

function CreativeCard({ postId, c }: { postId: number; c: Creative }) {
  const qc = useQueryClient();
  const invalidate = () => qc.invalidateQueries({ queryKey: ["creatives", postId] });

  const select = useMutation({
    mutationFn: () => api.selectCreative(postId, c.id),
    onSuccess: invalidate,
  });
  const layout = useMutation({
    mutationFn: (l: string) => api.setCreativeLayout(c.id, l),
    onSuccess: invalidate,
  });

  return (
    <div className={`bg-white rounded-xl border p-3 ${c.selected ? "border-brand" : "border-black/5"}`}>
      {c.image_url ? (
        <img src={c.image_url} alt={c.headline ?? ""} className="w-full rounded-lg aspect-square object-cover" />
      ) : (
        <div className="w-full aspect-square rounded-lg bg-black/5 grid place-items-center text-brand-muted">
          no image
        </div>
      )}
      <div className="mt-2 font-medium text-sm">{c.headline}</div>
      <div className="text-xs text-brand-muted line-clamp-2">{c.caption}</div>
      <div className="flex flex-wrap gap-1 mt-2">
        {LAYOUTS.map((l) => (
          <button
            key={l}
            className={`px-2 py-1 rounded text-xs border ${
              c.layout === l ? "bg-brand text-white border-brand" : "border-black/10"
            }`}
            onClick={() => layout.mutate(l)}
            disabled={layout.isPending}
          >
            {l}
          </button>
        ))}
      </div>
      <button
        className={`mt-3 w-full px-3 py-1.5 rounded-md text-sm flex items-center justify-center gap-1 ${
          c.selected ? "bg-black/10" : "bg-brand text-white"
        }`}
        onClick={() => select.mutate()}
        disabled={select.isPending || c.selected}
      >
        {c.selected ? <><Check size={14} /> Selected</> : "Select"}
      </button>
    </div>
  );
}

export default function Creatives() {
  const { postId } = useParams();
  const id = Number(postId);
  const qc = useQueryClient();
  const creatives = useQuery({
    queryKey: ["creatives", id],
    queryFn: () => api.listCreatives(id),
  });

  const generate = useMutation({
    mutationFn: (mode: "all" | "images" | "copy") => api.generateCreatives(id, mode),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["creatives", id] }),
    onError: () => alert("Creative generation failed. Check the server logs / API keys."),
  });

  return (
    <div>
      <Link to="/drafts" className="text-sm text-brand flex items-center gap-1 w-fit">
        <ArrowLeft size={14} /> Back to Drafts
      </Link>
      <div className="flex items-center justify-between my-4">
        <h1 className="text-2xl font-bold">Creatives</h1>
        <div className="flex gap-2">
          <button
            className="px-3 py-2 rounded-md bg-brand text-white text-sm flex items-center gap-1 disabled:opacity-50"
            onClick={() => generate.mutate("all")}
            disabled={generate.isPending}
          >
            <Sparkles size={16} /> {generate.isPending ? "Generating…" : "Generate 4"}
          </button>
          <button
            className="px-3 py-2 rounded-md border border-black/10 text-sm flex items-center gap-1 disabled:opacity-50"
            onClick={() => generate.mutate("images")}
            disabled={generate.isPending}
          >
            <Image size={16} /> New images
          </button>
          <button
            className="px-3 py-2 rounded-md border border-black/10 text-sm flex items-center gap-1 disabled:opacity-50"
            onClick={() => generate.mutate("copy")}
            disabled={generate.isPending}
          >
            <Type size={16} /> New copy
          </button>
        </div>
      </div>

      {creatives.isLoading && <p>Loading…</p>}
      {creatives.data && creatives.data.length === 0 && (
        <p className="text-brand-muted">No creatives yet — click "Generate 4".</p>
      )}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {creatives.data?.map((c) => (
          <CreativeCard key={c.id} postId={id} c={c} />
        ))}
      </div>
    </div>
  );
}
