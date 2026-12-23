"use client";

import { useEffect, useId, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, RefreshCw, Sunrise } from "lucide-react";
import { useLanguage } from "@/context/language-context";
import { weeklyCashService, type BriefGroup } from "@/services/weekly-cash-service";

function inr(value: string) {
  const parts = /^(-?)(\d+)\.(\d{2})$/.exec(value);
  if (!parts) return "—";
  return parts[1] + "₹" + BigInt(parts[2]).toLocaleString("en-IN") + "." + parts[3];
}

function Group({ label, group, kn }: { label: string; group: BriefGroup; kn: boolean }) {
  return (
    <section aria-label={label} className="min-w-0 rounded-lg border border-border bg-card p-3">
      <h5 className="flex flex-wrap items-center justify-between gap-1 font-medium text-muted-foreground">
        {label}<span className="rounded bg-secondary px-1.5 tabular-nums text-foreground">{group.count}</span>
      </h5>
      <p className="mt-1 break-all text-base font-semibold tabular-nums">{inr(group.total_inr)}</p>
      {group.count > 0 ? (
        <ul className="mt-2 divide-y divide-border">
          {group.items.map((item, i) => (
            <li key={i} className="flex flex-wrap items-start justify-between gap-1 py-1.5">
              <div className="min-w-0"><p className="break-all font-medium">{item.ref}</p>
                <time className="text-[11px] text-muted-foreground" dateTime={item.due_date}>{item.due_date}</time>
              </div>
              <span className="break-all tabular-nums">{inr(item.amount_inr)}</span>
            </li>
          ))}
        </ul>
      ) : <p className="mt-2 text-muted-foreground">{kn ? "ಯಾವುದೂ ದಾಖಲಾಗಿಲ್ಲ" : "None recorded"}</p>}
      {group.count > group.items.length && <p className="text-muted-foreground">
        {kn ? "ಮೊದಲ 3 ಮಾತ್ರ. ಒಟ್ಟು ಮೊತ್ತದಲ್ಲಿ ಎಲ್ಲವೂ ಸೇರಿವೆ." : "Earliest 3 shown. Total includes all."}
      </p>}
    </section>
  );
}

