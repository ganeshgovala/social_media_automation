import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useNavigate } from "react-router-dom";
import {
  ChevronLeft,
  ChevronRight,
  CalendarDays,
  GripVertical,
  Clock,
  X,
  Upload,
  FileSpreadsheet,
} from "lucide-react";
import { api } from "../lib/api";
import { parseScheduleFile, type ScheduleRow } from "../lib/parseSchedule";
import type { Post } from "../types";

const WEEKDAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
const pad = (n: number) => String(n).padStart(2, "0");
const dayKey = (d: Date) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;

type Pending = { id: number; dateKey: string; time: string };

function PostChip({ post, time }: { post: Post; time: string }) {
  const navigate = useNavigate();
  return (
    <div
      draggable
      onDragStart={(e) => {
        e.dataTransfer.setData("text/plain", String(post.id));
        e.dataTransfer.setData("application/x-time", time);
        e.dataTransfer.effectAllowed = "move";
      }}
      onClick={() => navigate(`/drafts/${post.id}`)}
      className="group cursor-grab active:cursor-grabbing rounded-md bg-brand/10 hover:bg-brand/20 text-brand text-xs px-1.5 py-1 flex items-center gap-1"
      title={post.topic ?? undefined}
    >
      <GripVertical size={11} className="opacity-50 shrink-0" />
      <span className="font-medium shrink-0">{time}</span>
      <span className="truncate">{post.topic || "Untitled"}</span>
    </div>
  );
}

