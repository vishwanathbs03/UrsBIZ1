"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Button } from "@/components/ui/button";
import { cashTrust } from "@/services/cash-trust-service";
import { weeklyCashService, type CashImportKind } from "@/services/weekly-cash-service";
import { inr } from "./cashSimulation";
import { assess, issueType, type Quality } from "./cashQuality";

type Jump = (
  target: "imports" | "invoices" | "trust" | "expenses" | "actions",
  kind?: CashImportKind,
) => void;
type Props = { kn: boolean; go: Jump; locked: boolean };
export function CashQualityCentre({ businessId, ...props }: Props & { businessId: number }) {
  const query = useQuery({
    queryKey: ["cash-quality", businessId],
    queryFn: async () => {
      const [trust, plan, follow] = await Promise.all([
        cashTrust.get(businessId),
        weeklyCashService.expensePlan(businessId),
        weeklyCashService.followUpCentre(businessId),
      ]);
      return assess(businessId, { trust, plan, follow });
    },
    retry: false,
    refetchOnMount: "always",
    gcTime: 0,
    refetchInterval: 60000,
  });
  const { kn } = props;
  return (
    <section
      data-testid="cash-quality"
      className="min-w-0 space-y-3 rounded-xl border border-border bg-card p-3 text-xs [overflow-wrap:anywhere]"
    >
      <header className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-base font-semibold">
          {kn ? "ನಗದು ದಾಖಲೆಗಳ ಗುಣಮಟ್ಟ" : "Cash data quality"}
        </h4>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={query.isFetching}
          onClick={() => void query.refetch()}
        >
          {kn ? "ನವೀಕರಿಸಿ" : "Refresh quality"}
        </Button>
      </header>
      {query.isError || (!query.isLoading && !query.data) ? (
        <p role="alert">
          {kn
            ? "ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಲು ಸಾಧ್ಯವಾಗಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ."
            : "Checks unavailable or records disagree. Refresh before using the results."}
        </p>
      ) : query.data ? (
        <QualityReport {...props} q={query.data} />
      ) : (
        <p role="status">{kn ? "ಪರಿಶೀಲಿಸಲಾಗುತ್ತಿದೆ…" : "Checking cash records…"}</p>
      )}
    </section>
  );
}