export function DailyCashBrief({ businessId }: { businessId: number }) {
  const kn = useLanguage().language === "kn";
  const [expanded, setExpanded] = useState(false);
  const panelId = useId();
  const query = useQuery({
    queryKey: ["weekly-cash-daily-brief", businessId],
    queryFn: () => weeklyCashService.dailyBrief(businessId),
    enabled: expanded,
    staleTime: 0,
    refetchInterval: expanded ? 60000 : false,
    retry: false,
  });
  useEffect(() => {
    const close = () => setExpanded(false);
    window.addEventListener("ursbiz:business-changed", close);
    return () => window.removeEventListener("ursbiz:business-changed", close);
  }, []);
  const data = query.data?.business_id === businessId && !query.isError ? query.data : undefined;
  const warnings = {
    missing: kn ? "ಆರಂಭಿಕ ನಗದು ದಾಖಲಿಸಿ." : "Record an opening balance to see a forecast.",
    stale: kn ? "ಆರಂಭಿಕ ನಗದು ಏಳು ದಿನಗಳಿಗಿಂತ ಹಳೆಯದು. ಹೊಸ ಮೊತ್ತವನ್ನು ದೃಢೀಕರಿಸಿ." : "Opening cash is over seven days old. Confirm a fresh balance.",
    future: kn ? "ಆರಂಭಿಕ ದಿನಾಂಕವನ್ನು ಪರಿಶೀಲಿಸಿ." : "Opening cash is dated in the future. Check the date.",
  };
  return (
    <div className="mt-3 min-w-0 rounded-xl border border-border bg-secondary/20 text-xs text-foreground" data-testid="daily-cash-brief">
      <button type="button" aria-expanded={expanded} aria-controls={panelId} onClick={() => setExpanded(!expanded)}
        className="flex w-full items-center gap-2 rounded-xl px-3 py-3 text-left font-semibold hover:bg-secondary/50">
        <Sunrise aria-hidden className="size-4 text-primary" />
        {kn ? "ಇಂದಿನ ನಗದು ಸ್ಥಿತಿ" : "Today's cash brief"}
        <ChevronDown aria-hidden className={expanded ? "ml-auto size-4 rotate-180" : "ml-auto size-4"} />
      </button>
      <div id={panelId} hidden={!expanded}>
        {expanded && <div className="space-y-3 px-3 pb-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <p className="text-muted-foreground">{data && <>{data.as_of} IST · </>}{kn ? "ಇಂದು ಮತ್ತು ಹಿಂದಿನ ಬಾಕಿಗಳು" : "Due today and overdue"}</p>
            <button type="button" disabled={query.isFetching} onClick={() => void query.refetch()}
              className="flex items-center gap-1.5 rounded-md border border-border bg-card px-2 py-1.5 font-medium disabled:opacity-60">
              <RefreshCw aria-hidden className="size-3" />{kn ? "ನವೀಕರಿಸಿ" : "Refresh brief"}
            </button>
          </div>
          {query.isLoading ? <p role="status">{kn ? "ಲೋಡ್ ಆಗುತ್ತಿದೆ…" : "Loading cash records…"}</p>
            : !data ? <p role="alert">{kn ? "ಮಾಹಿತಿ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ." : "Brief unavailable. Refresh to try again."}</p>
            : <>
              {data.opening_status === "current" && data.closing_inr !== null ? (
                <div className="flex flex-wrap items-baseline justify-between gap-2 rounded-lg bg-secondary/50 px-3 py-2.5">
                  <p>{kn ? "ಇಂದಿನ ಅಂದಾಜು ಅಂತಿಮ ನಗದು" : "Projected close today"} <strong className="break-all tabular-nums">{inr(data.closing_inr)}</strong></p>
                  {data.first_gap ? <p className="break-words font-medium text-rose-700 dark:text-rose-300">
                    {kn ? "ಮೊದಲ ಕೊರತೆ" : "First shortfall"} {inr(data.first_gap.amount)} · {data.first_gap.day}
                  </p> : <p>{kn ? "7 ದಿನಗಳಲ್ಲಿ ಕೊರತೆ ಕಾಣುತ್ತಿಲ್ಲ" : "No shortfall projected in 7 days"}</p>}
                </div>
              ) : data.opening_status !== "current" && <p className="rounded-lg bg-amber-500/10 p-2.5 text-amber-800 dark:text-amber-200">
                {warnings[data.opening_status]} {data.opening_date}
              </p>}
              <div className="grid min-w-0 gap-2 lg:grid-cols-3">
                <Group group={data.payments} kn={kn} label={kn ? "ಪಾವತಿಸಬೇಕಾದ ಮೊತ್ತ" : "Payments due"} />
                <Group group={data.invoices} kn={kn} label={kn ? "ಪರಿಶೀಲಿಸಬೇಕಾದ ಬಿಲ್‌ಗಳು" : "Invoices to check"} />
                <Group group={data.review} kn={kn} label={kn ? "ತಡೆ ಮತ್ತು ಭರವಸೆಗಳು" : "Holds and promises"} />
              </div>
              <p className="leading-relaxed text-muted-foreground">{kn
                ? "ದಾಖಲಾದ ವ್ಯವಹಾರಗಳು ಮಾತ್ರ. ಬಿಲ್‌ಗಳು ಮತ್ತು ಭರವಸೆಗಳನ್ನು ನಗದಿಗೆ ಸೇರಿಸಿಲ್ಲ. ತಡೆ ಇರುವ ಬಿಲ್‌ಗಳನ್ನು ಮೊದಲು ಪರಿಶೀಲಿಸಿ. ಯಾವುದೇ ಸಂದೇಶ ಕಳುಹಿಸಿಲ್ಲ."
                : "Listed records only. Unpaid invoices and promises add no cash. Review holds and promises internally. No messages sent."}</p>
            </>}
        </div>}
      </div>
    </div>
  );
}
