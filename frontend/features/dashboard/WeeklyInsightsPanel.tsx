"use client";

import { useQuery } from "@tanstack/react-query";
import { Download, RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useLanguage } from "@/context/language-context";
import { weeklyCashService, type WeeklyInsights } from "@/services/weekly-cash-service";

type Target = NonNullable<WeeklyInsights["sections"][number]["target"]>;

export function WeeklyInsightsPanel({businessId, navigate}: {
  businessId: number; navigate: (target: Target) => void;
}) {
  const kn = useLanguage().language === "kn";
  const lang = kn ? "kn" : "en";
  const t = (en: string, ka: string) => kn ? ka : en;
  const query = useQuery({
    queryKey: ["weekly-cash-insights", businessId, lang],
    queryFn: () => weeklyCashService.insights(businessId, lang),
    retry: false, staleTime: 0, refetchInterval: 60000,
  });
  const report = !query.isError && query.data?.business_id === businessId && query.data.language === lang
    ? query.data : undefined;
  const title = t("Weekly business review", "ವಾರದ ವ್ಯವಹಾರ ಪರಿಶೀಲನೆ");
  const labels = {
    expenses: t("Review expenses","ವೆಚ್ಚ ಪರಿಶೀಲಿಸಿ"), followups: t("Review follow-ups","ಬಾಕಿ ಪರಿಶೀಲಿಸಿ"),
    imports: t("Review imports","ಆಮದು ಪರಿಶೀಲಿಸಿ"), invoices: t("Review invoices","ಬಿಲ್ ಪರಿಶೀಲಿಸಿ"),
  };
  const caution = t("Based on saved records. Check coverage before making decisions. Keep downloaded reports private.",
    "ಉಳಿಸಿದ ದಾಖಲೆಗಳ ಆಧಾರಿತ ವಿಶ್ಲೇಷಣೆ. ನಿರ್ಧಾರಕ್ಕೂ ಮುನ್ನ ಮಾಹಿತಿ ಪರಿಶೀಲಿಸಿ. ವರದಿಯನ್ನು ಖಾಸಗಿಯಾಗಿ ಇರಿಸಿ.");
  const actions = report?.sections.filter(s => s.action) ?? [];
  const previous = t("Previous period", "ಹಿಂದಿನ ಅವಧಿ");
  const priorities = t("Checks in priority order", "ಆದ್ಯತೆಯ ಪ್ರಕಾರ ಪರಿಶೀಲನೆ");
  const source = t("See evidence","ಆಧಾರ ನೋಡಿ");
  function download() {
    if (!report || query.isFetching) return;
    const lines = [
      "UrsBiz · " + title, "#" + businessId + " · " + report.as_of + " IST", report.period,
      previous + " · " + report.previous, caution, "", priorities,
      ...actions.map((s,i) => (i+1) + ". " + s.action),
      ...report.sections.flatMap(s => ["", s.title, s.value, s.detail, source, ...s.evidence]),
    ];
    const url = URL.createObjectURL(new Blob(["\uFEFF" + lines.join("\r\n")], {type:"text/plain;charset=utf-8"}));
    const a = document.createElement("a");
    a.download = "UrsBiz-weekly-" + businessId + "-" + report.as_of + "-" + lang + ".txt";
    a.href = url;
    a.click();
    window.setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  return <section data-testid="weekly-insights" className="min-w-0 space-y-3 text-xs [overflow-wrap:anywhere]">
    <div className="flex flex-wrap items-center justify-between gap-2">
      <h4 className="text-sm font-semibold">{title}</h4>
      <div className="flex flex-wrap gap-2">
        <Button size="sm" type="button" variant="outline" disabled={query.isFetching} onClick={()=>void query.refetch()}>
          <RefreshCw className="mr-1 size-3" aria-hidden />{t("Refresh report","ನವೀಕರಿಸಿ")}
        </Button>
        <Button size="sm" type="button" disabled={!report || query.isFetching} onClick={download}>
          <Download className="mr-1 size-3" aria-hidden />{t("Save report","ವರದಿ ಉಳಿಸಿ")}
        </Button>
      </div>
    </div>
    {!report ? query.isLoading ? <p role="status">{t("Reading records…","ದಾಖಲೆ ಓದುತ್ತಿದೆ…")}</p> :
      <p role="alert">{t("Report unavailable. Try refreshing.","ವರದಿ ಲಭ್ಯವಿಲ್ಲ. ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.")}</p> : <>
      <div className="space-y-1">
        <p className="font-semibold">{report.period} · {t("As of","ಇಂದಿನ ದಿನಾಂಕ")} {report.as_of} IST</p>
        <p>{previous} · {report.previous}</p>
        <p className="text-muted-foreground">{caution}</p>
      </div>
      {actions.length > 0 && <div className="rounded-xl border border-primary/20 bg-primary/5 p-3">
        <h5 className="font-semibold">{priorities}</h5>
        <ol className="mt-2 divide-y divide-border">{actions.map((item,i) => {
          const target = item.target;
          return <li key={item.key} className="flex flex-wrap items-center gap-2 py-2">
            <span className="rounded-full bg-primary px-2 py-1 text-primary-foreground">{i+1}</span>
            <span className="min-w-0 flex-1 basis-48">{item.action}</span>
            {target && <Button type="button" size="sm" variant="outline" onClick={()=>navigate(target)}>{labels[target]}</Button>}
          </li>;
        })}</ol>
      </div>}
      <div className="grid min-w-0 gap-3 lg:grid-cols-2">
        {report.sections.map(s => <article key={s.key} data-testid={"insight-" + s.key}
          className="min-w-0 space-y-2 rounded-xl border border-border bg-card p-3">
          <h5 className="font-semibold text-muted-foreground">{s.title}</h5>
          <p className="text-base font-semibold tabular-nums">{s.value}</p>
          <p className="leading-relaxed">{s.detail}</p>
          <details className="border-t border-border pt-2">
            <summary className="cursor-pointer font-medium text-primary">{source}</summary>
            <ul className="mt-2 space-y-1.5 tabular-nums">{s.evidence.map((e,i)=><li key={i}>{e}</li>)}</ul>
          </details>
        </article>)}
      </div>
    </>}
  </section>;
}