export function QualityReport({ q, kn, go, locked }: Props & { q: Quality }) {
  const t = (en: string, ka: string) => (kn ? ka : en);
  const c = q.checks;
  const titles = {
    blocked: t("Resolve before forecasting", "ಮುನ್ಸೂಚನೆಗೂ ಮೊದಲು ಸರಿಪಡಿಸಿ"),
    review: t("Review the evidence", "ದಾಖಲೆಗಳನ್ನು ಪರಿಶೀಲಿಸಿ"),
    clear: t("No flags in these checks", "ಈ ಪರಿಶೀಲನೆಯಲ್ಲಿ ತೊಂದರೆ ಕಂಡಿಲ್ಲ"),
  };
  const groups = {
    OPENING_CASH: t("Opening balance", "ಆರಂಭಿಕ ನಗದು"),
    OPEN_BILLS: t("Invoices", "ಬಿಲ್‌ಗಳು"),
    CLEARED_ALLOCATIONS: t("Receipts", "ರಸೀದಿಗಳು"),
    OBLIGATIONS: t("Confirmed obligations", "ದೃಢಪಟ್ಟ ಪಾವತಿಗಳು"),
  };
  const age = {
    missing: t("Missing", "ಲಭ್ಯವಿಲ್ಲ"),
    stale: t("Over seven days old", "ಏಳು ದಿನಗಳಿಗಿಂತ ಹಳೆಯದು"),
    future: t("Future date", "ಮುಂದಿನ ದಿನಾಂಕ"),
    current: t("Within seven days", "ಏಳು ದಿನಗಳ ಒಳಗೆ"),
  };
  const reasons: Record<string, string> = {
    "Invoice balance": t(
      "Compare gross amount with paid plus outstanding.",
      "ಒಟ್ಟು ಮೊತ್ತವನ್ನು ಪಾವತಿ ಮತ್ತು ಬಾಕಿಯೊಂದಿಗೆ ಹೋಲಿಸಿ.",
    ),
    "Paid amount vs allocations": t(
      "Match the paid amount to active receipt allocations.",
      "ರಸೀದಿ ಹಂಚಿಕೆ ಮತ್ತು ಪಾವತಿಯನ್ನು ಹೋಲಿಸಿ.",
    ),
    "Receipt vs credit": t(
      "Compare the receipt with allocations plus unused credit.",
      "ರಸೀದಿ ಮೊತ್ತವನ್ನು ಹಂಚಿಕೆ ಮತ್ತು ಉಳಿದ ಹಣದೊಂದಿಗೆ ಹೋಲಿಸಿ.",
    ),
    "Allocation needs review": t(
      "Check invoice, receipt status and allocated amount.",
      "ಬಿಲ್, ರಸೀದಿ ಸ್ಥಿತಿ ಮತ್ತು ಹಂಚಿಕೆ ಪರಿಶೀಲಿಸಿ.",
    ),
  };
  const refs = (rows: { ref: string }[]) =>
    rows
      .slice(0, 5)
      .map((r) => r.ref)
      .join(", ") + (rows.length > 5 ? " …" : "");
  return (
    <div className="space-y-3" lang={kn ? "kn" : "en"}>
      <div className="rounded-lg bg-secondary/40 p-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <strong className="text-sm">{titles[q.status]}</strong>
          <span>{q.today} IST</span>
        </div>
        <p className="mt-2 font-semibold">
          {t("Record coverage", "ದಾಖಲೆಗಳ ಲಭ್ಯತೆ")} · {q.found}/4 · {q.coverage}%
        </p>
        <progress
          className="w-full"
          max={4}
          value={q.found}
          aria-label={t("Record coverage", "ದಾಖಲೆಗಳ ಲಭ್ಯತೆ")}
        />
        <p className="text-muted-foreground">
          {t(
            "Counts categories with any saved records, including older entries. Even 100% cannot prove that every payment is recorded or correct.",
            "ಹಳೆಯ ದಾಖಲೆಗಳೂ ಸೇರಿವೆ. 100% ಇದ್ದರೂ ಎಲ್ಲಾ ಪಾವತಿಗಳು ಸರಿಯಾಗಿ ದಾಖಲಾಗಿವೆ ಎಂಬ ಖಾತರಿ ಇಲ್ಲ.",
          )}
        </p>
      </div>
      <p>
        {t(
          "Start with opening cash. Add only records that apply. A zero count may be valid.",
          "ಆರಂಭಿಕ ನಗದಿನಿಂದ ಪ್ರಾರಂಭಿಸಿ. ಅನ್ವಯಿಸುವ ದಾಖಲೆಗಳನ್ನು ಮಾತ್ರ ಸೇರಿಸಿ. ಶೂನ್ಯ ಸಂಖ್ಯೆಯೂ ಸರಿಯಾಗಿರಬಹುದು.",
        )}
      </p>
      <div className="grid grid-cols-2 gap-2 lg:grid-cols-4">
        {(Object.keys(groups) as (keyof typeof groups)[]).map((k, i) => (
          <button
            type="button"
            key={k}
            disabled={locked}
            onClick={() => go("imports", k)}
            className="rounded-lg border border-border p-3 text-left hover:bg-secondary disabled:opacity-60"
          >
            <strong>
              {i + 1}. {groups[k]} · {q.counts[k]}
            </strong>
            <span className="mt-1 block text-primary">{t("Open import", "ಆಮದು ತೆರೆಯಿರಿ")} →</span>
          </button>
        ))}
      </div>
      {locked && (
        <p role="status">
          {t(
            "Finish the current import or clear the selected file and control total before switching templates.",
            "ಮಾದರಿ ಬದಲಿಸುವ ಮೊದಲು ಈಗಿನ ಆಮದು ಪೂರ್ಣಗೊಳಿಸಿ ಅಥವಾ ಫೈಲ್ ಮತ್ತು ಒಟ್ಟು ಮೊತ್ತ ತೆರವುಗೊಳಿಸಿ.",
          )}
        </p>
      )}
      <article className="space-y-2 rounded-lg border border-border p-3">
        <h5 className="font-semibold">
          {t("Opening cash", "ಆರಂಭಿಕ ನಗದು")} · {age[q.freshness]} {q.opening && "· " + q.opening}{" "}
          {q.age !== null && q.age >= 0 && "· " + q.age + t(" days old", " ದಿನ ಹಳೆಯದು")}
        </h5>
        <p>
          {q.freshness === "missing"
            ? t(
                "Confirm one opening balance from your own records.",
                "ದಾಖಲೆಯಿಂದ ಆರಂಭಿಕ ನಗದು ದೃಢೀಕರಿಸಿ.",
              )
            : q.freshness === "current"
              ? t(
                  "Compare the opening with the source statement and review any pending corrections.",
                  "ಆರಂಭಿಕ ಮೊತ್ತವನ್ನು ಮೂಲ ದಾಖಲೆಯೊಂದಿಗೆ ಹೋಲಿಸಿ.",
                )
              : t(
                  "Check the date against the statement. Confirm a fresh opening before relying on the plan.",
                  "ದಿನಾಂಕ ಹೋಲಿಸಿ ಹೊಸ ಆರಂಭಿಕ ಮೊತ್ತ ಪರಿಶೀಲಿಸಿ.",
                )}
        </p>
        <p>
          {t("Balance or reference issues", "ಮೊತ್ತ ಅಥವಾ ಉಲ್ಲೇಖದ ಸಮಸ್ಯೆಗಳು")} · {c.issue_count}
        </p>
        {c.issues.length > 0 && (
          <details>
            <summary className="cursor-pointer">
              {t("Review differences", "ವ್ಯತ್ಯಾಸ ಪರಿಶೀಲಿಸಿ")} · {c.issues.length}/{c.issue_count}
            </summary>
            <ul className="list-disc pl-4">
              {c.issues.map((r, i) => (
                <li key={i}>
                  {r.ref} · {r.kind} ·{" "}
                  {reasons[r.kind] ??
                    t(
                      "Compare original references before changing any records.",
                      "ಮೂಲ ಉಲ್ಲೇಖಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
                    )}
                </li>
              ))}
            </ul>
          </details>
        )}
        <Button type="button" variant="outline" size="sm" onClick={() => go("trust")}>
          {t("Open Trust Centre", "ವಿಶ್ವಾಸ ಕೇಂದ್ರ")}
        </Button>
      </article>
      <article className="space-y-2 rounded-lg border border-border p-3">
        <h5 className="font-semibold">
          {t("Payments through", "ಈ ದಿನದವರೆಗಿನ ಪಾವತಿಗಳು")} {q.end}
        </h5>
        <p>
          {t("Possible duplicates or conflicts", "ನಕಲು ಅಥವಾ ವ್ಯತ್ಯಾಸಗಳ ಸಾಧ್ಯತೆ")} ·{" "}
          {q.flagged.length} {refs(q.flagged)}
        </p>
        <p>
          {t("Unlinked bills excluded from plan", "ಯೋಜನೆಯಲ್ಲಿ ಸೇರದ ಬಿಲ್‌ಗಳು")} · {q.excluded.length}{" "}
          {refs(q.excluded)}
        </p>
        <p>
          {t(
            "Verify references, due dates and amounts before adding a bill again. Repeated amounts can be legitimate.",
            "ಬಿಲ್ ಮತ್ತೆ ಸೇರಿಸುವ ಮೊದಲು ಉಲ್ಲೇಖ, ದಿನಾಂಕ ಮತ್ತು ಮೊತ್ತ ಪರಿಶೀಲಿಸಿ. ಒಂದೇ ಮೊತ್ತ ಬೇರೆ ಪಾವತಿಗಳಿಗೂ ಇರಬಹುದು.",
          )}
        </p>
        <Button type="button" variant="outline" size="sm" onClick={() => go("expenses")}>
          {t("Check expense plan", "ವೆಚ್ಚ ಯೋಜನೆ ಪರಿಶೀಲಿಸಿ")}
        </Button>
      </article>
      <article className="space-y-2 rounded-lg border border-border p-3">
        <h5 className="font-semibold">{t("Receipt reconciliation", "ರಸೀದಿ ಹೊಂದಾಣಿಕೆ")}</h5>
        <p>
          {t("Unmatched payment claims", "ಹೊಂದಿಕೆಯಾಗದ ಪಾವತಿ ಹೇಳಿಕೆಗಳು")} · {q.claims.length}{" "}
          {refs(q.claims)}
        </p>
        <p>
          {t("Unused customer credit", "ಉಳಿದ ಗ್ರಾಹಕರ ಹಣ")} · {inr(q.credit)} ·{" "}
          {t("Invoices without buyer codes", "ಗ್ರಾಹಕರ ಕೋಡ್ ಇಲ್ಲದ ಬಿಲ್‌ಗಳು")} · {c.alias_only}
        </p>
        <p>
          {t("Overdue outside holds", "ತಡೆ ಇಲ್ಲದ ಅವಧಿ ಮೀರಿದ ಬಿಲ್‌ಗಳು")} · {q.overdue.length}{" "}
          {refs(q.overdue)}
        </p>
        <p>
          {t(
            "An overdue invoice or unused credit alone cannot prove a missing payment. Compare cleared receipts with your statement in Trust Centre before contacting anyone.",
            "ಬಾಕಿ ಅಥವಾ ಉಳಿದ ಹಣ ಮಾತ್ರದಿಂದ ಪಾವತಿ ತಪ್ಪಿದೆ ಎನ್ನಲಾಗದು. ಸಂಪರ್ಕಿಸುವ ಮೊದಲು ರಸೀದಿಗಳನ್ನು ಮೂಲ ದಾಖಲೆಯೊಂದಿಗೆ ಹೋಲಿಸಿ.",
          )}
        </p>
        <div className="flex flex-wrap gap-2">
          <Button type="button" variant="outline" size="sm" onClick={() => go("invoices")}>
            {t("Review receipts", "ರಸೀದಿ ಪರಿಶೀಲಿಸಿ")}
          </Button>
          <Button type="button" variant="outline" size="sm" onClick={() => go("actions")}>
            {t("Review actions", "ಕಾರ್ಯಗಳನ್ನು ನೋಡಿ")}
          </Button>
        </div>
      </article>
      <details>
        <summary className="cursor-pointer font-semibold">
          {t("How to read these checks", "ಪರಿಶೀಲನೆಗಳ ವಿವರಣೆ")}
        </summary>
        <p>
          {t(
            "One point each for an opening, invoices, receipts and confirmed positive obligations. A missing forecast, negative total credit or a record discrepancy takes priority over coverage. Empty categories, flagged expenses, missing buyer codes, unmatched claims or unused credit need review. Up to five references per list and 50 balance issues are shown. Only the opening date is checked for freshness. No bank connection.",
            "ಆರಂಭಿಕ ನಗದು, ಬಿಲ್, ರಸೀದಿ ಮತ್ತು ದೃಢಪಟ್ಟ ಧನಾತ್ಮಕ ವೆಚ್ಚಕ್ಕೆ ತಲಾ ಒಂದು ಅಂಕ. ದಾಖಲೆ ವ್ಯತ್ಯಾಸಕ್ಕೆ ಆದ್ಯತೆ. ಪ್ರತಿ ಪಟ್ಟಿಯಲ್ಲಿ ಐದು ಉಲ್ಲೇಖ ಮತ್ತು 50 ಮೊತ್ತದ ವ್ಯತ್ಯಾಸಗಳವರೆಗೆ ತೋರಿಸಲಾಗುತ್ತದೆ. ಆರಂಭಿಕ ದಿನಾಂಕ ಮಾತ್ರ ಪರಿಶೀಲಿಸಲಾಗುತ್ತದೆ. ಬ್ಯಾಂಕ್ ಸಂಪರ್ಕವಿಲ್ಲ.",
          )}
        </p>
      </details>
    </div>
  );
}

