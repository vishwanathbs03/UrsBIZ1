"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/button";
import { useLanguage } from "@/context/language-context";
import { weeklyCashService, type ReversalImpact, type CashAllocationItem } from "@/services/weekly-cash-service";

export interface ReversalReview {
  allocation: CashAllocationItem;
  businessId: number;
  reason: string;
}

export function AllocationReversalReview({ review, onCancel, onConfirm, busy }: {
  review: ReversalReview;
  onCancel: () => void;
  onConfirm: (snapshot: string) => void;
  busy: boolean;
}) {
  const kn = useLanguage().language === "kn";
  const [impact, setImpact] = useState<ReversalImpact | null>(null);
  const [failed, setFailed] = useState(false);
  const dialog = useRef<HTMLDialogElement>(null);
  const { receipt_ref, invoice_ref, allocated_inr } = review.allocation;
  // The API returns a two-decimal string. Keep the paise exact even for large allocations.
  const [whole, fraction] = allocated_inr.split(".");
  const amount = "₹" + BigInt(whole).toLocaleString("en-IN") + "." + fraction;

  useEffect(() => {
    const node = dialog.current;
    node?.showModal();
    return () => node?.close();
  }, []);

  useEffect(() => {
    let active = true;
    setImpact(null);
    setFailed(false);
    weeklyCashService.reversalPreview({
      allocation_id: review.allocation.allocation_id,
      business_id: review.businessId,
      expected_allocated_inr: allocated_inr,
    }).then(data => {
      if (!active) return;
      if (data.receipt_ref !== receipt_ref || data.invoice_ref !== invoice_ref || !data.snapshot) setFailed(true);
      else setImpact(data);
    }).catch(() => { if (active) setFailed(true); });
    return () => { active = false; };
  }, [review, allocated_inr, receipt_ref, invoice_ref]);

  return (
    <dialog ref={dialog} aria-labelledby="allocation-review-title" aria-describedby="allocation-review-info"
      onCancel={(event) => { event.preventDefault(); if (!busy) onCancel(); }}
      className="fixed inset-0 m-auto max-h-[90dvh] w-[calc(100%-2rem)] max-w-md overflow-y-auto rounded-xl border border-border bg-card p-5 text-left text-sm text-foreground shadow-xl backdrop:bg-black/60">
      <h3 id="allocation-review-title" className="text-base font-semibold">
        {kn ? "ಪೂರ್ಣ ಹಂಚಿಕೆಯನ್ನು ರದ್ದುಪಡಿಸಬೇಕೇ?" : "Reverse this full allocation?"}
      </h3>
      <p className="my-3 break-all text-2xl font-semibold tabular-nums">{amount}</p>
      <dl className="space-y-2 rounded-lg bg-muted/60 p-3 text-xs">
        {[
          [kn ? "ರಶೀದಿ" : "Receipt", receipt_ref],
          [kn ? "ಇನ್‌ವಾಯ್ಸ್" : "Invoice", invoice_ref],
          [kn ? "ಕಾರಣ" : "Reason", review.reason],
        ].map(([label, value]) => (
          <div key={label} className="grid grid-cols-[5rem_1fr] gap-2">
            <dt className="text-muted-foreground">{label}</dt>
            <dd className="min-w-0 break-words font-medium">{value}</dd>
          </div>
        ))}
      </dl>
      <div className="mt-3 text-xs" aria-live="polite">
        {impact ? <table className="w-full table-fixed text-right tabular-nums">
          <caption className="pb-2 text-left font-semibold">{kn ? "ಬದಲಾವಣೆಗಳ ಮುನ್ನೋಟ" : "Balance preview"}</caption>
          <thead><tr><th className="text-left">{kn ? "ವಿವರ" : "Balance"}</th><th>{kn ? "ಈಗ" : "Now"}</th><th>{kn ? "ನಂತರ" : "After"}</th></tr></thead>
          <tbody>{[
            [kn ? "ಬಾಕಿ" : "Invoice due", impact.invoice_before, impact.invoice_after],
            [kn ? "ಗ್ರಾಹಕರ ಕ್ರೆಡಿಟ್" : "Customer credit", impact.credit_before, impact.credit_after],
            [kn ? "ರಶೀದಿ ಮೊತ್ತ" : "Receipt total", impact.receipt_total, impact.receipt_total],
          ].map(([name, before, after]) => <tr key={name} className="border-t border-border">
            <th scope="row" className="py-2 text-left font-medium">{name}</th>
            <td className="break-all">₹{before}</td><td className="break-all font-semibold">₹{after}</td>
          </tr>)}</tbody>
        </table> : failed ? (kn ? "ಪರಿಶೀಲನೆ ವಿಫಲವಾಗಿದೆ. ರದ್ದುಮಾಡಿ, ಖಾತೆ ಮತ್ತು ಅವಧಿಯನ್ನು ಪರಿಶೀಲಿಸಿ." : "Balances could not be verified. Cancel and check the records and closed periods.") : (kn ? "ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…" : "Checking balances…")}
      </div>
      <p id="allocation-review-info" className="my-4 text-sm">
        {kn ? "ಈ ಹಂಚಿಕೆಯ ಪೂರ್ಣ ಮೊತ್ತ ಗ್ರಾಹಕರ ಕ್ರೆಡಿಟ್‌ಗೆ ಹಿಂತಿರುಗುತ್ತದೆ. ಹಣ ಮರುಪಾವತಿ ಆಗುವುದಿಲ್ಲ. ಭಾಗಶಃ ತಿದ್ದುಪಡಿ ಬೇಕಿದ್ದರೆ ರದ್ದುಮಾಡಿ."
          : "The full amount shown will return to customer credit. No money will be refunded. Cancel if you only need to correct part of this allocation."}
      </p>
      <div className="flex flex-wrap justify-end gap-2">
        <Button type="button" size="sm" variant="outline" disabled={busy} onClick={onCancel}>
          {kn ? "ರದ್ದುಮಾಡಿ" : "Cancel"}
        </Button>
        <Button type="button" size="sm" variant="destructive" disabled={busy || !impact} onClick={() => impact && onConfirm(impact.snapshot)}>
          {kn ? "ಪೂರ್ಣ ಹಂಚಿಕೆ ರದ್ದುಪಡಿಸಿ" : "Confirm full reversal"}
        </Button>
      </div>
    </dialog>
  );
}
