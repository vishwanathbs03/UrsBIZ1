"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useLanguage } from "@/context/language-context";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { weeklyCashService, type ExpensePlan, type PlanBill, type PlanRow } from "@/services/weekly-cash-service";

const paise = (amount: string) => BigInt(amount.replace(".", ""));
function money(value: bigint) {
  const v = value < 0n ? -value : value;
  return (value < 0n ? "−₹" : "₹") + (v / 100n).toLocaleString("en-IN") + "." + String(v % 100n).padStart(2,"0");
}
const sum = (rows: PlanBill[]) => money(rows.reduce((s,r) => s + paise(r.amount), 0n));
const selectStyle = "min-w-0 max-w-full rounded-md border border-border bg-background p-2 text-foreground";

export function ExpensePlanner({ businessId }: { businessId: number }) {
  const kn = useLanguage().language === "kn";
  const query = useQuery({
    queryKey: ["weekly-cash-plan", businessId],
    queryFn: () => weeklyCashService.expensePlan(businessId),
    staleTime: 0, retry: false, refetchInterval: 60000,
  });
  const data = !query.isError && query.data?.business_id === businessId ? query.data : undefined;
  return <section data-testid="expense-plan" className="min-w-0 space-y-3 text-xs [overflow-wrap:anywhere]">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h4 className="text-sm font-semibold">{kn ? "ಏಳು ದಿನಗಳ ವೆಚ್ಚ ಯೋಜನೆ" : "Seven-day expense plan"}</h4>
      <Button size="sm" variant="outline" type="button" disabled={query.isFetching} onClick={() => void query.refetch()}>
        {kn ? "ನವೀಕರಿಸಿ" : "Refresh plan"}
      </Button>
    </div>
    {data ? <Plan key={data.days[0]} data={data} kn={kn} /> : query.isLoading ?
      <p role="status">{kn ? "ಲೋಡ್ ಆಗುತ್ತಿದೆ…" : "Loading obligations…"}</p> :
      <p role="alert">{kn ? "ಯೋಜನೆ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ." : "Plan unavailable. Try refreshing."}</p>}
  </section>;
}

