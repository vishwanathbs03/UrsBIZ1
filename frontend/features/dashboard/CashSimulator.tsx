"use client";

import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { useLanguage } from "@/context/language-context";
import { Button } from "@/components/ui/button";
import { weeklyCashService, type ExpensePlan } from "@/services/weekly-cash-service";
import { baseline, breakEven, inr, parseINR, simulate } from "./cashSimulation";

export function CashSimulator({ businessId }: { businessId: number }) {
  const kn = useLanguage().language === "kn";
  const q = useQuery({
    queryKey: ["weekly-cash-plan", businessId],
    queryFn: () => weeklyCashService.expensePlan(businessId),
    retry: false,
    refetchInterval: 60000,
    staleTime: 0,
  });
  const plan = !q.isError ? q.data : undefined;
  const base = plan && baseline(plan, businessId);
  return (
    <section
      data-testid="cash-simulator"
      className="min-w-0 space-y-3 rounded-xl border border-border bg-card p-3 text-xs [overflow-wrap:anywhere]"
    >
      <header className="flex flex-wrap items-center justify-between gap-2">
        <h4 className="text-base font-semibold">
          {kn ? "ಏಳು ದಿನಗಳ ನಗದು ಲೆಕ್ಕ" : "Seven-day cash simulator"}
        </h4>
        <Button
          size="sm"
          type="button"
          variant="outline"
          disabled={q.isFetching}
          onClick={() => void q.refetch()}
        >
          {kn ? "ನವೀಕರಿಸಿ" : "Refresh figures"}
        </Button>
      </header>
      {plan && base ? (
        <CashTrial
          key={JSON.stringify([businessId, plan.days, plan.closes])}
          plan={plan}
          base={base}
          kn={kn}
        />
      ) : q.isLoading ? (
        <p role="status">{kn ? "ಲೋಡ್ ಆಗುತ್ತಿದೆ…" : "Loading plan…"}</p>
      ) : (
        <p role="alert">
          {kn
            ? "ಲೆಕ್ಕ ಲಭ್ಯವಿಲ್ಲ. ಆರಂಭಿಕ ನಗದು ಮತ್ತು ವೆಚ್ಚದ ಯೋಜನೆ ಪರಿಶೀಲಿಸಿ."
            : "Simulation unavailable. Verify the opening cash and seven-day expense plan, then refresh."}
        </p>
      )}
    </section>
  );
}
const defaults = {
  purchase: "0",
  receipt: "0",
  expense: "0",
  reserve: "0",
  expected: 0,
  delay: 2,
  buy: 0,
  spend: 0,
  fixed: "",
  margin: "",
};
export function CashTrial({
  plan,
  base,
  kn,
  initial = defaults,
}: {
  plan: ExpensePlan;
  base: bigint[];
  kn: boolean;
  initial?: typeof defaults;
}) {
  const t = (en: string, ka: string) => (kn ? ka : en);
  const [x, set] = useState(initial);
  const { days } = plan;
  const fields = {
    purchase: t("Purchase ₹", "ಖರೀದಿ ₹"),
    receipt: t("New collection ₹", "ಹೊಸ ವಸೂಲಿ ₹"),
    expense: t("Extra expense ₹", "ಹೆಚ್ಚುವರಿ ವೆಚ್ಚ ₹"),
    reserve: t("Cash reserve ₹", "ಕನಿಷ್ಠ ನಗದು ₹"),
    fixed: t("Fixed costs ₹", "ಸ್ಥಿರ ವೆಚ್ಚ ₹"),
    margin: t("Contribution margin %", "ಕೊಡುಗೆ ಅನುಪಾತ %"),
  };
  const names = {
    buy: t("Purchase date", "ಖರೀದಿ ದಿನಾಂಕ"),
    expected: t("Collection date", "ವಸೂಲಿ ದಿನಾಂಕ"),
    spend: t("Expense date", "ವೆಚ್ಚದ ದಿನಾಂಕ"),
    delay: t("Delay in days", "ವಿಳಂಬದ ದಿನಗಳು"),
  };
  const style =
    "mt-1 block w-full min-w-0 rounded-md border border-border bg-background p-2 text-sm text-foreground";
  function amount(k: keyof typeof fields) {
    const value = parseINR(x[k]);
    return (
      <label className="block min-w-0">
        {fields[k]}
        <input
          className={style}
          data-testid={"sim-" + k}
          type="text"
          inputMode="decimal"
          autoComplete="off"
          placeholder={k === "margin" ? "25" : "0.00"}
          value={x[k]}
          aria-invalid={value === null && x[k] !== ""}
          onChange={(e) => set({ ...x, [k]: e.target.value })}
        />
      </label>
    );
  }
  function date(k: keyof typeof names) {
    return (
      <label className="block min-w-0">
        {names[k]}
        <select
          className={style}
          data-testid={"sim-" + k}
          value={x[k]}
          onChange={(e) => set({ ...x, [k]: Number(e.target.value) })}
        >
          {days.map((d, i) => (
            <option key={d} value={k === "delay" ? i + 1 : i}>
              {k === "delay" ? i + 1 : d}
            </option>
          ))}
        </select>
      </label>
    );
  }
  const purchase = parseINR(x.purchase),
    receipt = parseINR(x.receipt),
    expense = parseINR(x.expense),
    reserve = parseINR(x.reserve);
  const fixed = parseINR(x.fixed),
    margin = parseINR(x.margin);
  const sales = fixed !== null && margin !== null ? breakEven(fixed, margin) : null;
  const cases =
    purchase !== null && receipt !== null && expense !== null && reserve !== null
      ? simulate(base, { ...x, purchase, receipt, expense, reserve })
      : null;
  const titles = [t("On time", "ಸಮಯಕ್ಕೆ"), t("Delayed", "ವಿಳಂಬ"), t("No collection", "ವಸೂಲಿ ಇಲ್ಲ")];
  const flags = plan.rows.filter((r) => r.due <= days[6] && (r.duplicate || r.mismatch)).length;
  const extras = plan.unlinked.filter((r) => r.due <= days[6]).length;
  return (
    <div className="space-y-4" lang={kn ? "kn" : "en"}>
      <p className="text-muted-foreground">
        {days[0]} – {days[6]} IST ·{" "}
        {t(
          "Uses closing balances from Suppliers & Expenses. Enter only amounts missing from that plan. Nothing is posted. Leaving this tab or a changed forecast resets the trial.",
          "ವೆಚ್ಚ ಯೋಜನೆಯ ದಿನಾಂತ್ಯದ ನಗದು ಆಧಾರ. ಯೋಜನೆಯಲ್ಲಿಲ್ಲದ ಮೊತ್ತ ಮಾತ್ರ ನಮೂದಿಸಿ. ಉಳಿಸುವುದಿಲ್ಲ. ಟ್ಯಾಬ್ ಅಥವಾ ಲೆಕ್ಕ ಬದಲಾದರೆ ಮರುಹೊಂದಿಸಲಾಗುತ್ತದೆ.",
        )}
      </p>
      {(flags > 0 || extras > 0) && (
        <p role="status" className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-3">
          {t(
            "Review before deciding. Flagged obligations included",
            "ನಿರ್ಧಾರಕ್ಕೂ ಮೊದಲು ಪರಿಶೀಲಿಸಿ. ಸೇರಿಸಿದ ಅನುಮಾನಾಸ್ಪದ ವೆಚ್ಚಗಳು",
          )}{" "}
          · {flags} · {t("Unlinked bills excluded", "ಸೇರಿಸದ ಬಿಲ್‌ಗಳು")} · {extras}
        </p>
      )}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {amount("purchase")}
        {date("buy")}
        {amount("receipt")}
        {date("expected")}
        {amount("expense")}
        {date("spend")}
        {amount("reserve")}
        {date("delay")}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p>
          {t(
            "Each day’s close must cover the reserve. All amounts in INR.",
            "ಪ್ರತಿ ದಿನದ ಕೊನೆಯಲ್ಲಿ ಕನಿಷ್ಠ ನಗದು ಇರಬೇಕು. ಎಲ್ಲಾ ಮೊತ್ತ ರೂಪಾಯಿಗಳಲ್ಲಿ.",
          )}
        </p>
        <Button size="sm" variant="outline" type="button" onClick={() => set(defaults)}>
          {t("Reset inputs", "ಮರುಹೊಂದಿಸಿ")}
        </Button>
      </div>
      {!cases ? (
        <p role="alert">
          {t(
            "Enter 0 or a positive amount, up to 12 digits and two decimals. Leave out commas.",
            "ಶೂನ್ಯ ಅಥವಾ ಧನಾತ್ಮಕ ಮೊತ್ತ ನಮೂದಿಸಿ. 12 ಅಂಕಿ ಮತ್ತು ಎರಡು ದಶಮಾಂಶದವರೆಗೆ. ಅಲ್ಪವಿರಾಮ ಬೇಡ.",
          )}
        </p>
      ) : (
        <>
          <div className="grid gap-3 lg:grid-cols-3">
            {cases.map((c, i) => (
              <article
                data-testid={"case-" + i}
                key={i}
                className="min-w-0 space-y-2 rounded-xl border border-border bg-secondary/30 p-3"
              >
                <h5 className="font-semibold">
                  {titles[i]} ·{" "}
                  {i === 2 ? "—" : days[c.arrival] || t("After this week", "ಈ ವಾರದ ನಂತರ")}
                </h5>
                <p className="text-muted-foreground">{t("Final close", "ಅಂತಿಮ ನಗದು")}</p>
                <strong className="block text-lg tabular-nums">{inr(c.closes[6])}</strong>
                <p>
                  {t("Lowest close", "ಕನಿಷ್ಠ ಮೊತ್ತ")} · {inr(c.low)}
                </p>
                <p>
                  {t("Days before negative cash", "ನಗದು ಋಣಾತ್ಮಕವಾಗುವ ಮೊದಲು ದಿನಗಳು")} · {c.runway}/7
                </p>
                {c.first >= 0 && (
                  <p>
                    {t("First shortfall", "ಮೊದಲ ಕೊರತೆ")} · {days[c.first]}
                  </p>
                )}
                <p className="font-semibold">
                  {c.need > 0n
                    ? t("Gap to reserve", "ಕನಿಷ್ಠ ನಗದಿನ ಕೊರತೆ") + " · " + inr(c.need)
                    : t("Reserve maintained", "ಕನಿಷ್ಠ ನಗದು ಉಳಿದಿದೆ")}
                </p>
                <p>
                  {t("Purchase limit on selected date", "ಆಯ್ದ ದಿನದ ಖರೀದಿ ಮಿತಿ")} ·{" "}
                  {c.capacity === null
                    ? t("Gap even without purchase", "ಖರೀದಿ ಇಲ್ಲದೆಯೂ ಕೊರತೆ")
                    : inr(c.capacity)}
                </p>
                {purchase !== 0n && (
                  <p>
                    {t("Earliest date that fits", "ಸಾಧ್ಯವಾದ ಮೊದಲ ದಿನ")} ·{" "}
                    {c.earliest < 0 ? t("None this week", "ಈ ವಾರ ಸಾಧ್ಯವಿಲ್ಲ") : days[c.earliest]}
                  </p>
                )}
              </article>
            ))}
          </div>
          <p aria-live="polite" className="rounded-lg bg-primary/10 p-3 font-medium">
            {cases[2].capacity === null
              ? t(
                  "Without the collection, the plan falls below your reserve even before adding this purchase. Review upcoming payments.",
                  "ವಸೂಲಿ ಆಗದಿದ್ದರೆ ಖರೀದಿ ಇಲ್ಲದೆಯೂ ಕೊರತೆ ಇದೆ. ಪಾವತಿಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
                )
              : cases[2].need > 0n
                ? t(
                    "To keep the reserve without this collection, reduce the purchase by ",
                    "ವಸೂಲಿ ಇಲ್ಲದೆ ಕನಿಷ್ಠ ನಗದು ಉಳಿಸಲು ಖರೀದಿಯನ್ನು ಇಷ್ಟು ಕಡಿಮೆ ಮಾಡಿ ",
                  ) + inr(cases[2].need)
                : t(
                    "The reserve holds for seven closes even if the new collection does not arrive. Check any unlisted costs.",
                    "ವಸೂಲಿ ಆಗದಿದ್ದರೂ ಏಳು ದಿನ ಕನಿಷ್ಠ ನಗದು ಉಳಿಯುತ್ತದೆ. ಬಿಟ್ಟ ವೆಚ್ಚಗಳನ್ನು ಪರಿಶೀಲಿಸಿ.",
                  )}
          </p>
          <details>
            <summary className="cursor-pointer font-semibold">
              {t("Daily balances & calculation", "ದಿನದ ಲೆಕ್ಕ ಮತ್ತು ವಿವರ")}
            </summary>
            <p className="my-2">
              {t(
                "Each close starts from that day’s plan. Add the collection once from its arrival onward. Deduct the purchase and extra expense once from their dates onward. The purchase limit uses the lowest remaining close less your reserve. Only these seven day-end balances are tested. Same-day payment order can change actual cash needs.",
                "ದಿನದ ಯೋಜನೆಗೆ ವಸೂಲಿ ದಿನದಿಂದ ಮೊತ್ತ ಸೇರಿಸಿ. ಖರೀದಿ ಮತ್ತು ವೆಚ್ಚವನ್ನು ಆಯಾ ದಿನದಿಂದ ಕಳೆಯಿರಿ. ಉಳಿದ ದಿನಗಳ ಅತಿ ಕಡಿಮೆ ನಗದಿನಿಂದ ಮೀಸಲು ಕಳೆದರೆ ಖರೀದಿ ಮಿತಿ. ಒಂದೇ ದಿನದ ಪಾವತಿ ಕ್ರಮ ಲೆಕ್ಕಕ್ಕೆ ಸೇರಿಲ್ಲ.",
              )}
            </p>
            <div className="overflow-x-auto">
              <table className="w-full whitespace-nowrap text-right tabular-nums">
                <thead>
                  <tr>
                    {[t("Day", "ದಿನ"), t("Original", "ಮೂಲ"), ...titles].map((h) => (
                      <th key={h} className="p-2">
                        {h}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {days.map((d, i) => (
                    <tr key={d} className="border-t border-border">
                      <th className="p-2">{d}</th>
                      {[base[i], ...cases.map((c) => c.closes[i])].map((v, j) => (
                        <td key={j} className="p-2">
                          {inr(v)}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </details>
        </>
      )}
      <details>
        <summary className="cursor-pointer font-semibold">
          {t("Break-even sales", "ಲಾಭ ನಷ್ಟ ಸಮವಾಗುವ ಮಾರಾಟ")}
        </summary>
        <p className="my-2">
          {t(
            "Use one period. Contribution margin is the share of sales left after variable costs. Break-even sales = fixed costs ÷ margin as a fraction. This separate estimate does not change cash.",
            "ಒಂದೇ ಅವಧಿ ಬಳಸಿ. ಬದಲಾಗುವ ವೆಚ್ಚ ಕಳೆದ ನಂತರ ಉಳಿಯುವ ಮಾರಾಟದ ಶೇಕಡಾವಾರು ಬಳಸಿ. ಸ್ಥಿರ ವೆಚ್ಚವನ್ನು ಆ ಅನುಪಾತದಿಂದ ಭಾಗಿಸಿ. ನಗದು ಲೆಕ್ಕ ಬದಲಾಗುವುದಿಲ್ಲ.",
          )}
        </p>
        <div className="grid grid-cols-2 gap-3">
          {amount("fixed")}
          {amount("margin")}
        </div>
        <p className="mt-2 font-semibold" role="status">
          {sales === null
            ? t(
                "Enter fixed costs and a margin above 0% up to 100%.",
                "ಸ್ಥಿರ ವೆಚ್ಚ ಮತ್ತು 0% ಕ್ಕಿಂತ ಹೆಚ್ಚು, 100% ವರೆಗಿನ ಅನುಪಾತ ನಮೂದಿಸಿ.",
              )
            : t("Sales needed", "ಬೇಕಾದ ಮಾರಾಟ") + " · " + inr(sales)}
        </p>
      </details>
    </div>
  );
}
