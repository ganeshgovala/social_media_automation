import * as XLSX from "xlsx";

export interface ScheduleRow {
  date: string; // YYYY-MM-DD
  topic: string;
}

const pad = (n: number) => String(n).padStart(2, "0");

function toDateStr(v: unknown): string | null {
  if (v == null || v === "") return null;
  if (v instanceof Date && !isNaN(v.getTime())) {
    return `${v.getFullYear()}-${pad(v.getMonth() + 1)}-${pad(v.getDate())}`;
  }
  if (typeof v === "number") {
    // Excel serial date → JS date (Excel epoch 1899-12-30).
    const d = new Date(Math.round((v - 25569) * 86400 * 1000));
    return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())}`;
  }
  const s = String(v).trim();
  if (/^\d{4}-\d{2}-\d{2}/.test(s)) return s.slice(0, 10);
  const parsed = new Date(s);
  if (!isNaN(parsed.getTime())) {
    return `${parsed.getFullYear()}-${pad(parsed.getMonth() + 1)}-${pad(parsed.getDate())}`;
  }
  return null;
}

/** Parse an uploaded .xlsx/.xls/.csv into {date, topic} rows.
 *  Column 1 = date, column 2 = topic. A leading "date/topic" header row is skipped. */
export async function parseScheduleFile(
  file: File,
): Promise<{ rows: ScheduleRow[]; skipped: number }> {
  const buf = await file.arrayBuffer();
  const wb = XLSX.read(buf, { type: "array", cellDates: true });
  const ws = wb.Sheets[wb.SheetNames[0]];
  const raw = XLSX.utils.sheet_to_json(ws, { header: 1, blankrows: false }) as unknown[][];

  const rows: ScheduleRow[] = [];
  let skipped = 0;

  raw.forEach((r, i) => {
    const dateCell = r?.[0];
    const topicCell = r?.[1];
    // Skip an obvious header row.
    if (i === 0 && typeof dateCell === "string" && /date/i.test(dateCell)) return;
    const date = toDateStr(dateCell);
    const topic = topicCell == null ? "" : String(topicCell).trim();
    if (!date || !topic) {
      skipped++;
      return;
    }
    rows.push({ date, topic });
  });

  return { rows, skipped };
}
