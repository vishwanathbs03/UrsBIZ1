"use client";

import { useState } from "react";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { useLanguage } from "@/context/language-context";
import { weeklyCashService, type CashInvoiceItem } from "@/services/weekly-cash-service";

type Props = {
  invoices: CashInvoiceItem[];
  can_review: boolean;
  can_allocate: boolean;
  busy: boolean;
  runAction: (save: () => Promise<string>) => Promise<void>;
};
const selectStyle = "h-9 min-w-0 w-full rounded-md border border-input bg-background px-2 text-xs";
const panel = "rounded-lg border border-border bg-secondary/20 p-3 space-y-3";
const held = ["DISPUTED", "PAID_CLAIM_UNMATCHED", "RECENTLY_CORRECTED"];

function paise(value: string): bigint | null {
  const s = value.trim();
  if (!/^\d{1,15}(\.\d{1,2})?$/.test(s)) return null;
  const [whole, fraction = ""] = s.split(".");
  return BigInt(whole) * 100n + BigInt(fraction.padEnd(2, "0"));
}

function formatPaise(value: bigint): string {
  const abs = value < 0n ? -value : value;
  return (abs / 100n).toString() + "." + String(abs % 100n).padStart(2, "0");
}

function label(inv: CashInvoiceItem, kn = false) {
  return [inv.invoice_ref, inv.customer_name, inv.buyer_code, "₹" + inv.outstanding_inr + (kn ? " ಬಾಕಿ" : " open")].filter(Boolean).join(" · ");
}

function ReviewForm({ invoices, busy, runAction }: Props) {
  const kn = useLanguage().language === "kn";
  const t = (en: string, ka: string) => (kn ? ka : en);
  const [choice, setChoice] = useState("");
  const [reason, setReason] = useState("");
  const [state, setState] = useState("");
  const versionKey = (i: CashInvoiceItem) => i.id + ":" + i.review_version;
  const invoice = invoices.find(i => versionKey(i) === choice);
  const current = invoice?.review_state;
  const onHold = current && held.includes(current);

  return <details className={panel}>
    <summary className="cursor-pointer font-semibold">{t("Review a dispute or payment claim", "ವಿವಾದ ಅಥವಾ ಪಾವತಿ ಹಕ್ಕನ್ನು ಪರಿಶೀಲಿಸಿ")}</summary>
    <p className="text-muted-foreground">{t("A hold blocks follow-ups. Resolving it leaves the balance unchanged. No message will be sent.", "ತಡೆ ಅನುಸರಣೆಯನ್ನು ನಿಲ್ಲಿಸುತ್ತದೆ. ಪರಿಹರಿಸಿದರೂ ಬಾಕಿ ಬದಲಾಗುವುದಿಲ್ಲ. ಸಂದೇಶ ಕಳುಹಿಸುವುದಿಲ್ಲ.")}</p>
    <fieldset disabled={busy} className="grid gap-2 sm:grid-cols-2">
      <label>{t("Invoice", "ಬಿಲ್")}
        <select className={selectStyle} value={invoice ? choice : ""} onChange={e => {
          setChoice(e.target.value); setState(""); setReason("");
        }}>
          <option value="">{t("Choose an open invoice", "ತೆರೆದ ಬಿಲ್ ಆಯ್ಕೆಮಾಡಿ")}</option>
          {invoices.map(i => <option key={i.id} value={versionKey(i)}>{label(i, kn)}</option>)}
        </select>
      </label>
      <label>{t("Review action", "ಪರಿಶೀಲನೆ ಕ್ರಮ")}
        <select className={selectStyle} value={invoice ? state : ""} disabled={!invoice} onChange={e => setState(e.target.value)}>
          <option value="">{t("Choose an action", "ಕ್ರಮ ಆಯ್ಕೆಮಾಡಿ")}</option>
          {current !== "DISPUTED" && <option value="DISPUTED">{t("Hold for a dispute", "ವಿವಾದಕ್ಕಾಗಿ ತಡೆಯಿರಿ")}</option>}
          {current !== "PAID_CLAIM_UNMATCHED" && <option value="PAID_CLAIM_UNMATCHED">{t("Hold until payment is matched", "ಪಾವತಿ ಹೊಂದುವವರೆಗೆ ತಡೆಯಿರಿ")}</option>}
          {onHold && <option value="RESOLVED">{t("Resolve and release hold", "ಪರಿಹರಿಸಿ ತಡೆ ತೆರೆಯಿರಿ")}</option>}
          {current === "RESOLVED" && <option value="OPEN">{t("Return to open", "ಮತ್ತೆ ತೆರೆಯಿರಿ")}</option>}
        </select>
      </label>
      {choice && !invoice && <p className="sm:col-span-2" role="alert">{t("This invoice changed. Select it again to review the latest details.", "ಈ ಬಿಲ್ ಬದಲಾಗಿದೆ. ಹೊಸ ವಿವರಗಳನ್ನು ನೋಡಲು ಮತ್ತೆ ಆಯ್ಕೆಮಾಡಿ.")}</p>}
      {invoice && <p className="sm:col-span-2 text-muted-foreground">{t("Current status", "ಪ್ರಸ್ತುತ ಸ್ಥಿತಿ")} · {invoice.review_state.replaceAll("_", " ")} {invoice.hold_reason}</p>}
      <label className="sm:col-span-2">{t("Review reason", "ಪರಿಶೀಲನೆಯ ಕಾರಣ")}
        <Input maxLength={240} value={reason} onChange={e => setReason(e.target.value)} placeholder={t("What did you check?", "ನೀವು ಏನು ಪರಿಶೀಲಿಸಿದಿರಿ?")} />
      </label>
      <Button type="button" size="sm" disabled={!invoice || !state || reason.trim().length < 3}
        onClick={() => invoice && void runAction(async () => {
          const result = await weeklyCashService.updateReview({ invoice_ref: invoice.invoice_ref, expected_version: invoice.review_version, state, reason: reason.trim() });
          setChoice(""); setState(""); setReason("");
          return result.invoice_ref + " · " + result.review_state.replaceAll("_", " ") + ". No message sent.";
        })}>{t("Save review", "ಪರಿಶೀಲನೆ ಉಳಿಸಿ")}</Button>
    </fieldset>
  </details>;
}