export default function Calendar() {
  const qc = useQueryClient();
  const [view, setView] = useState(() => {
    const n = new Date();
    return new Date(n.getFullYear(), n.getMonth(), 1);
  });
  const [pending, setPending] = useState<Pending | null>(null);
  const [showUpload, setShowUpload] = useState(false);
  const [parsed, setParsed] = useState<{ rows: ScheduleRow[]; skipped: number } | null>(null);
  const [parseErr, setParseErr] = useState<string | null>(null);

  const scheduled = useQuery({
    queryKey: ["posts", "approved"],
    queryFn: () => api.listPosts("approved"),
  });
  const drafts = useQuery({ queryKey: ["drafts"], queryFn: () => api.listPosts("draft") });

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ["posts", "approved"] });
    qc.invalidateQueries({ queryKey: ["drafts"] });
    qc.invalidateQueries({ queryKey: ["dashboard"] });
  };

  const reschedule = useMutation({
    mutationFn: ({ id, scheduled_time }: { id: number; scheduled_time: string }) =>
      api.schedulePost(id, scheduled_time),
    onSuccess: invalidate,
    onError: () => alert("Couldn't reschedule that post."),
  });

  const unschedule = useMutation({
    mutationFn: (id: number) => api.unschedulePost(id),
    onSuccess: invalidate,
    onError: () => alert("Couldn't unschedule that post."),
  });

  const bulk = useMutation({
    mutationFn: (rows: ScheduleRow[]) => api.bulkSchedule(rows),
    onSuccess: (res) => {
      invalidate();
      setShowUpload(false);
      setParsed(null);
      setParseErr(null);
      alert(
        `Scheduled ${res.scheduled} post${res.scheduled === 1 ? "" : "s"}.` +
          (res.drafts ? ` ${res.drafts} saved as draft (content generation failed).` : "") +
          (res.failed ? ` ${res.failed} row(s) skipped (bad date or empty topic).` : ""),
      );
    },
    onError: () => alert("Upload failed. Check the file and try again."),
  });

  const onFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setParseErr(null);
    setParsed(null);
    try {
      const result = await parseScheduleFile(file);
      if (result.rows.length === 0) {
        setParseErr("No valid rows found. Make sure column 1 is a date and column 2 is a topic.");
        return;
      }
      setParsed(result);
    } catch {
      setParseErr("Couldn't read that file. Use .xlsx, .xls, or .csv.");
    }
  };

  const closeUpload = () => {
    setShowUpload(false);
    setParsed(null);
    setParseErr(null);
  };

  const year = view.getFullYear();
  const month = view.getMonth();
  const startWeekday = new Date(year, month, 1).getDay();
  const daysInMonth = new Date(year, month + 1, 0).getDate();
  const rows = Math.ceil((startWeekday + daysInMonth) / 7);
  const start = new Date(year, month, 1 - startWeekday);
  const cells: Date[] = Array.from({ length: rows * 7 }, (_, i) => {
    const d = new Date(start);
    d.setDate(start.getDate() + i);
    return d;
  });

  const byDay: Record<string, Post[]> = {};
  scheduled.data?.forEach((p) => {
    if (!p.scheduled_time) return;
    const k = p.scheduled_time.slice(0, 10);
    (byDay[k] ||= []).push(p);
  });

  const todayKey = dayKey(new Date());

  // Drop on a day → open the time picker (instead of silently using 09:00).
  const onDropDay = (e: React.DragEvent, day: Date) => {
    e.preventDefault();
    const id = Number(e.dataTransfer.getData("text/plain"));
    if (!id) return;
    const time = e.dataTransfer.getData("application/x-time") || "09:00";
    setPending({ id, dateKey: dayKey(day), time });
  };

  // Drop on the rail → unschedule back to draft.
  const onDropRail = (e: React.DragEvent) => {
    e.preventDefault();
    const id = Number(e.dataTransfer.getData("text/plain"));
    if (id) unschedule.mutate(id);
  };

  const confirmPending = () => {
    if (!pending) return;
    reschedule.mutate({
      id: pending.id,
      scheduled_time: `${pending.dateKey}T${pending.time}:00`,
    });
    setPending(null);
  };

  const prettyDate = (key: string) => {
    const [y, m, d] = key.split("-").map(Number);
    return new Date(y, m - 1, d).toLocaleDateString(undefined, {
      weekday: "long",
      month: "long",
      day: "numeric",
    });
  };

  return (
    <div>
      <h1 className="text-2xl font-bold mb-1">Calendar</h1>
      <p className="text-brand-muted mb-6">
        Drag posts between dates to reschedule (pick a time on drop). Drag a draft from the right
        onto a day to schedule it — or drag a scheduled post back to the rail to unschedule.
      </p>

      <div className="flex flex-col xl:flex-row gap-6">
        {/* Calendar */}
        <div className="flex-1 min-w-0">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <CalendarDays size={20} className="text-brand" />
              <h2 className="text-lg font-semibold">
                {view.toLocaleString(undefined, { month: "long", year: "numeric" })}
              </h2>
            </div>
            <div className="flex items-center gap-2">
              <button
                className="px-3 py-1.5 rounded-lg bg-brand text-white text-sm font-medium flex items-center gap-1.5 hover:bg-brand-dark"
                onClick={() => setShowUpload(true)}
              >
                <Upload size={15} /> Upload data
              </button>
              <button
                className="px-3 py-1.5 rounded-lg border border-black/10 text-sm hover:bg-black/5"
                onClick={() => setView(new Date(new Date().getFullYear(), new Date().getMonth(), 1))}
              >
                Today
              </button>
              <button
                className="w-9 h-9 grid place-items-center rounded-lg border border-black/10 hover:bg-black/5"
                onClick={() => setView(new Date(year, month - 1, 1))}
                aria-label="Previous month"
              >
                <ChevronLeft size={18} />
              </button>
              <button
                className="w-9 h-9 grid place-items-center rounded-lg border border-black/10 hover:bg-black/5"
                onClick={() => setView(new Date(year, month + 1, 1))}
                aria-label="Next month"
              >
                <ChevronRight size={18} />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-7 gap-px bg-black/5 rounded-2xl overflow-hidden border border-black/5">
            {WEEKDAYS.map((w) => (
              <div key={w} className="bg-white text-center text-xs font-semibold text-brand-muted py-2">
                {w}
              </div>
            ))}
            {cells.map((d) => {
              const key = dayKey(d);
              const inMonth = d.getMonth() === month;
              const isToday = key === todayKey;
              const posts = byDay[key] ?? [];
              return (
                <div
                  key={key}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => onDropDay(e, d)}
                  className={`bg-white min-h-[130px] p-2 flex flex-col gap-1 ${
                    inMonth ? "" : "bg-brand-paper/40 text-brand-muted"
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span
                      className={`text-xs font-medium grid place-items-center w-6 h-6 rounded-full ${
                        isToday ? "bg-brand text-white" : ""
                      }`}
                    >
                      {d.getDate()}
                    </span>
                  </div>
                  <div className="flex flex-col gap-1 overflow-auto">
                    {posts.map((p) => (
                      <PostChip key={p.id} post={p} time={(p.scheduled_time ?? "").slice(11, 16) || "09:00"} />
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Unscheduled drafts rail (also an unschedule drop target) */}
        <aside className="xl:w-72 shrink-0">
          <div
            className="bg-white rounded-2xl border border-black/5 shadow-sm p-4"
            onDragOver={(e) => e.preventDefault()}
            onDrop={onDropRail}
          >
            <h2 className="font-semibold text-sm mb-1">Unscheduled drafts</h2>
            <p className="text-xs text-brand-muted mb-3">Drop a scheduled post here to unschedule.</p>
            {drafts.isLoading && <p className="text-sm text-brand-muted">Loading…</p>}
            {drafts.data && drafts.data.length === 0 && (
              <p className="text-sm text-brand-muted">No drafts to schedule.</p>
            )}
            <div className="flex flex-col gap-2 min-h-[60px]">
              {drafts.data?.map((p) => (
                <div
                  key={p.id}
                  draggable
                  onDragStart={(e) => {
                    e.dataTransfer.setData("text/plain", String(p.id));
                    e.dataTransfer.setData("application/x-time", "09:00");
                    e.dataTransfer.effectAllowed = "move";
                  }}
                  className="cursor-grab active:cursor-grabbing rounded-lg border border-black/10 p-2.5 text-sm flex items-start gap-2 hover:border-brand"
                  title={p.topic ?? undefined}
                >
                  <GripVertical size={14} className="text-brand-muted mt-0.5 shrink-0" />
                  <span className="line-clamp-2">{p.topic || "Untitled"}</span>
                </div>
              ))}
            </div>
          </div>
        </aside>
      </div>

      {/* Time picker modal */}
      {pending && (
        <div
          className="fixed inset-0 bg-black/30 grid place-items-center z-50 p-4"
          onClick={() => setPending(null)}
        >
          <div
            className="bg-white rounded-2xl shadow-xl w-full max-w-sm p-5"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold flex items-center gap-2">
                <Clock size={18} className="text-brand" /> Schedule time
              </h3>
              <button onClick={() => setPending(null)} aria-label="Close" className="text-brand-muted">
                <X size={18} />
              </button>
            </div>
            <p className="text-sm text-brand-muted mb-3">{prettyDate(pending.dateKey)}</p>
            <input
              type="time"
              className="w-full border border-black/10 rounded-lg px-3 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-brand/30"
              value={pending.time}
              onChange={(e) => setPending({ ...pending, time: e.target.value })}
              autoFocus
            />
            <div className="flex gap-2 mt-5">
              <button
                className="flex-1 px-4 py-2 rounded-lg bg-brand text-white text-sm font-medium hover:bg-brand-dark"
                onClick={confirmPending}
              >
                Schedule
              </button>
              <button
                className="px-4 py-2 rounded-lg border border-black/10 text-sm hover:bg-black/5"
                onClick={() => setPending(null)}
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Upload data modal */}
      {showUpload && (
        <div className="fixed inset-0 bg-black/30 grid place-items-center z-50 p-4" onClick={closeUpload}>
          <div
            className="bg-white rounded-2xl shadow-xl w-full max-w-lg p-6 max-h-[90vh] overflow-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-semibold flex items-center gap-2">
                <FileSpreadsheet size={18} className="text-brand" /> Upload schedule
              </h3>
              <button onClick={closeUpload} aria-label="Close" className="text-brand-muted">
                <X size={18} />
              </button>
            </div>

            {/* Instructions */}
            <div className="rounded-xl bg-brand-paper/60 border border-black/5 p-4 text-sm mb-4">
              <p className="font-medium mb-2">File format</p>
              <ul className="list-disc pl-5 space-y-1 text-brand-muted">
                <li>Accepted: <code>.xlsx</code>, <code>.xls</code>, or <code>.csv</code></li>
                <li><strong>Column 1 — Date</strong> (e.g. <code>2026-07-15</code>)</li>
                <li><strong>Column 2 — Topic</strong> (what the post should be about)</li>
                <li>A header row (<code>Date</code> / <code>Topic</code>) is optional — it's skipped automatically.</li>
              </ul>
              <p className="mt-3 text-brand-muted">
                Each row becomes a post scheduled at <strong>9:00 AM</strong> on that date, with the
                content AI-generated from the topic. Up to 60 rows per upload.
              </p>
              <div className="mt-3 text-xs bg-white border border-black/5 rounded-lg p-2 font-mono">
                Date,Topic<br />
                2026-07-15,Why voice AI adoption is accelerating<br />
                2026-07-17,Lessons from scaling an AI agent product
              </div>
            </div>

            <label className="block">
              <span className="text-sm font-medium">Choose file</span>
              <input
                type="file"
                accept=".xlsx,.xls,.csv"
                onChange={onFile}
                className="mt-1 block w-full text-sm file:mr-3 file:rounded-lg file:border-0 file:bg-brand file:text-white file:px-3 file:py-2 file:text-sm file:font-medium"
              />
            </label>

            {parseErr && <p className="text-red-600 text-sm mt-3">{parseErr}</p>}

            {parsed && (
              <div className="mt-4">
                <p className="text-sm font-medium mb-2">
                  {parsed.rows.length} row{parsed.rows.length === 1 ? "" : "s"} ready
                  {parsed.skipped > 0 && (
                    <span className="text-brand-muted font-normal"> · {parsed.skipped} skipped</span>
                  )}
                </p>
                <div className="border border-black/5 rounded-lg overflow-hidden max-h-48 overflow-y-auto">
                  <table className="w-full text-sm">
                    <thead className="bg-black/5 text-left sticky top-0">
                      <tr>
                        <th className="p-2 w-32">Date</th>
                        <th className="p-2">Topic</th>
                      </tr>
                    </thead>
                    <tbody>
                      {parsed.rows.slice(0, 8).map((r, i) => (
                        <tr key={i} className="border-t border-black/5">
                          <td className="p-2 whitespace-nowrap">{r.date}</td>
                          <td className="p-2 truncate">{r.topic}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {parsed.rows.length > 8 && (
                  <p className="text-xs text-brand-muted mt-1">…and {parsed.rows.length - 8} more</p>
                )}
              </div>
            )}

            <div className="flex gap-2 mt-5">
              <button
                className="flex-1 px-4 py-2 rounded-lg bg-brand text-white text-sm font-medium flex items-center justify-center gap-1.5 hover:bg-brand-dark disabled:opacity-50"
                onClick={() => parsed && bulk.mutate(parsed.rows)}
                disabled={!parsed || bulk.isPending}
              >
                <Upload size={15} />
                {bulk.isPending
                  ? "Generating & scheduling…"
                  : parsed
                    ? `Schedule ${parsed.rows.length} post${parsed.rows.length === 1 ? "" : "s"}`
                    : "Schedule"}
              </button>
              <button
                className="px-4 py-2 rounded-lg border border-black/10 text-sm hover:bg-black/5"
                onClick={closeUpload}
              >
                Cancel
              </button>
            </div>
            {bulk.isPending && (
              <p className="text-xs text-brand-muted mt-2">
                Generating content for each topic — this can take a minute for many rows.
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
