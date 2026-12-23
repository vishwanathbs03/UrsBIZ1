import type { ExpensePlan } from "@/services/weekly-cash-service";

export function parseINR(s: string): bigint | null {
  if (!/^\d{1,12}(?:\.\d{1,2})?$/.test(s)) return null;
  const [whole, fraction = ""] = s.split(".");
  return BigInt(whole) * 100n + BigInt(fraction.padEnd(2, "0"));
}
export function inr(n: bigint) {
  const v = n < 0n ? -n : n;
  return (
    (n < 0n ? "−₹" : "₹") +
    (v / 100n).toLocaleString("en-IN") +
    "." +
    String(v % 100n).padStart(2, "0")
  );
}
export function baseline(plan: ExpensePlan, businessId: number) {
  const { days, closes } = plan;
  if (
    plan.business_id !== businessId ||
    plan.opening_status !== "current" ||
    !Array.isArray(days) ||
    days.length !== 7 ||
    !Array.isArray(closes) ||
    closes.length !== 7
  )
    return null;
  for (let i = 0; i < 7; i++) {
    const d = days[i],
      v = closes[i];
    if (
      typeof d !== "string" ||
      !/^\d{4}-\d\d-\d\d$/.test(d) ||
      !Number.isFinite(Date.parse(d)) ||
      new Date(Date.parse(d)).toISOString().slice(0, 10) !== d ||
      Date.parse(d) !== Date.parse(days[0]) + 86400000 * i ||
      typeof v !== "string" ||
      !/^-?\d{1,30}\.\d\d$/.test(v)
    )
      return null;
  }
  return closes.map((s) => BigInt(s.replace(".", "")));
}
export type Trial = {
  receipt: bigint;
  purchase: bigint;
  expense: bigint;
  reserve: bigint;
  expected: number;
  delay: number;
  buy: number;
  spend: number;
};
const min = (a: bigint, b: bigint) => (a < b ? a : b);
export function simulate(base: bigint[], a: Trial) {
  const { receipt, purchase, expense, reserve, expected, delay, buy, spend } = a;
  if (
    base.length !== 7 ||
    [receipt, purchase, expense, reserve].some((v) => v < 0n) ||
    [expected, buy, spend].some((d) => !Number.isInteger(d) || d < 0 || d > 6) ||
    !Number.isInteger(delay) ||
    delay < 1 ||
    delay > 7
  )
    throw new RangeError("Invalid simulation");
  return [expected, expected + delay, 7].map((arrival) => {
    const before = base.map(
      (v, i) => v + (i >= arrival ? receipt : 0n) - (i >= spend ? expense : 0n),
    );
    const closes = before.map((v, i) => v - (i >= buy ? purchase : 0n));
    const first = closes.findIndex((v) => v < 0n);
    const low = closes.reduce(min);
    const capacity = before.reduce(min) < reserve ? null : before.slice(buy).reduce(min) - reserve;
    const earliest = before.findIndex((_, day) =>
      before.every((v, i) => v - (i >= day ? purchase : 0n) >= reserve),
    );
    return {
      arrival,
      closes,
      first,
      low,
      runway: first < 0 ? 7 : first,
      capacity,
      earliest,
      need: low < reserve ? reserve - low : 0n,
    };
  });
}
// Sales = fixed cost / contribution margin ratio. Round upwards to one paise.
export function breakEven(fixed: bigint, marginBps: bigint) {
  if (fixed < 0n || marginBps <= 0n || marginBps > 10000n) return null;
  return (fixed * 10000n + marginBps - 1n) / marginBps;
}