const emptyLine = () => ({ invoice_ref: "", amount_inr: "" });
function SplitForm({ invoices, busy, runAction }: Props) {
  const kn = useLanguage().language === "kn";
  const t = (en: string, ka: string) => (kn ? ka : en);
  const [ref, setRef] = useState("");
  const [day, setDay] = useState("");
  const [total, setTotal] = useState("");
  const [included, setIncluded] = useState(false);
  const [lines, setLines] = useState([emptyLine(), emptyLine()]);
  const byRef = new Map(invoices.map(i => [i.invoice_ref, i]));
  const buyer = (s: string) => {
    const inv = byRef.get(s);
    if (inv?.buyer_code) return "code:" + inv.buyer_code;
    const value = inv?.customer_name?.trim().toLowerCase();
    return !value || value === "unknown buyer" ? undefined : "alias:" + value;
  };
  const firstBuyer = buyer(lines[0].invoice_ref);
  const totalPaise = paise(total);
  const remaining = (totalPaise ?? 0n) - lines.reduce((sum, l) => sum + (paise(l.amount_inr) ?? 0n), 0n);
  const ready = Boolean(firstBuyer && ref.trim() && day && totalPaise !== null && totalPaise > 0n && remaining === 0n &&
    new Set(lines.map(l => l.invoice_ref)).size === lines.length &&
    lines.every(l => {
      const amt = paise(l.amount_inr);
      const max = paise(byRef.get(l.invoice_ref)?.outstanding_inr ?? "");
      return buyer(l.invoice_ref) === firstBuyer && amt !== null && amt > 0n && max !== null && amt <= max;
    }));
  const update = (index: number, change: Partial<ReturnType<typeof emptyLine>>) => {
    setLines(lines.map((l, n) => {
      if (n === index) return { ...l, ...change };
      if (index === 0 && change.invoice_ref !== undefined && buyer(change.invoice_ref) !== firstBuyer) return emptyLine();
      return l;
    }));
  };
  return <details className={panel}>
    <summary className="cursor-pointer font-semibold">{t("Split one receipt across invoices", "ಒಂದು ರಸೀದಿಯನ್ನು ಹಲವು ಬಿಲ್‌ಗಳಿಗೆ ವಿಭಜಿಸಿ")}</summary>
    <p className="text-muted-foreground">{t("Choose two or more invoices for one buyer. Each amount must fit its open balance. Use the exact receipt total. Check names manually when an invoice has no buyer ID.", "ಒಬ್ಬ ಖರೀದಿದಾರರ ಎರಡು ಅಥವಾ ಹೆಚ್ಚು ಬಿಲ್ ಆಯ್ಕೆಮಾಡಿ. ಪ್ರತಿ ಮೊತ್ತವು ಬಾಕಿಯ ಒಳಗಿರಬೇಕು. ನಿಖರ ರಸೀದಿ ಮೊತ್ತ ಬಳಸಿ. buyer_id ಇಲ್ಲದಿದ್ದರೆ ಹೆಸರನ್ನು ಪರಿಶೀಲಿಸಿ.")}</p>
    <fieldset disabled={busy} className="space-y-3">
      <div className="grid gap-2 sm:grid-cols-3">
        <label>{t("Split receipt reference", "ವಿಭಜಿತ ರಸೀದಿ ಉಲ್ಲೇಖ")}<Input maxLength={100} value={ref} onChange={e => setRef(e.target.value)} /></label>
        <label>{t("Payment date", "ಪಾವತಿ ದಿನಾಂಕ")}<Input type="date" value={day} onChange={e => setDay(e.target.value)} /></label>
        <label>{t("Receipt total (₹)", "ಒಟ್ಟು ರಸೀದಿ (₹)")}<Input inputMode="decimal" value={total} onChange={e => setTotal(e.target.value)} /></label>
      </div>
      {lines.map((l, index) => <div key={index} className="grid grid-cols-[minmax(0,2fr)_minmax(0,1fr)] gap-2">
        <label>{t("Invoice", "ಬಿಲ್")} {index + 1}
          <select className={selectStyle} value={byRef.has(l.invoice_ref) ? l.invoice_ref : ""} disabled={index > 0 && !firstBuyer}
            onChange={e => update(index, { invoice_ref: e.target.value })}>
            <option value="">{t("Choose invoice", "ಬಿಲ್ ಆಯ್ಕೆಮಾಡಿ")}</option>
            {invoices.filter(i => buyer(i.invoice_ref) && (!index || buyer(i.invoice_ref) === firstBuyer))
              .map(i => <option key={i.id} value={i.invoice_ref} disabled={lines.some((other, n) => n !== index && other.invoice_ref === i.invoice_ref)}>{label(i, kn)}</option>)}
          </select>
        </label>
        <label>{t("Amount", "ಮೊತ್ತ")} {index + 1} (₹)<Input inputMode="decimal" value={l.amount_inr} onChange={e => update(index, { amount_inr: e.target.value })}/></label>
        {lines.length > 2 && <button type="button" className="text-left text-primary underline" onClick={() => setLines(lines.filter((_, n) => n !== index))}>{t("Remove line", "ಸಾಲು ತೆಗೆಯಿರಿ")} {index + 1}</button>}
      </div>)}
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Button type="button" variant="outline" size="sm" disabled={lines.length >= 20} onClick={() => setLines([...lines, emptyLine()])}>{t("Add invoice", "ಬಿಲ್ ಸೇರಿಸಿ")}</Button>
        <span aria-live="polite" className="font-medium">{remaining < 0n ? t("Over by", "ಹೆಚ್ಚುವರಿ") : t("Remaining", "ಉಳಿದಿದೆ")} ₹{formatPaise(remaining)}</span>
      </div>
      <label className="flex items-center gap-2"><input type="checkbox" checked={included} onChange={e => setIncluded(e.target.checked)} />{t("Already included in the opening balance", "ಆರಂಭಿಕ ನಗದಿನಲ್ಲಿ ಈಗಾಗಲೇ ಸೇರಿದೆ")}</label>
      <Button type="button" size="sm" disabled={!ready} onClick={() => void runAction(async () => {
        // The receipt reference identifies the whole split, even after a reload or a timeout.
        const bytes = new TextEncoder().encode(ref.trim());
        const hash = new Uint8Array(await crypto.subtle.digest("SHA-256", bytes));
        const key = "ui-split-" + Array.from(hash, v => v.toString(16).padStart(2, "0")).join("");
        const result = await weeklyCashService.splitReceipt({
          receipt_ref: ref.trim(), received_date: day, receipt_amount_inr: total.trim(), already_in_opening_balance: included, lines
        }, key);
        setLines([emptyLine(), emptyLine()]); setRef(""); setTotal(""); setDay(""); setIncluded(false);
        return (result.idempotent_replay ? "Already recorded " : "Recorded ") + result.receipt_ref + " · ₹" + result.total_inr + " across " + lines.length + " invoices.";
      })}>{t("Save split receipt", "ವಿಭಜಿತ ರಸೀದಿ ಉಳಿಸಿ")}</Button>
    </fieldset>
  </details>;
}

export function CashReviewActions(props: Props) {
  const open = props.invoices.filter(i => {
    const val = paise(i.outstanding_inr);
    return val !== null && val > 0n;
  });
  if (!open.length) return null;
  return <>
    {props.can_review && <ReviewForm {...props} invoices={open} />}
    {props.can_allocate && <SplitForm {...props} invoices={open} />}
  </>;
}