export function ImportHelp({ issues, kn }: { issues: Record<string, unknown>[]; kn: boolean }) {
  const [search, setSearch] = useState("");
  const [limit, setLimit] = useState(20);
  const t = (a: string, b: string) => (kn ? b : a);
  const help = {
    opening: t(
      "Check the existing opening in Trust Centre before requesting a correction.",
      "ಆರಂಭಿಕ ನಗದನ್ನು ವಿಶ್ವಾಸ ಕೇಂದ್ರದಲ್ಲಿ ಪರಿಶೀಲಿಸಿ.",
    ),
    closed: t(
      "Ask the reviewer about the closed period. Keep the true date.",
      "ಮುಚ್ಚಿದ ಅವಧಿಯನ್ನು ಪರಿಶೀಲಿಸಿ. ನಿಜವಾದ ದಿನಾಂಕ ಉಳಿಸಿ.",
    ),
    total: t(
      "Fix invalid rows first, then compare the control total with the original file.",
      "ತಪ್ಪಾದ ಸಾಲು ಸರಿಪಡಿಸಿ ನಂತರ ಮೂಲ ಕಡತದ ಒಟ್ಟು ಮೊತ್ತ ಹೋಲಿಸಿ.",
    ),
    reference: t(
      "Match the ID against the original record. Remove only verified duplicate rows.",
      "ಮೂಲ ದಾಖಲೆಯ ಗುರುತು ಹೋಲಿಸಿ. ಖಚಿತ ನಕಲು ಮಾತ್ರ ತೆಗೆದುಹಾಕಿ.",
    ),
    date: t(
      "Verify the date and use YYYY-MM-DD or the template timestamp.",
      "ದಿನಾಂಕವನ್ನು YYYY-MM-DD ಅಥವಾ ಮಾದರಿಯಂತೆ ಬರೆಯಿರಿ.",
    ),
    amount: t(
      "Check the amount, sign and decimal places against the source.",
      "ಮೊತ್ತ, ಚಿಹ್ನೆ ಮತ್ತು ದಶಮಾಂಶ ಪರಿಶೀಲಿಸಿ.",
    ),
    other: t(
      "Compare required columns and values with the selected template.",
      "ಆಯ್ದ ಮಾದರಿಯ ಅಂಕಣ ಮತ್ತು ಮೌಲ್ಯಗಳನ್ನು ಹೋಲಿಸಿ.",
    ),
  };
  const matches = issues.filter(
    (r) =>
      !search.trim() ||
      String(r.row ?? 0) === search.trim() ||
      String(r.error ?? "")
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
  );
  return (
    <div data-testid="import-help" className="space-y-2">
      <p>
        {t(
          "Edit a copy of your file, select it again and run Preview. Data rows start at 1 after the header. Row 0 means the whole file.",
          "ಕಡತದ ಪ್ರತಿಯನ್ನು ತಿದ್ದಿ ಮತ್ತೆ ಆಯ್ಕೆ ಮಾಡಿ ಪರಿಶೀಲಿಸಿ. ಶೀರ್ಷಿಕೆಯ ನಂತರ ಸಾಲು 1. ಸಾಲು 0 ಎಂದರೆ ಇಡೀ ಕಡತ.",
        )}
      </p>
      <input
        type="search"
        aria-label={t("Search import errors", "ಆಮದು ದೋಷ ಹುಡುಕಿ")}
        placeholder={t("Data row or error text", "ಸಾಲು ಅಥವಾ ದೋಷ")}
        value={search}
        onChange={(e) => {
          setSearch(e.target.value);
          setLimit(20);
        }}
        className="w-full rounded-md border border-border bg-background p-2"
      />
      <p role="status">
        {t("Matches", "ಹೊಂದಾಣಿಕೆ")} · {matches.length}/{issues.length}
      </p>
      <ul className="space-y-2">
        {matches.slice(0, limit).map((r, i) => (
          <li key={i} className="[overflow-wrap:anywhere]">
            <strong>
              {t("Row", "ಸಾಲು")} {String(r.row ?? 0)} · {String(r.error ?? "Check this row.")}
            </strong>
            <p>{help[issueType(r)]}</p>
          </li>
        ))}
      </ul>
      {matches.length > limit && (
        <Button type="button" size="sm" variant="outline" onClick={() => setLimit(limit + 20)}>
          {t("Show more issues", "ಇನ್ನಷ್ಟು ದೋಷಗಳು")}
        </Button>
      )}
    </div>
  );
}
