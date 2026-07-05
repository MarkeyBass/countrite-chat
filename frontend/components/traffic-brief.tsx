"use client";

import { cn } from "@/lib/utils";

type Brief = {
  error?: string;
  detail?: string;
  meta?: {
    location_id: number;
    window?: { from: string; to: string; days: number };
    granularity?: string;
    bucket_count?: number;
  };
  reconciliation?: {
    total_count_in: number;
    total_count_out: number;
    exit_capture_rate: number | null;
  };
  data_gaps?: {
    flagged_count: number;
    flagged: { date: string }[];
  };
  weekly_pattern?: {
    busiest_weekday: string | null;
    quietest_weekday: string | null;
  };
};

const fmt = (n?: number | null) => (typeof n === "number" ? n.toLocaleString("en-US") : "—");

// ISO "2026-04-08" -> Israeli format "08/04/2026" (day/month/year).
// Plain string split, so no timezone shifting.
const fmtDate = (iso?: string) => {
  const parts = iso?.split("-");
  if (!parts || parts.length !== 3) return iso ?? "—";
  const [y, m, d] = parts;
  return `${d}/${m}/${y}`;
};

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex flex-col">
      <span className="text-xs text-muted-foreground">{label}</span>
      <span className="text-lg font-medium tabular-nums">{value}</span>
    </div>
  );
}

export function TrafficBrief({ brief }: { brief?: Brief }) {
  if (!brief || brief.error) {
    return (
      <div className="max-w-[500px] rounded-2xl ring-1 ring-border bg-muted/40 p-4 text-sm text-muted-foreground">
        {brief?.error
          ? `Couldn't load the traffic brief (${brief.error}). ${brief.detail ?? ""}`
          : "No traffic brief available."}
      </div>
    );
  }

  const { meta, reconciliation: rec, data_gaps: gaps, weekly_pattern: week } = brief;
  const exit =
    rec && typeof rec.exit_capture_rate === "number"
      ? `${Math.round(rec.exit_capture_rate * 100)}%`
      : "—";

  return (
    <div className="flex max-w-[500px] flex-col gap-3 rounded-2xl ring-1 ring-border bg-muted/40 p-4">
      <div className="flex items-baseline justify-between">
        <span className="font-medium">Foot-traffic brief</span>
        <span className="text-xs text-muted-foreground">
          Site {meta?.location_id} · {meta?.window?.days}d · {meta?.granularity}
        </span>
      </div>

      {meta?.window && (
        <div className="text-xs text-muted-foreground">
          <span className="rounded-md bg-amber-500/10 px-2 py-0.5 text-xs font-medium tabular-nums text-amber-500 ring-1 ring-inset ring-amber-500/20">
            {fmtDate(meta.window.from)}
          </span>{" "}
          →{" "}
          <span className="rounded-md bg-amber-500/10 px-2 py-0.5 text-xs font-medium tabular-nums text-amber-500 ring-1 ring-inset ring-amber-500/20">
            {fmtDate(meta.window.to)}
          </span>{" "}
          ·{" "}
          <span className="text-white text-sm">
            {meta.bucket_count}
          </span>{" "}
          <span className="text-white text-sm">
            buckets
          </span>
        </div>
      )}

      <div className="grid grid-cols-3 gap-3">
        <Stat label="Entries" value={fmt(rec?.total_count_in)} />
        <Stat label="Exits" value={fmt(rec?.total_count_out)} />
        <Stat label="Exit-capture" value={exit} />
      </div>

      {week && (week.busiest_weekday || week.quietest_weekday) && (
        <div className="text-sm">
          Busiest <span className="font-medium">{week.busiest_weekday ?? "—"}</span>
          {" · "}Quietest <span className="font-medium">{week.quietest_weekday ?? "—"}</span>
        </div>
      )}

      {gaps && (
        <div className="border-t border-border/60 pt-3 text-sm">
          {gaps.flagged_count === 0 ? (
            <div className="flex items-center gap-1.5 text-muted-foreground">
              <span className="size-1.5 rounded-full bg-emerald-500" />
              No data-quality flags.
            </div>
          ) : (
            <div className="flex flex-col gap-2">
              <div className="flex items-center gap-1.5">
                <span className="size-1.5 rounded-full bg-amber-500" />
                <span>
                  <span className="font-medium">{gaps.flagged_count}</span> day
                  {gaps.flagged_count === 1 ? "" : "s"} worth checking
                </span>
              </div>
              {gaps.flagged.length > 0 && (
                <div className="flex flex-wrap gap-1.5">
                  {gaps.flagged.map((f) => (
                    <span
                      key={f.date}
                      className="rounded-md bg-amber-500/10 px-2 py-0.5 text-xs font-medium tabular-nums text-amber-500 ring-1 ring-inset ring-amber-500/20"
                    >
                      {fmtDate(f.date)}
                    </span>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
