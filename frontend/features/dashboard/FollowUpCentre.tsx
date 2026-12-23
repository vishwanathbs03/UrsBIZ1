"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useLanguage } from "@/context/language-context";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { weeklyCashService, type FollowUpRow } from "@/services/weekly-cash-service";

const filters = ["all", "check", "hold", "promise", "pending", "later"] as const;
type Filter = typeof filters[number];
const pageSize = 6;
function paise(row: FollowUpRow) {
  return BigInt(row.balance.replace(".", ""));
}
function money(value: bigint) {
  return "₹" + (value / BigInt(100)).toLocaleString("en-IN") + "." + String(value % BigInt(100)).padStart(2, "0");
}

export function FollowUpCentre({ businessId, locked, selectInvoice }: {
  businessId: number; locked: boolean; selectInvoice: (ref: string) => void;
}) {
  const kn = useLanguage().language === "kn";
  const t = (en: string, ka: string) => kn ? ka : en;
  const [filter, setFilter] = useState<Filter>("all");
  const [search, setSearch] = useState("");
  const [limit, setLimit] = useState(pageSize);
  const query = useQuery({
    queryKey: ["weekly-cash-centre", businessId],
    queryFn: () => weeklyCashService.followUpCentre(businessId),
    retry: false, staleTime: 0, refetchInterval: 60000,
  });
  const data = !query.isError && query.data?.business_id === businessId ? query.data : undefined;
  const term = search.trim().toLowerCase();
  const matches = (data?.rows ?? []).filter(r => !term || r.ref.toLowerCase().includes(term)
    || r.buyer_code?.toLowerCase().includes(term));
  const rows = matches.filter(r => filter === "all" || r.group === filter);
  const labels = {
    all: t("All open", "ಎಲ್ಲ ಬಾಕಿಗಳು"), check: t("Due for check", "ಪರಿಶೀಲಿಸಬೇಕಾದವು"),
    hold: t("On hold", "ತಡೆಹಿಡಿದವು"), promise: t("Promises", "ಭರವಸೆಗಳು"),
    pending: t("In review", "ಪರಿಶೀಲನೆಯಲ್ಲಿದೆ"), later: t("Upcoming", "ಮುಂದಿನವು"),
  };
  function next(row: FollowUpRow, today: string) {
    switch (row.group) {
      case "hold":
        if (row.review === "DISPUTED") return t("Resolve the dispute internally.", "ವಿವಾದವನ್ನು ಆಂತರಿಕವಾಗಿ ಪರಿಹರಿಸಿ.");
        if (row.review === "PAID_CLAIM_UNMATCHED") return t("Match the payment claim to a receipt.", "ಪಾವತಿಯನ್ನು ರಸೀದಿಯೊಂದಿಗೆ ಪರಿಶೀಲಿಸಿ.");
        return t("Check the invoice status internally.", "ಬಿಲ್ ಸ್ಥಿತಿಯನ್ನು ಆಂತರಿಕವಾಗಿ ಪರಿಶೀಲಿಸಿ.");
      case "promise":
        if (!row.promise) return t("Verify the missing promise date.", "ಭರವಸೆಯ ದಿನಾಂಕ ಪರಿಶೀಲಿಸಿ.");
        return (row.promise < today ? t("Promise date passed. Check receipts.", "ದಿನಾಂಕ ಕಳೆದಿದೆ. ರಸೀದಿ ಪರಿಶೀಲಿಸಿ.")
          : t("Check the promised payment on", "ಭರವಸೆಯ ಪಾವತಿ ಪರಿಶೀಲಿಸಿ")) + " " + row.promise;
      case "pending": return t("Check the existing draft below.", "ಕೆಳಗಿನ ಕರಡನ್ನು ಪರಿಶೀಲಿಸಿ.");
      case "later": return t("Wait until the due date.", "ಪಾವತಿ ದಿನಾಂಕದವರೆಗೆ ಕಾಯಿರಿ.");
      case "check": return t("Check recent receipts before drafting.", "ಕರಡು ಬರೆಯುವ ಮೊದಲು ರಸೀದಿ ಪರಿಶೀಲಿಸಿ.");
    }
  }
  return (
    <section data-testid="follow-up-centre" className="min-w-0 space-y-3 rounded-xl border border-border bg-card p-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="font-semibold">{t("Customer follow-up centre", "ಗ್ರಾಹಕರ ಬಾಕಿ ಪರಿಶೀಲನೆ")}</h4>
          <p className="mt-1 text-muted-foreground">{data?.as_of} IST · {t("Internal checks only. No messages sent.", "ಆಂತರಿಕ ಪರಿಶೀಲನೆ ಮಾತ್ರ. ಸಂದೇಶ ಕಳುಹಿಸಿಲ್ಲ.")}</p>
        </div>
        <Button type="button" variant="outline" size="sm" disabled={query.isFetching} onClick={() => void query.refetch()}>
          {t("Refresh list", "ನವೀಕರಿಸಿ")}
        </Button>
      </div>
      {!data ? query.isLoading ? <p role="status">{t("Loading invoices…", "ಲೋಡ್ ಆಗುತ್ತಿದೆ…")}</p>
        : <p role="alert">{t("List unavailable. Try refreshing.", "ಪಟ್ಟಿ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.")}</p> : <>
        <Input type="search" value={search} onChange={e => { setSearch(e.target.value); setLimit(pageSize); }}
          aria-label={t("Find invoice or buyer code", "ಬಿಲ್ ಅಥವಾ ಖರೀದಿದಾರರ ಕೋಡ್ ಹುಡುಕಿ")}
          placeholder={t("Find invoice or buyer code", "ಬಿಲ್ ಅಥವಾ ಖರೀದಿದಾರರ ಕೋಡ್ ಹುಡುಕಿ")} />
        <div className="flex flex-wrap gap-1.5">
          {filters.map(f => (
            <button key={f} type="button" aria-pressed={filter === f}
              className={"rounded-full px-3 py-2 font-medium " + (filter === f ? "bg-primary text-primary-foreground" : "bg-secondary text-secondary-foreground")}
              onClick={() => { setFilter(f); setLimit(pageSize); }}>
              {labels[f]} · {f === "all" ? matches.length : matches.filter(r => r.group === f).length}
            </button>
          ))}
        </div>
        <p aria-live="polite" className="flex flex-wrap justify-between gap-1 border-b border-border pb-2">
          <span>{t("Matching invoices", "ಹೊಂದುವ ಬಿಲ್‌ಗಳು")} · {rows.length}</span>
          <strong className="break-all tabular-nums">{t("Outstanding", "ಬಾಕಿ")} {money(rows.reduce((n, r) => n + paise(r), BigInt(0)))}</strong>
        </p>
        {locked && <p>{t("Finish or clear the draft and check note before selecting another invoice.", "ಬೇರೆ ಬಿಲ್ ಆಯ್ಕೆ ಮಾಡುವ ಮೊದಲು ಕರಡು ಮತ್ತು ಟಿಪ್ಪಣಿ ಪೂರ್ಣಗೊಳಿಸಿ ಅಥವಾ ತೆರವುಗೊಳಿಸಿ.")}</p>}
        {rows.length === 0 && <p>{t("No matching invoices.", "ಹೊಂದುವ ಬಿಲ್ ಇಲ್ಲ.")}</p>}
        <ul className="divide-y divide-border">
          {rows.slice(0, limit).map(r => (
            <li key={r.id} className="flex min-w-0 flex-wrap items-center justify-between gap-2 py-3">
              <div className="min-w-0 flex-1 basis-56 space-y-1 [overflow-wrap:anywhere]">
                <p className="font-semibold">{r.ref} {r.buyer_code && <span className="text-muted-foreground">· {r.buyer_code}</span>}</p>
                <p>{t("Due", "ಪಾವತಿ ದಿನಾಂಕ")} {r.due} {r.days_late > 0 && <>· {r.days_late} {t("days overdue", "ದಿನ ವಿಳಂಬ")}</>}</p>
                <p className="text-muted-foreground">{next(r, data.as_of)}</p>
                {r.pending && <p>{t("Pending draft", "ಬಾಕಿ ಕರಡು")} #{r.pending}</p>}
                {r.checked && <p>{t("Last checked", "ಕೊನೆಯ ಪರಿಶೀಲನೆ")} {r.checked}</p>}
              </div>
              <div className="min-w-0 space-y-1">
                <p className="break-all text-sm font-semibold tabular-nums">{money(paise(r))}</p>
                <p className="font-medium text-muted-foreground">{labels[r.group]}</p>
                {r.group === "check" && <Button size="sm" type="button" variant="outline" disabled={locked || query.isFetching}
                  onClick={() => selectInvoice(r.ref)}>{t("Use invoice", "ಬಿಲ್ ಆಯ್ಕೆಮಾಡಿ")}</Button>}
              </div>
            </li>
          ))}
        </ul>
        {rows.length > limit && <Button type="button" variant="outline" size="sm" onClick={() => setLimit(limit + pageSize)}>
          {t("Show more", "ಇನ್ನಷ್ಟು ತೋರಿಸಿ")}</Button>}
      </>}
    </section>
  );
}
