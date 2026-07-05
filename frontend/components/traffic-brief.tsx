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

const fmt = (n?: number | null) =>
  typeof n === "number" ? n.toLocaleString("en-US") : "—";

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
          {meta.window.from} → {meta.window.to} · {meta.bucket_count} buckets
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
          {" · "}Quietest{" "}
          <span className="font-medium">{week.quietest_weekday ?? "—"}</span>
        </div>
      )}

      {gaps && (
        <div className="text-sm">
          {gaps.flagged_count === 0 ? (
            <span className="text-muted-foreground">No data-quality flags.</span>
          ) : (
            <span>
              <span className="font-medium">{gaps.flagged_count}</span>{" "}
              day{gaps.flagged_count === 1 ? "" : "s"} worth checking
              {gaps.flagged.length > 0 && (
                <span className="text-muted-foreground">
                  {" "}({gaps.flagged.map((f) => f.date).join(", ")})
                </span>
              )}
            </span>
          )}
        </div>
      )}
    </div>
  );
}
