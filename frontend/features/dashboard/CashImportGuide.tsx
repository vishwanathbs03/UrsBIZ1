"use client";

import { useQuery } from "@tanstack/react-query";
import { useLanguage } from "@/context/language-context";
import { weeklyCashService, type CashImportKind } from "@/services/weekly-cash-service";

const steps: [CashImportKind, string, string][] = [
  ["OPENING_CASH", "Opening cash", "ಆರಂಭಿಕ ನಗದು"],
  ["OPEN_BILLS", "Customer bills", "ಗ್ರಾಹಕರ ಬಿಲ್‌ಗಳು"],
  ["OBLIGATIONS", "Payments due", "ಪಾವತಿಸಬೇಕಾದ ಮೊತ್ತ"],
  ["CLEARED_ALLOCATIONS", "Receipts", "ಸ್ವೀಕೃತಿಗಳು"],
  ["PROMISES", "Promises", "ಭರವಸೆಗಳು"],
];

export function CashImportGuide({ businessId, selected, onSelect, busy }: {
  businessId: number;
  selected: CashImportKind;
  onSelect: (kind: CashImportKind) => void;
  busy: boolean;
}) {
  const kn = useLanguage().language === "kn";
  const { data, isError } = useQuery({
    queryKey: ["weekly-import-summary", businessId],
    queryFn: () => weeklyCashService.importSummary(businessId),
  });
  const counts = data?.business_id === businessId && !isError ? data.imports : undefined;
  return (
    <section className="space-y-2" aria-label={kn ? "ಆಮದು ಇತಿಹಾಸ" : "Import history"}>
      <p className="font-medium">{kn ? "ಮೊದಲು ಆರಂಭಿಕ ನಗದು ದಾಖಲಿಸಿ" : "Start with your opening balance"}</p>
      <p className="text-muted-foreground">
        {kn ? "ಅನ್ವಯಿಸುವ ಫೈಲ್‌ಗಳನ್ನು ಮಾತ್ರ ಸೇರಿಸಿ. ಸಂಖ್ಯೆಗಳು ಇದುವರೆಗಿನ ಆಮದುಗಳನ್ನು ತೋರಿಸುತ್ತವೆ."
          : "Choose only the files you need. Counts show all posted batches, including earlier weeks."}
      </p>
      {isError && <p role="status">{kn ? "ಆಮದು ಇತಿಹಾಸ ಲಭ್ಯವಿಲ್ಲ." : "Import history unavailable."}</p>}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
        {steps.map(([kind, label, kannada]) => (
          <button key={kind} type="button" disabled={busy} aria-pressed={selected === kind}
            onClick={() => onSelect(kind)}
            className="rounded-lg border border-border px-3 py-2 text-left text-xs hover:bg-muted aria-pressed:border-primary aria-pressed:bg-primary/5">
            <span className="block font-medium">{kn ? kannada : label}</span>
            <span className="mt-1 block text-muted-foreground">
              {counts ? (kn ? "ದಾಖಲಾಗಿದೆ " : "Posted ") + (counts[kind] ?? 0) : "—"}
            </span>
          </button>
        ))}
      </div>
      <p className="text-muted-foreground">{kn ? "ದಿನಾಂಕಕ್ಕೆ YYYY-MM-DD ಬಳಸಿ. ಮೊತ್ತಕ್ಕೆ ಎರಡು ದಶಮಾಂಶಗಳವರೆಗೆ ಮಾತ್ರ ಬರೆಯಿರಿ."
        : "Use YYYY-MM-DD for dates and up to two decimal places for INR. Promises do not increase cash."}</p>
    </section>
  );
}
