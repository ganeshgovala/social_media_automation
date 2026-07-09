import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { FileText, ArrowRight } from "lucide-react";
import { api } from "../lib/api";
import { creativeWebUrl } from "../lib/creativeUrl";

export default function Drafts() {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["drafts"],
    queryFn: () => api.listPosts("draft"),
  });

  if (isLoading) return <p>Loading…</p>;
  if (isError || !data) return <p className="text-red-600">Failed to load drafts.</p>;

  return (
    <div>
      <h1 className="text-2xl font-bold mb-1">Drafts</h1>
      <p className="text-brand-muted mb-6">
        {data.length} draft{data.length === 1 ? "" : "s"} ready to review and publish.
      </p>

      {data.length === 0 ? (
        <p className="text-brand-muted">No drafts yet — generate one from the Generate page.</p>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-5">
          {data.map((p) => {
            const img = creativeWebUrl(p.selected_creative_path);
            return (
              <div
                key={p.id}
                className="flex flex-col bg-white rounded-2xl border border-black/5 shadow-sm hover:shadow-md transition-shadow overflow-hidden"
              >
                {img ? (
                  <img src={img} alt="" className="w-full h-40 object-cover" />
                ) : (
                  <div className="w-full h-40 grid place-items-center bg-gradient-to-br from-brand/10 to-brand/5 text-brand/40">
                    <FileText size={36} />
                  </div>
                )}

                <div className="p-4 flex flex-col flex-1">
                  <div className="flex items-start gap-2 mb-2">
                    <h3 className="font-semibold text-sm flex-1 line-clamp-2" title={p.topic ?? undefined}>
                      {p.topic || "Untitled"}
                    </h3>
                    <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-black/5 text-brand-muted shrink-0">
                      Draft
                    </span>
                  </div>

                  <p className="text-sm text-brand-muted line-clamp-3 flex-1">{p.content}</p>

                  <Link
                    to={`/drafts/${p.id}`}
                    className="mt-4 w-full px-3 py-2 rounded-lg bg-brand text-white text-sm font-medium flex items-center justify-center gap-1.5 hover:bg-brand-dark transition-colors"
                  >
                    Open <ArrowRight size={15} />
                  </Link>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