function Plan({data, kn}: {data: ExpensePlan; kn: boolean}) {
  const t = (en: string, ka: string) => kn ? ka : en;
  const [term, search] = useState("");
  const [kind, filter] = useState("all");
  const [period, show] = useState("all");
  const [limit, more] = useState(6);
  const [move, setMove] = useState<{id: number; date: string; snapshot: string} | null>(null);
  const { days, rows, closes, unlinked } = data;
  const today = days[0];
  const categories = {
    supplier: t("Supplier", "ಪೂರೈಕೆದಾರ"), payroll: t("Payroll", "ವೇತನ"), rent: t("Rent", "ಬಾಡಿಗೆ"),
    tax: t("Tax", "ತೆರಿಗೆ"), utilities: t("Utilities", "ಸೇವಾ ಬಿಲ್‌ಗಳು"), other: t("Other", "ಇತರೆ"),
  };
  const periods = {
    overdue: t("Overdue", "ಅವಧಿ ಮೀರಿದೆ"), today: t("Today", "ಇಂದು"),
    week: t("Next six days", "ಮುಂದಿನ ಆರು ದಿನ"), later: t("Later", "ನಂತರ"),
  };
  const bucket = (r: PlanBill) => r.due < today ? "overdue" : r.due === today ? "today" : r.due <= days[6] ? "week" : "later";
  const match = (s: string) => s.toLowerCase().includes(term.trim().toLowerCase());
  const visible = rows.filter(r => (kind === "all" || r.category === kind) &&
    (period === "all" || bucket(r) === period || (period === "flags" && (r.duplicate || r.mismatch))) &&
    match([r.ref,r.supplier,r.bill,r.label].join(" ")));
  const bills = unlinked.filter(r => match([r.supplier,r.ref].join(" ")));
  const due = rows.filter(r => r.due <= days[6]);
  const snapshot = JSON.stringify([days,closes,rows]);
  const selected = move?.snapshot === snapshot && closes ? due.find(r => r.id === move.id) : undefined;
  const base = closes?.map(paise) ?? [];
  const trial = base.map((v,i) => selected && move ? v +
    (days[i] >= selected.due ? paise(selected.amount) : 0n) -
    (days[i] >= move.date ? paise(selected.amount) : 0n) : v);
  const gap = (values: bigint[]) => {
    const index = values.findIndex(v => v < 0n);
    return index < 0 ? t("No shortfall in listed payments", "ಪಟ್ಟಿಯ ಪಾವತಿಗಳಿಗೆ ಕೊರತೆ ಇಲ್ಲ")
      : [t("First shortfall", "ಮೊದಲ ಕೊರತೆ"), days[index], money(-values[index])].join(" · ");
  };
  const warnings = {
    missing: t("Record opening cash for a forecast.", "ಆರಂಭಿಕ ನಗದು ದಾಖಲಿಸಿ."),
    stale: t("Opening cash is over seven days old.", "ಆರಂಭಿಕ ನಗದು ಏಳು ದಿನಗಳಿಗಿಂತ ಹಳೆಯದು."),
    future: t("Opening cash has a future date.", "ಆರಂಭಿಕ ನಗದು ಮುಂದಿನ ದಿನಾಂಕದಲ್ಲಿದೆ."),
    review: t("Check conflicting bill or settlement details before forecasting.", "ಮೊದಲು ಬಿಲ್ ಅಥವಾ ಪಾವತಿ ವಿವರ ಪರಿಶೀಲಿಸಿ."),
    current: "",
  };
  const flags = (r: PlanBill) => <>
    {r.duplicate && <p className="font-medium text-amber-800 dark:text-amber-300">{t("Possible duplicate", "ನಕಲು ಇರಬಹುದು")}</p>}
    {r.mismatch && <p className="font-medium text-rose-700 dark:text-rose-300">{t("Check record", "ದಾಖಲೆ ಪರಿಶೀಲಿಸಿ")}</p>}
  </>;
  const start = (r: PlanRow) => setMove({id:r.id,date:r.due <= today ? days[1] : today,snapshot});
  return <>
    <p className="text-muted-foreground">{today} IST · {t("Planning only. No payment is sent or rescheduled.", "ಯೋಜನೆ ಮಾತ್ರ. ಪಾವತಿ ಅಥವಾ ದಿನಾಂಕ ಬದಲಾಗುವುದಿಲ್ಲ.")}</p>
    <div className="grid gap-2 sm:grid-cols-3">
      {([["overdue",periods.overdue],["today",periods.today],["week",periods.week]] as const).map(([key,label]) =>
        <div key={key} className="rounded-lg border border-border bg-secondary/30 p-3">
          {label}<strong className="block text-base tabular-nums">{sum(rows.filter(r => bucket(r) === key))}</strong>
        </div>)}
    </div>
    <div id="expense-forecast" tabIndex={-1} className="space-y-2 rounded-xl border border-border bg-card p-3">
      <p className="font-semibold">{t("Confirmed through", "ದೃಢಪಡಿಸಿದ ಮೊತ್ತ")} {days[6]} · {sum(due)}</p>
      <p>{t("Overdue amounts count once today. Filters leave the forecast unchanged. Unlinked bills are excluded.",
        "ಅವಧಿ ಮೀರಿದ ಮೊತ್ತ ಇಂದು ಒಮ್ಮೆ ಮಾತ್ರ ಸೇರುತ್ತದೆ. ಫಿಲ್ಟರ್ ಅಂದಾಜನ್ನು ಬದಲಿಸುವುದಿಲ್ಲ. ಲಿಂಕ್ ಇಲ್ಲದ ಬಿಲ್ ಸೇರಿಲ್ಲ.")}</p>
      {due.some(r=>r.duplicate) && <p className="text-amber-800 dark:text-amber-300">{t("Possible duplicates still count. Verify them first.", "ನಕಲು ಇರಬಹುದಾದ ಮೊತ್ತವೂ ಸೇರಿದೆ. ಮೊದಲು ಪರಿಶೀಲಿಸಿ.")}</p>}
      {move && <div className="flex flex-wrap items-center gap-2 rounded-lg bg-secondary/40 p-2">
        {selected ? <>
          <strong>{t("Simulating", "ಪ್ರಯೋಗ")} · {selected.ref} · {money(paise(selected.amount))}</strong>
          <label>{t("Trial date", "ಪ್ರಯೋಗದ ದಿನಾಂಕ")} <select className={selectStyle} value={move.date}
            onChange={e=>setMove({...move,date:e.target.value})}>
            {days.map(day=><option key={day}>{day}</option>)}</select></label>
        </> : <p role="status">{t("Records changed. Select again.", "ದಾಖಲೆ ಬದಲಾಗಿದೆ. ಮತ್ತೆ ಆಯ್ಕೆಮಾಡಿ.")}</p>}
        <Button type="button" size="sm" variant="outline" onClick={()=>setMove(null)}>{t("Reset trial","ಪ್ರಯೋಗ ತೆರವುಗೊಳಿಸಿ")}</Button>
      </div>}
      {closes ? <>
        <div aria-live="polite" className="space-y-1 font-medium">
          <p className={base.some(v=>v<0n) ? "text-rose-700 dark:text-rose-300":""}>{t("Recorded plan","ದಾಖಲೆ ಪ್ರಕಾರ")} · {gap(base)}</p>
          {selected && <p data-testid="trial-gap">{t("Trial","ಪ್ರಯೋಗ")} · {gap(trial)}</p>}
        </div>
        <table className="w-full table-fixed text-right tabular-nums" aria-label={t("Daily closing balances","ದಿನದ ಅಂತಿಮ ನಗದು")}>
          <thead><tr><th className="w-1/4 py-2 text-left">{t("Day","ದಿನ")}</th><th>{t("Closing cash","ಅಂತಿಮ ನಗದು")}</th>
          {selected && <th>{t("Trial close","ಪ್ರಯೋಗದ ನಗದು")}</th>}</tr></thead>
          <tbody>{days.map((day,i)=><tr key={day} className="border-t border-border">
            <td className="py-2 text-left"><time dateTime={day}>{day.slice(8)}/{day.slice(5,7)}</time></td>
            <td className={base[i]<0n?"font-semibold text-rose-700 dark:text-rose-300":""}>{money(base[i])}</td>
            {selected && <td className={trial[i]<0n?"font-semibold text-rose-700 dark:text-rose-300":""}>{money(trial[i])}</td>}
          </tr>)}</tbody>
        </table>
      </> : <p role="status" className="rounded-lg bg-amber-500/10 p-2">{warnings[data.opening_status]}</p>}
    </div>
    <Input type="search" aria-label={t("Search payments","ಪಾವತಿ ಹುಡುಕಿ")} value={term}
      placeholder={t("Search supplier, bill or reference","ಪೂರೈಕೆದಾರ ಅಥವಾ ಬಿಲ್ ಹುಡುಕಿ")} onChange={e=>{search(e.target.value);more(6);}} />
    <details className="rounded-lg border border-border p-3">
      <summary className="cursor-pointer font-semibold">{t("Unlinked supplier bills","ಲಿಂಕ್ ಇಲ್ಲದ ಬಿಲ್‌ಗಳು")} · {bills.length}</summary>
      <p className="my-2">{t("Search matches only. Compare against confirmed records before including any bill.", "ಹುಡುಕಾಟಕ್ಕೆ ಹೊಂದುವ ಬಿಲ್‌ಗಳು ಮಾತ್ರ. ದೃಢಪಡಿಸಿದ ದಾಖಲೆಯೊಂದಿಗೆ ಹೋಲಿಸಿ.")}</p>
      {bills.map(b=><div key={b.id} className="border-t border-border py-2">{b.supplier} · {b.ref} · {b.due} · {periods[bucket(b)]} · {money(paise(b.amount))}{flags(b)}</div>)}
    </details>
    <div className="flex flex-wrap gap-2">
      <select aria-label={t("Expense category","ವೆಚ್ಚದ ವರ್ಗ")} className={selectStyle} value={kind} onChange={e=>{filter(e.target.value);more(6);}}>
        <option value="all">{t("All categories","ಎಲ್ಲ ವರ್ಗಗಳು")}</option>
        {Object.entries(categories).map(([k,v])=><option key={k} value={k}>{v}</option>)}
      </select>
      <select aria-label={t("Due period","ಪಾವತಿ ಅವಧಿ")} className={selectStyle} value={period} onChange={e=>{show(e.target.value);more(6);}}>
        <option value="all">{t("All dates","ಎಲ್ಲ ದಿನಾಂಕಗಳು")}</option>
        {Object.entries(periods).map(([k,v])=><option key={k} value={k}>{v}</option>)}
        <option value="flags">{t("Needs review","ಪರಿಶೀಲನೆ ಅಗತ್ಯ")}</option>
      </select>
    </div>
    <p aria-live="polite" className="font-semibold">{t("Matching obligations","ಹೊಂದುವ ಪಾವತಿಗಳು")} · {visible.length} · {sum(visible)}</p>
    {!visible.length && <p>{t("No matches. Add confirmed obligations from Imports.", "ಹೊಂದುವ ದಾಖಲೆ ಇಲ್ಲ. ಆಮದು ಮೂಲಕ ಪಾವತಿ ಸೇರಿಸಿ.")}</p>}
    <ul className="divide-y divide-border">{visible.slice(0,limit).map(r=>
      <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
        <div className="min-w-0 space-y-1">
          <strong>{r.ref} · {money(paise(r.amount))}</strong>
          <p>{[r.supplier,r.bill,r.label].filter(Boolean).join(" · ")}</p>
          <p>{categories[r.category]} · {r.due} · {periods[bucket(r)]}</p>{flags(r)}
        </div>
        {closes && r.due<=days[6] && !r.duplicate && !r.mismatch &&
          <Button type="button" size="sm" variant="outline" onClick={()=>{start(r);document.getElementById("expense-forecast")?.focus();}}>
            {t("Try another date","ಬೇರೆ ದಿನಾಂಕ ಪ್ರಯತ್ನಿಸಿ")}</Button>}
      </li>)}</ul>
    {limit<visible.length && <Button type="button" variant="outline" onClick={()=>more(limit+6)}>{t("Show more","ಇನ್ನಷ್ಟು ತೋರಿಸಿ")}</Button>}
  </>;
}
