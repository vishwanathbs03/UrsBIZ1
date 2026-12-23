"use client";

import { useEffect, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useLanguage } from "@/context/language-context";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { weeklyCashService, type ActionKind } from "@/services/weekly-cash-service";

type Props = {
  businessId: number;
  busy: boolean;
  followLocked: boolean;
  promiseLocked: boolean;
  open: (
    mode: "promise" | "check" | "draft" | "review" | "hold",
    ref: string,
    text?: string,
  ) => void;
};

export function BusinessActions({ businessId, busy, followLocked, promiseLocked, open }: Props) {
  const kn = useLanguage().language === "kn";
  const t = (en: string, ka: string) => (kn ? ka : en);
  const [filter, setFilter] = useState("today");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [term, setTerm] = useState("");
  const typing = search.trim() !== term;
  useEffect(() => {
    if (!typing) return;
    const timer = window.setTimeout(() => {
      setPage(1);
      setTerm(search.trim());
    }, 300);
    return () => window.clearTimeout(timer);
  }, [search, typing]);
  const [preview, setPreview] = useState<{ id: number; kn: boolean } | null>(null);
  const q = useQuery({
    queryKey: ["business-actions", businessId, page, filter, term],
    enabled: !typing,
    queryFn: ({ signal }) => weeklyCashService.businessActions(businessId, page, filter, term, signal),
    retry: false,
    refetchInterval: 60000,
    staleTime: 0,
  });
  const data = !typing && !q.isError && q.data?.page === page && q.data?.business_id === businessId ? q.data : undefined;
  const locked = busy || typing || q.isFetching;
  const labels = {
    hold: t("Resolve hold internally", "ತಡೆಯ ಕಾರಣ ಪರಿಶೀಲಿಸಿ"),
    verify: t("Verify promise", "ಭರವಸೆ ಪರಿಶೀಲಿಸಿ"),
    pending: t("Review open draft", "ಕರಡು ಪರಿಶೀಲಿಸಿ"),
    check: t("Check receipts", "ರಸೀದಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ"),
    done: t("Checked today", "ಇಂದು ಪರಿಶೀಲಿಸಲಾಗಿದೆ"),
    wait: t("Upcoming", "ಮುಂದಿನವು"),
  };
  const kinds = {
    CHECK_COMPLETED: t("Checks logged", "ಪರಿಶೀಲನೆಗಳು"),
    PROMISE_RECORDED: t("Promises logged", "ದಾಖಲಿಸಿದ ಭರವಸೆಗಳು"),
    ASSIGNED: t("Drafts assigned", "ನಿಯೋಜಿಸಿದ ಕರಡುಗಳು"),
  };
  const tabs = { today: t("Today", "ಇಂದು"), ...labels, all: t("All", "ಎಲ್ಲಾ") };
  const rows = data?.rows ?? [];
  const pages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;
  function navigate(next: number) {
    setPreview(null);
    setPage(next);
  }
  return (
    <section
      data-testid="business-actions"
      className="min-w-0 space-y-4 rounded-xl border border-border bg-card p-3 text-xs [overflow-wrap:anywhere]"
    >
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h4 className="text-base font-semibold">
            {t("Business Action Centre", "ವ್ಯವಹಾರ ಕಾರ್ಯ ಕೇಂದ್ರ")}
          </h4>
          <p className="text-muted-foreground">
            {data?.as_of} IST ·{" "}
            {t(
              "Internal review only. No messages sent. Checks and promises add ₹0 to cash.",
              "ಆಂತರಿಕ ಪರಿಶೀಲನೆ ಮಾತ್ರ. ಸಂದೇಶ ಕಳುಹಿಸುವುದಿಲ್ಲ. ಪರಿಶೀಲನೆ ಮತ್ತು ಭರವಸೆಗಳಿಂದ ನಗದು ಹೆಚ್ಚುವುದಿಲ್ಲ.",
            )}
          </p>
        </div>
        <Button
          type="button"
          size="sm"
          variant="outline"
          disabled={locked}
          onClick={() => void q.refetch()}
        >
          {t("Refresh actions", "ನವೀಕರಿಸಿ")}
        </Button>
      </header>
      <Input
        type="search"
        maxLength={100}
        aria-label={t("Search actions", "ಕಾರ್ಯಗಳನ್ನು ಹುಡುಕಿ")}
        placeholder={t("Invoice or buyer code", "ಬಿಲ್ ಅಥವಾ ಗ್ರಾಹಕರ ಕೋಡ್")}
        value={search}
        onChange={(e) => {
          setSearch(e.target.value);
          setPreview(null);
        }}
      />
      {!data ? (
        <p role="status">
          {typing || q.isLoading
            ? t("Loading…", "ಲೋಡ್ ಆಗುತ್ತಿದೆ…")
            : t("Actions unavailable. Refresh to retry.", "ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.")}
        </p>
      ) : (
        <>
          <div>
            <h5 className="font-semibold">
              {t("Weekly progress", "ವಾರದ ಪ್ರಗತಿ")} · {data.since} – {data.as_of}
            </h5>
            <p className="mb-2 text-muted-foreground">
              {t(
                "Entries recorded, including today, compared with the prior seven days. Repeat checks count separately.",
                "ಇಂದು ಸೇರಿ ಏಳು ದಿನಗಳ ದಾಖಲೆಗಳು ಮತ್ತು ಹಿಂದಿನ ಏಳು ದಿನಗಳ ಹೋಲಿಕೆ. ಪ್ರತಿ ಪರಿಶೀಲನೆಯನ್ನು ಪ್ರತ್ಯೇಕವಾಗಿ ಎಣಿಸಲಾಗಿದೆ.",
              )}
            </p>
            <div className="grid gap-2 sm:grid-cols-3">
              {(Object.keys(kinds) as ActionKind[]).map((k) => (
                <div key={k} className="rounded-lg bg-secondary/50 p-3">
                  <p>{kinds[k]}</p>
                  <strong className="mr-2 text-xl">{data.current[k]}</strong>
                  <span className="text-muted-foreground">
                    {t("Previous", "ಹಿಂದಿನ")} {data.previous[k]}
                  </span>
                </div>
              ))}
            </div>
          </div>
          <details>
            <summary className="cursor-pointer font-medium">
              {t("Action history", "ಕಾರ್ಯಗಳ ಇತಿಹಾಸ")} ·{" "}
              {t("Latest 30 entries in 14 days", "14 ದಿನಗಳ ಇತ್ತೀಚಿನ 30 ದಾಖಲೆಗಳು")}
            </summary>
            <ol className="mt-2 divide-y divide-border">
              {data.history.map((h, i) => (
                <li key={i} className="py-2">
                  {h.date} · {h.ref} · {kinds[h.kind]}
                </li>
              ))}
            </ol>
            {!data.history.length && <p>{t("No recent entries", "ಇತ್ತೀಚಿನ ದಾಖಲೆಗಳಿಲ್ಲ")}</p>}
          </details>
          <div className="flex flex-wrap gap-1">
            {Object.entries(tabs).map(([key, label]) => (
              <Button
                key={key}
                type="button"
                size="sm"
                aria-pressed={filter === key}
                variant={filter === key ? "default" : "outline"}
                onClick={() => {
                  setFilter(key);
                  setPage(1);
                  setPreview(null);
                }}
              >
                {label} · {data.counts[key]}
              </Button>
            ))}
          </div>
          {(followLocked || promiseLocked) && (
            <p role="status">
              {t(
                "Finish or clear existing form entries before switching invoices in that form.",
                "ಬಿಲ್ ಬದಲಿಸುವ ಮೊದಲು ಹಿಂದಿನ ನಮೂದನ್ನು ಪೂರ್ಣಗೊಳಿಸಿ ಅಥವಾ ತೆರವುಗೊಳಿಸಿ.",
              )}
            </p>
          )}
          {!data.total && (
            <p>
              {t(
                "No matching tasks. Check Upcoming for future dates.",
                "ಹೊಂದುವ ಕಾರ್ಯಗಳಿಲ್ಲ. ಮುಂದಿನ ದಿನಾಂಕಗಳನ್ನು ನೋಡಿ.",
              )}
            </p>
          )}
          {rows.map((r) => {
            const amount =
              "₹" +
              BigInt(r.balance.split(".")[0]).toLocaleString("en-IN") +
              "." +
              r.balance.split(".")[1];
            const draft = preview?.kn
              ? `ನಮಸ್ಕಾರ, ಬಿಲ್ ${r.ref} (ಪಾವತಿ ದಿನಾಂಕ ${r.due}) ಗೆ ನಮ್ಮ ದಾಖಲೆಯ ಪ್ರಕಾರ ${amount} ಬಾಕಿ ಇದೆ. ದಯವಿಟ್ಟು ಪಾವತಿಯ ಸ್ಥಿತಿ ತಿಳಿಸಿ. ಈಗಾಗಲೇ ಪಾವತಿಸಿದ್ದರೆ ರಸೀದಿ ಸಂಖ್ಯೆ ತಿಳಿಸಿ. ಧನ್ಯವಾದಗಳು.`
              : `Hello, our records show ${amount} outstanding on invoice ${r.ref}, due ${r.due}. Could you confirm the payment status? If already paid, please share the receipt reference. Thank you.`;
            return (
              <article
                key={r.id}
                data-testid={"action-" + r.ref}
                className="space-y-2 rounded-lg border border-border p-3"
              >
                <div className="flex flex-wrap justify-between gap-2 font-semibold">
                  <span>
                    {r.ref} {r.buyer_code && "· " + r.buyer_code}
                  </span>
                  <span>{amount}</span>
                </div>
                <p>
                  <strong className="text-primary">{labels[r.queue]}</strong> ·{" "}
                  {t("Due", "ಪಾವತಿ ದಿನಾಂಕ")} {r.due} · {r.days_late} {t("days late", "ದಿನ ವಿಳಂಬ")}
                </p>
                {r.group === "hold" && (
                  <p>
                    {r.review || t("Check status", "ಸ್ಥಿತಿ ಪರಿಶೀಲಿಸಿ")} ·{" "}
                    {t("No reminder", "ಜ್ಞಾಪನೆ ಇಲ್ಲ")}
                  </p>
                )}
                {r.group === "promise" && (
                  <p>
                    {t("Promise", "ಭರವಸೆ")} · {r.promise || t("Date missing", "ದಿನಾಂಕ ಇಲ್ಲ")}
                  </p>
                )}
                {r.pending && (
                  <p>
                    {t("Pending draft", "ಬಾಕಿ ಕರಡು")} #{r.pending}
                  </p>
                )}
                {r.checked && (
                  <p>
                    {t("Last checked", "ಕೊನೆಯ ಪರಿಶೀಲನೆ")} · {r.checked}
                  </p>
                )}
                <div className="flex flex-wrap gap-2">
                  {r.queue === "hold" && (
                    <Button
                      size="sm"
                      type="button"
                      disabled={locked}
                      onClick={() => open("hold", r.ref)}
                    >
                      {t("Open invoices", "ಬಿಲ್‌ಗಳನ್ನು ತೆರೆಯಿರಿ")}
                    </Button>
                  )}
                  {r.pending && r.queue !== "hold" && (
                    <Button
                      type="button"
                      size="sm"
                      disabled={locked}
                      onClick={() => open("review", r.ref)}
                    >
                      {t("Open approvals", "ಅನುಮೋದನೆಗಳು")}
                    </Button>
                  )}
                  {["verify", "check"].includes(r.queue) && (
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={locked || followLocked}
                      onClick={() => open("check", r.ref)}
                    >
                      {t("Log a check", "ಪರಿಶೀಲನೆ ದಾಖಲಿಸಿ")}
                    </Button>
                  )}
                  {r.queue === "check" && (
                    <>
                      <Button
                        type="button"
                        size="sm"
                        variant="outline"
                        disabled={locked || promiseLocked}
                        onClick={() => open("promise", r.ref)}
                      >
                        {t("Record promise", "ಭರವಸೆ ದಾಖಲಿಸಿ")}
                      </Button>
                      <Button
                        type="button"
                        size="sm"
                        disabled={locked}
                        aria-expanded={preview?.id === r.id}
                        onClick={() => setPreview(preview?.id === r.id ? null : { id: r.id, kn })}
                      >
                        {t("Preview reminder", "ಜ್ಞಾಪನೆ ನೋಡಿ")}
                      </Button>
                    </>
                  )}
                </div>
                {r.queue === "check" && preview?.id === r.id && (
                  <div className="space-y-2 rounded-lg bg-secondary/40 p-3">
                    <button
                      className="underline"
                      type="button"
                      onClick={() => setPreview({ ...preview, kn: !preview.kn })}
                    >
                      {preview.kn ? "English" : "ಕನ್ನಡ"}
                    </button>
                    <p lang={preview.kn ? "kn" : "en"}>{draft}</p>
                    <p>
                      {t(
                        "Verify receipts before proposing a draft.",
                        "ಕರಡು ಸಲ್ಲಿಸುವ ಮೊದಲು ರಸೀದಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
                      )}
                    </p>
                    <Button
                      type="button"
                      size="sm"
                      variant="outline"
                      disabled={locked || followLocked}
                      onClick={() => open("draft", r.ref, draft)}
                    >
                      {t("Use in review form", "ಕರಡು ಬಳಸಿ")}
                    </Button>
                  </div>
                )}
              </article>
            );
          })}
          <div className="flex flex-wrap items-center gap-2">
            <span role="status">
              {page > pages
                ? t("Results changed. Return to page one.", "ಫಲಿತಾಂಶ ಬದಲಾಗಿದೆ. ಮೊದಲ ಪುಟಕ್ಕೆ ಹಿಂತಿರುಗಿ.")
                : t(`Page ${page} of ${pages} · ${data.total} tasks`, `ಪುಟ ${page} / ${pages} · ${data.total} ಕಾರ್ಯಗಳು`)}
            </span>
            {page > 1 && (
              <Button type="button" variant="outline" size="sm" disabled={locked}
                onClick={() => navigate(page > pages ? 1 : page - 1)}>
                {page > pages ? t("First page", "ಮೊದಲ ಪುಟ") : t("Previous page", "ಹಿಂದಿನ ಪುಟ")}
              </Button>
            )}
            {page < pages && (
              <Button type="button" variant="outline" size="sm" disabled={locked}
                onClick={() => navigate(page + 1)}>
                {t("Next page", "ಮುಂದಿನ ಪುಟ")}
              </Button>
            )}
          </div>
        </>
      )}
    </section>
  );
}
