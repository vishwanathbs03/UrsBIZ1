"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, RefreshCw, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { useLanguage } from "@/context/language-context";
import {
  cashTrust,
  type Change,
  type Comparison,
  type ReviewAction,
  type TrustOverview,
} from "@/services/cash-trust-service";

type Actions = { busy: boolean; runAction: (work: () => Promise<string>) => Promise<void> };
type Section = Actions & { view: TrustOverview };
const box = "min-w-0 space-y-3 rounded-xl border border-border bg-card/60 p-3";
const title = "cursor-pointer font-semibold leading-6 text-foreground";
const muted = "leading-5 text-muted-foreground";

// Keep the API's exact paise. Avoid rounding larger values via Number.
function money(value?: string | null) {
  if (value == null) return "—";
  const [whole, fraction = "00"] = value.replace(/^-/, "").split(".");
  return (value.startsWith("-") ? "−₹" : "₹") + BigInt(whole).toLocaleString("en-IN") + "." + fraction;
}

function Brief({ view }: { view: TrustOverview }) {
  const { language } = useLanguage();
  const kn = language === "kn";
  const { week: w, checks: c } = view;
  const gap = w.first_gap;
  const next =
    w.opening == null
      ? kn
        ? "ಮೊದಲು ಆರಂಭಿಕ ನಗದು ದಾಖಲಿಸಿ."
        : "Import an opening balance before using the projection."
      : c.issue_count
        ? kn
          ? "ಮೊದಲು ಲೆಕ್ಕದ ವ್ಯತ್ಯಾಸಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."
          : "Check the record differences below before relying on the projection."
        : w.is_stale
          ? kn
            ? "ಆರಂಭಿಕ ಮೊತ್ತ ಹಳೆಯದಾಗಿದೆ. ಹೊಸ ಮೊತ್ತವನ್ನು ಪರಿಶೀಲಿಸಿ."
            : "The opening is over a week old. Confirm a fresh opening before using this week."
          : gap
            ? kn
              ? gap.day + " ರಂದು " + money(gap.amount) + " ಕೊರತೆ. ಬಾಕಿ ಪಾವತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."
              : "Review bills due by " + gap.day + ". The projected shortfall is " + money(gap.amount) + "."
            : w.contact_holds.length
              ? kn
                ? "ಗ್ರಾಹಕರನ್ನು ಸಂಪರ್ಕಿಸುವ ಮೊದಲು ತಡೆಹಿಡಿದ ಬಿಲ್‌ಗಳನ್ನು ಪರಿಶೀಲಿಸಿ."
                : "Review held invoices before contacting buyers."
              : kn
                ? "ದಾಖಲಿಸಿದ ರಸೀದಿಗಳನ್ನು ಬ್ಯಾಂಕ್ ವಿವರಗಳೊಂದಿಗೆ ಹೋಲಿಸಿ."
                : "Compare recorded receipts with the cleared entries from your bank.";
  return (
    <section className={box}>
      <h3 className="flex items-center gap-2 font-semibold">
        <ShieldCheck className="size-4 text-primary" />
        {kn ? "ನಗದು ಪರಿಶೀಲನೆ" : "Cash review"} · {w.forecast_start ?? "No opening"}
      </h3>
      <p className="text-sm font-medium leading-5" lang={kn ? "kn" : "en"}>
        {next}
      </p>
      <dl className="grid gap-2 sm:grid-cols-3">
        {[
          [kn ? "ಆರಂಭಿಕ ಮೊತ್ತ" : "Opening", money(w.opening)],
          [
            kn ? "ಮೊದಲ ಕೊರತೆ" : "First gap",
            gap ? money(gap.amount) : w.opening == null ? "—" : kn ? "ಇಲ್ಲ" : "None listed",
          ],
          [kn ? "ಹಂಚದ ಮೊತ್ತ" : "Unallocated credit", money(c.unallocated)],
        ].map(([label, value]) => (
          <div key={label} className="min-w-0 rounded-lg bg-muted/60 p-2">
            <dt className={muted}>{label}</dt>
            <dd className="font-semibold tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
      <p className={muted}>
        {kn
          ? "ಪಟ್ಟಿಯಲ್ಲಿರುವ ಬಾಕಿ ಪಾವತಿಗಳನ್ನು ಮಾತ್ರ ಬಳಸಲಾಗಿದೆ. ಪಾವತಿಯ ಭರವಸೆಗಳನ್ನು ನಗದಿಗೆ ಸೇರಿಸಿಲ್ಲ."
          : "The projection covers listed bills at day end. Promised payments are excluded."}
      </p>
      {!!w.contact_holds.length && <p>{kn ? "ಸಂಪರ್ಕ ತಡೆ" : "Contact on hold"} · {w.contact_holds.join(", ")}</p>}
      {!!view.next_bills.length && (
        <p>
          {kn ? "ಮುಂದಿನ ದೃಢಪಡಿಸಿದ ಬಿಲ್‌ಗಳು" : "Earliest confirmed bills"} ·{" "}
          {view.next_bills.map((b) => b.ref + " " + b.day + " " + money(b.inr)).join(" · ")}
        </p>
      )}
      <details>
        <summary className={title}>{kn ? "ಲೆಕ್ಕ ಹೇಗೆ ಮಾಡಲಾಗಿದೆ?" : "How was this calculated?"}</summary>
        <p className={muted}>
          {kn ? "ಆರಂಭಿಕ" : "Opening"} {w.opening_source_ref ?? (kn ? "ಇಲ್ಲ" : "missing")} · {money(w.opening)} · {w.calculation_version}
        </p>
        {w.daily_schedule.map((day) => (
          <div key={day.date} className="space-y-1 border-t py-2">
            <div className="flex flex-wrap justify-between gap-2 font-medium">
              <span>{day.date}</span>
              <span>{kn ? "ಅಂತಿಮ" : "Close"} {money(day.closing_balance_inr)}</span>
            </div>
            {day.movements.length === 0 && <p className={muted}>{kn ? "ಯಾವುದೇ ಚಲನೆ ಇಲ್ಲ" : "No listed movement"}</p>}
            {day.movements.map((m) => (
              <p key={m.kind + m.ref} className={muted}>
                {m.ref} · {m.description} · {money(m.amount_inr)}
              </p>
            ))}
            {view.cleared_receipts
              .filter((r) => r.day === day.date)
              .map((r) => (
                <p key={r.ref} className="pl-3">
                  {kn ? "ಸೇರಿದ ರಸೀದಿ" : "Included receipt"} · {r.ref} · {money(r.inr)}
                </p>
              ))}
          </div>
        ))}
        <p className={muted}>{kn ? "ಹೊರತುಪಡಿಸಿದ ಭರವಸೆಗಳು" : "Excluded promises"} · {w.promises_excluded.join(", ") || (kn ? "ಯಾವುದೂ ಇಲ್ಲ" : "None")}</p>
      </details>
    </section>
  );
}

function Reason({ value, set, label, kn = false }: { value: string; set: (s: string) => void; label: string; kn?: boolean }) {
  return (
    <label className="block space-y-1">
      <span>{label}</span>
      <Input
        maxLength={240}
        value={value}
        placeholder={kn ? "5–240 ಅಕ್ಷರಗಳು, ವೈಯಕ್ತಿಕ ವಿವರ ಬೇಡ" : "5–240 characters, omit personal details"}
        onChange={(e) => set(e.target.value)}
      />
    </label>
  );
}

function Pending({ view, item, busy, runAction }: Section & { item: Change }) {
  const kn = useLanguage().language === "kn";
  const [note, setNote] = useState("");
  const decide = (action: ReviewAction) =>
    void runAction(async () => {
      await cashTrust.decide(view, item.id, action, note);
      return "Correction #" + item.id + " · " + action.toLowerCase() + ".";
    });
  const disabled = busy || note.trim().length < 5;
  return (
    <article className={box}>
      <h4 className="font-semibold">
        {kn ? "ಬಾಕಿ ತಿದ್ದುಪಡಿ" : "Pending correction"} #{item.id} · {item.ref}
      </h4>
      <p>
        {money(item.before)} → {money(item.after)} · {kn ? "ವಿನಂತಿಸಿದವರು" : "Requested by"} #{item.actor}
      </p>
      <p>{item.reason}</p>
      {item.mine && (
        <p className={muted}>
          {kn
            ? "ಈ ಬದಲಾವಣೆಯನ್ನು ಬೇರೆ ಮಾಲೀಕ, ನಿರ್ವಾಹಕ ಅಥವಾ ವ್ಯವಸ್ಥಾಪಕರು ಪರಿಶೀಲಿಸಬೇಕು."
            : "A different owner, administrator or manager must review this change."}
        </p>
      )}
      {(item.mine || view.can_review) && (
        <>
          <Reason value={note} set={setNote} label={kn ? "ನಿರ್ಧಾರದ ಕಾರಣ" : "Decision reason"} kn={kn} />
          <div className="flex flex-wrap gap-2">
            {item.mine ? (
              <Button size="sm" variant="outline" disabled={disabled} onClick={() => decide("WITHDRAWN")}>
                {kn ? "ವಿನಂತಿ ಹಿಂಪಡೆಯಿರಿ" : "Withdraw request"}
              </Button>
            ) : (
              <>
                <Button size="sm" disabled={disabled} onClick={() => decide("APPROVED")}>
                  {kn ? "ತಿದ್ದುಪಡಿ ಅನುಮೋದಿಸಿ" : "Approve correction"}
                </Button>
                <Button size="sm" variant="outline" disabled={disabled} onClick={() => decide("DECLINED")}>
                  {kn ? "ತಿರಸ್ಕರಿಸಿ" : "Decline"}
                </Button>
              </>
            )}
          </div>
        </>
      )}
    </article>
  );
}

function ReviewControls({ view, busy, runAction }: Section) {
  const kn = useLanguage().language === "kn";
  const [amount, setAmount] = useState("");
  const [note, setNote] = useState("");
  const [through, setThrough] = useState("");
  const [periodNote, setPeriodNote] = useState("");
  const [reopen, setReopen] = useState(false);
  const { week: w, closed_through: closed } = view;
  const locked = closed && w.forecast_start && w.forecast_start <= closed;
  return (
    <>
      {view.pending.map((item) => (
        <Pending key={item.id} {...{ item, view, busy, runAction }} />
      ))}
      {view.can_request && view.opening_id != null && !view.pending.length && (
        <details className={box}>
          <summary className={title}>{kn ? "ಆರಂಭಿಕ ನಗದು ತಿದ್ದುಪಡಿ ವಿನಂತಿಸಿ" : "Request an opening correction"}</summary>
          <p>
            {kn ? "ಪ್ರಸ್ತುತ" : "Current"} · {w.opening_source_ref} · {w.opening_as_of} · {money(w.opening)}
          </p>
          {locked ? (
            <p>{kn ? "ಈ ಆರಂಭಿಕ ಮೊತ್ತ ಮುಚ್ಚಿದ ಅವಧಿಯಲ್ಲಿದೆ." : "This opening is in a closed period."}</p>
          ) : (
            <>
              <p className={muted}>
                {kn
                  ? "ಬೇರೆ ಅಧಿಕೃತ ವ್ಯಕ್ತಿ ಅನುಮೋದಿಸುವವರೆಗೆ ಮೂಲ ಮೊತ್ತವೇ ಬಳಕೆಯಲ್ಲಿರುತ್ತದೆ. ದಿನಾಂಕ ಮತ್ತು ಉಲ್ಲೇಖ ಬದಲಾಗುವುದಿಲ್ಲ."
                  : "The original amount stays in use until another authorized person approves. The date, reference and basis stay unchanged."}
              </p>
              <label className="block space-y-1">
                <span>{kn ? "ತಿದ್ದುಪಡಿ ಮಾಡಿದ ಮೊತ್ತ (INR)" : "Corrected amount in INR"}</span>
                <Input
                  value={amount}
                  inputMode="decimal"
                  maxLength={20}
                  onChange={(e) => setAmount(e.target.value)}
                />
              </label>
              <Reason value={note} set={setNote} label={kn ? "ತಿದ್ದುಪಡಿ ಕಾರಣ" : "Correction reason"} kn={kn} />
              <Button
                size="sm"
                disabled={busy || !/^-?\d{1,15}(\.\d{1,2})?$/.test(amount.trim()) || note.trim().length < 5}
                onClick={() =>
                  void runAction(async () => {
                    await cashTrust.request(view, amount, note);
                    setAmount("");
                    setNote("");
                    return "Review requested. Your balance is unchanged until approval.";
                  })
                }
              >
                {kn ? "ಪರಿಶೀಲನೆ ವಿನಂತಿಸಿ" : "Request review"}
              </Button>
            </>
          )}
        </details>
      )}
      {view.owner && (
        <details className={box}>
          <summary className={title}>{kn ? "ಮುಚ್ಚಿದ ನಗದು ದಿನಾಂಕಗಳನ್ನು ನಿರ್ವಹಿಸಿ" : "Manage closed cash dates"}</summary>
          <p className={muted}>
            {kn
              ? "ಆಯ್ದ ದಿನದವರೆಗೆ (ಸೇರಿ) ಆಮದು, ರಸೀದಿ ಹಂಚಿಕೆ, ರದ್ದು ಮತ್ತು ಆರಂಭಿಕ ತಿದ್ದುಪಡಿಗಳನ್ನು ರಕ್ಷಿಸುತ್ತದೆ. ಭಾರತದಲ್ಲಿ ಪೂರ್ಣಗೊಂಡ ದಿನ ಆಯ್ಕೆಮಾಡಿ."
              : "Closing protects dated cash imports, receipt allocations, reversals and opening corrections through the selected day, inclusive. Choose a completed day in India."}
          </p>
          {closed && (
            <label className="flex items-center gap-2">
              <input type="checkbox" checked={reopen} onChange={(e) => setReopen(e.target.checked)} />
              {kn ? `${closed} ವರೆಗಿನ ಎಲ್ಲ ದಿನಾಂಕಗಳನ್ನು ಮತ್ತೆ ತೆರೆಯಿರಿ` : `Reopen all dates through ${closed}`}
            </label>
          )}
          {!reopen && (
            <label className="block space-y-1">
              <span>{kn ? "ಈ ದಿನದವರೆಗೆ ಮುಚ್ಚಿ" : "Close through"}</span>
              <Input type="date" value={through} onChange={(e) => setThrough(e.target.value)} />
            </label>
          )}
          <Reason value={periodNote} set={setPeriodNote} label={kn ? "ಅವಧಿಯ ಕಾರಣ" : "Period reason"} kn={kn} />
          <Button
            size="sm"
            variant="outline"
            disabled={
              busy || periodNote.trim().length < 5 || (!reopen && (!through || !!view.pending.length))
            }
            onClick={() =>
              void runAction(async () => {
                await cashTrust.period(view, reopen ? null : through, periodNote);
                setThrough("");
                setPeriodNote("");
                setReopen(false);
                return reopen ? "Cash dates reopened." : "Cash dates closed through " + through + ".";
              })
            }
          >
            {reopen
              ? (kn ? "ಮತ್ತೆ ತೆರೆಯುವುದನ್ನು ದೃಢೀಕರಿಸಿ" : "Confirm reopening")
              : (kn ? "ನಗದು ದಿನಾಂಕಗಳನ್ನು ಮುಚ್ಚಿ" : "Close cash dates")}
          </Button>
        </details>
      )}
    </>
  );
}

function saveCSV(report: Comparison, start: string, end: string, differences = false) {
  const cell = (value: string) => {
    const safe = /^[\s\uFEFF]*[=+@-]/.test(value) ? "'" + value : value;
    return '"' + safe.replaceAll('"', '""') + '"';
  };
  const lines = [
    ["receipt_ref", "check", "record_dates", "file_dates", "recorded_inr", "file_inr"],
    ...report.rows.filter((r) => !differences || r.status !== "MATCHED").map((r) => [
      r.ref,
      r.status,
      r.record_dates.join(" | "),
      r.file_dates.join(" | "),
      r.records,
      r.file,
    ]),
  ];
  const blob = new Blob(["\ufeff" + lines.map((row) => row.map(cell).join(",")).join("\r\n")], {
    type: "text/csv;charset=utf-8",
  });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = (differences ? "receipt-differences-" : "receipt-check-") + report.business_id + "-" + start + "-" + end + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function ReceiptCheck({ view, busy, runAction }: Section) {
  const kn = useLanguage().language === "kn";
  const t = (en: string, ka: string) => (kn ? ka : en);
  const dates = view.week.daily_schedule;
  const [start, setStart] = useState(dates[0]?.date ?? "");
  const [end, setEnd] = useState(dates[dates.length - 1]?.date ?? "");
  const [file, setFile] = useState<File | null>(null);
  const [report, setReport] = useState<Comparison | null>(null);
  const [diffOnly, setDiffOnly] = useState(true);
  const rows = report?.rows.filter((r) => !diffOnly || r.status !== "MATCHED") ?? [];
  return (
    <details className={box}>
      <summary className={title}>{t("Compare cleared receipts", "ಜಮೆಯಾದ ರಸೀದಿಗಳನ್ನು ಹೋಲಿಸಿ")}</summary>
      <p className={muted}>
        {t(
          "Use a CSV or one XLSX sheet of cleared INR receipts for these dates, up to 5 MB. Include only the reference, date and amount. The check reads your file without posting or saving it.",
          "ಈ ದಿನಾಂಕಗಳ ಜಮೆಯಾದ INR ರಸೀದಿಗಳ CSV ಅಥವಾ ಒಂದೇ XLSX ಶೀಟ್ (5 MB ವರೆಗೆ) ಬಳಸಿ. ಉಲ್ಲೇಖ, ದಿನಾಂಕ ಮತ್ತು ಮೊತ್ತ ಮಾತ್ರ ಸೇರಿಸಿ. ಫೈಲ್ ಉಳಿಸಲಾಗುವುದಿಲ್ಲ.",
        )}
      </p>
      <a
        href="/templates/cash/receipt_check.csv"
        download
        className="inline-flex gap-1 text-primary underline"
      >
        <Download className="size-4" />
        {t("Get receipt template", "ರಸೀದಿ ಮಾದರಿ ಪಡೆಯಿರಿ")}
      </a>
      <div className="grid gap-3 sm:grid-cols-2">
        <label className="min-w-0">
          {t("From date", "ದಿನಾಂಕದಿಂದ")}
          <Input
            type="date"
            disabled={busy}
            value={start}
            onChange={(e) => {
              setStart(e.target.value);
              setReport(null);
            }}
          />
        </label>
        <label className="min-w-0">
          {t("To date", "ದಿನಾಂಕದವರೆಗೆ")}
          <Input
            type="date"
            disabled={busy}
            value={end}
            onChange={(e) => {
              setEnd(e.target.value);
              setReport(null);
            }}
          />
        </label>
      </div>
      <Input
        type="file"
        aria-label="Receipt comparison file"
        accept=".csv,.xlsx"
        disabled={busy}
        onChange={(e) => {
          setFile(e.target.files?.[0] ?? null);
          setReport(null);
        }}
      />
      <Button
        size="sm"
        disabled={busy || !file || !start || !end || end < start}
        onClick={() =>
          file &&
          void runAction(async () => {
            setReport(null);
            const result = await cashTrust.compare(view, file, start, end);
            setReport(result);
            setDiffOnly(result.matched < result.rows.length);
            return "Receipt check complete. No cash records changed.";
          })
        }
      >
        {t("Compare receipts", "ರಸೀದಿಗಳನ್ನು ಹೋಲಿಸಿ")}
      </Button>
      {report && (
        <div className="space-y-2" role="region" aria-label="Comparison results">
          <p className="font-semibold">
            {report.matched} {t("matched", "ಹೊಂದಿದೆ")} · {report.rows.length - report.matched} {t("to check", "ಪರಿಶೀಲಿಸಬೇಕಿದೆ")}
          </p>
          <p>
            {t("Recorded", "ದಾಖಲಾದದ್ದು")} {money(report.records)} · {t("File", "ಫೈಲ್")} {money(report.file)} · {t("File minus records", "ಫೈಲ್ ವ್ಯತ್ಯಾಸ")}{" "}
            {money(report.difference)}
          </p>
          <label className="flex gap-2">
            <input type="checkbox" checked={diffOnly} onChange={(e) => setDiffOnly(e.target.checked)} />
            {t("Differences only", "ವ್ಯತ್ಯಾಸಗಳು ಮಾತ್ರ")}
          </label>
          {rows.slice(0, 50).map((r) => (
            <div className="border-t py-2" key={r.ref}>
              <p className="font-medium">
                {r.ref} · {r.status.replaceAll("_", " ")}
              </p>
              <p className={muted}>
                {t("Recorded", "ದಾಖಲಾದದ್ದು")} {money(r.records)} · {r.record_dates.join(", ") || t("No entry", "ದಾಖಲೆ ಇಲ್ಲ")}
              </p>
              <p className={muted}>
                {t("File", "ಫೈಲ್")} {money(r.file)} · {r.file_dates.join(", ") || t("No entry", "ದಾಖಲೆ ಇಲ್ಲ")}
              </p>
            </div>
          ))}
          {rows.length > 50 && <p>{t(`Showing the first 50 of ${rows.length} entries.`, `${rows.length} ರಲ್ಲಿ ಮೊದಲ 50 ತೋರಿಸಲಾಗುತ್ತಿದೆ.`)}</p>}
          {view.can_download && (
            <Button size="sm" variant="outline" onClick={() => saveCSV(report, start, end)}>
              {t("Download all checks", "ಎಲ್ಲ ಪರಿಶೀಲನೆಗಳನ್ನು ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ")}
            </Button>
          )}
          {view.can_download && report.matched < report.rows.length && (
            <Button size="sm" variant="outline" onClick={() => saveCSV(report, start, end, true)}>
              {t("Download differences", "ವ್ಯತ್ಯಾಸಗಳನ್ನು ಡೌನ್‌ಲೋಡ್ ಮಾಡಿ")}
            </Button>
          )}
        </div>
      )}
    </details>
  );
}

export function CashTrustCentre({ businessId, busy, runAction }: Actions & { businessId: number }) {
  const kn = useLanguage().language === "kn";
  const t = (en: string, ka: string) => (kn ? ka : en);
  const query = useQuery({
    queryKey: ["weekly-cash-trust", businessId],
    queryFn: () => cashTrust.get(businessId),
    retry: false,
    refetchOnMount: "always",
    gcTime: 0,
  });
  const view = query.data;
  const refresh = (
    <Button
      size="sm"
      variant="outline"
      disabled={busy || query.isFetching}
      onClick={() => void query.refetch()}
    >
      <RefreshCw />
      {t("Refresh checks", "ಪರಿಶೀಲನೆ ನವೀಕರಿಸಿ")}
    </Button>
  );
  if (query.isError || (view && view.business_id !== businessId))
    return (
      <div role="alert" className={box}>
        <p>{query.error?.message ?? t("Check your active business.", "ನಿಮ್ಮ ಸಕ್ರಿಯ ವ್ಯಾಪಾರವನ್ನು ಪರಿಶೀಲಿಸಿ.")}</p>
        {refresh}
      </div>
    );
  if (!view) return <p role="status">{t("Checking recorded balances…", "ದಾಖಲಾದ ಬಾಕಿ ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…")}</p>;
  const c = view.checks;
  return (
    <div className="min-w-0 space-y-3 [overflow-wrap:anywhere]" data-testid="cash-trust">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p>
          {view.closed_through
            ? t("Cash closed through " + view.closed_through, view.closed_through + " ವರೆಗೆ ನಗದು ಮುಚ್ಚಿದೆ")
            : t("No cash dates closed", "ಯಾವುದೇ ನಗದು ದಿನಾಂಕ ಮುಚ್ಚಿಲ್ಲ")}
        </p>
        {refresh}
      </div>
      <Brief view={view} />
      <section className={box}>
        <h4 className="font-semibold">
          {t("Record checks", "ದಾಖಲೆ ಪರಿಶೀಲನೆಗಳು")} · {c.invoice_count} {t("invoices", "ಬಿಲ್‌ಗಳು")} · {c.receipt_count} {t("receipts", "ರಸೀದಿಗಳು")}
        </h4>
        <p>
          {c.issue_count
            ? c.issue_count + " " + t("differences to check", "ಪರಿಶೀಲಿಸಬೇಕಾದ ವ್ಯತ್ಯಾಸಗಳು")
            : c.invoice_count + c.receipt_count
              ? t("No arithmetic differences found in these records.", "ಈ ದಾಖಲೆಗಳಲ್ಲಿ ಲೆಕ್ಕದ ವ್ಯತ್ಯಾಸ ಕಂಡುಬಂದಿಲ್ಲ.")
              : t("No records to compare yet.", "ಹೋಲಿಸಲು ಇನ್ನೂ ದಾಖಲೆಗಳಿಲ್ಲ.")}
        </p>
        {c.issues.map((issue, index) => (
          <p key={index}>
            {issue.ref} · {issue.kind}
          </p>
        ))}
        {c.issue_count > c.issues.length && <p>{t("Showing the first 50 differences.", "ಮೊದಲ 50 ವ್ಯತ್ಯಾಸಗಳನ್ನು ತೋರಿಸಲಾಗುತ್ತಿದೆ.")}</p>}
        {!!c.alias_only && (
          <p className={muted}>
            {c.alias_only} {t("invoices rely on names alone. Check the buyer before applying credit.", "ಬಿಲ್‌ಗಳಲ್ಲಿ ಹೆಸರು ಮಾತ್ರ ಇದೆ. ಕ್ರೆಡಿಟ್ ಅನ್ವಯಿಸುವ ಮೊದಲು ಖರೀದಿದಾರರನ್ನು ಪರಿಶೀಲಿಸಿ.")}
          </p>
        )}
      </section>
      <ReviewControls
        key={[view.opening_id, view.week.opening, view.closed_through].join("|")}
        {...{ view, busy, runAction }}
      />
      {view.can_request && (
        <ReceiptCheck key={view.week.forecast_start ?? "none"} {...{ view, busy, runAction }} />
      )}
      {(view.can_request || view.can_review) && (
        <details className={box}>
          <summary className={title}>{t("Recent activity", "ಇತ್ತೀಚಿನ ಚಟುವಟಿಕೆ")} · {view.history.length}</summary>
          {view.history.length === 0 && <p>{t("No activity recorded yet.", "ಇನ್ನೂ ಯಾವುದೇ ಚಟುವಟಿಕೆ ದಾಖಲಾಗಿಲ್ಲ.")}</p>}
          {view.history.map((item) => (
            <div key={item.action + "-" + item.id} className="border-t py-2">
              <p className="font-medium">
                {item.action.replaceAll("_", " ")} · {item.ref}{" "}
                {item.request_id && " · " + t("Request", "ವಿನಂತಿ") + " #" + item.request_id}
              </p>
              {item.after != null && (
                <p>
                  {item.before != null && money(item.before) + " → "}
                  {money(item.after)}
                </p>
              )}
              <p className={muted}>
                {item.when.slice(0, 19).replace("T", " ")} UTC · {t("User", "ಬಳಕೆದಾರ")} #{item.actor ?? "—"} · {item.reason}
              </p>
            </div>
          ))}
        </details>
      )}
    </div>
  );
}
