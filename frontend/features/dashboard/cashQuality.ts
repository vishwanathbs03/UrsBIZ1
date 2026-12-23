import type { TrustOverview } from "@/services/cash-trust-service";
import type { ExpensePlan, FollowUpRow } from "@/services/weekly-cash-service";
import { baseline } from "./cashSimulation";

export type Sources = {
  trust: Pick<TrustOverview, "business_id" | "checks" | "opening_id"> & {
    week: Pick<TrustOverview["week"], "opening" | "opening_as_of">;
  };
  plan: ExpensePlan;
  follow: { business_id: number; as_of: string; rows: FollowUpRow[] };
};
function day(value: string) {
  if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return null;
  const ms = Date.parse(value);
  return Number.isFinite(ms) && new Date(ms).toISOString().slice(0, 10) === value ? ms : null;
}
export function assess(id: number, s: Sources) {
  const { trust, plan, follow } = s;
  if (
    !Number.isSafeInteger(id) ||
    id < 1 ||
    [trust, plan, follow].some((x) => x?.business_id !== id)
  )
    return null;
  const c = trust.checks,
    days = plan.days,
    now = day(follow.as_of);
  if (
    !c ||
    !trust.week ||
    now === null ||
    !Array.isArray(days) ||
    days.length !== 7 ||
    !Array.isArray(plan.rows) ||
    !Array.isArray(plan.unlinked) ||
    !Array.isArray(follow.rows) ||
    !Array.isArray(c.issues) ||
    ![c.invoice_count, c.receipt_count, c.issue_count, c.alias_only].every(
      (v) => Number.isSafeInteger(v) && v >= 0,
    ) ||
    c.issue_count < c.issues.length ||
    c.alias_only > c.invoice_count ||
    follow.rows.length > c.invoice_count ||
    typeof c.unallocated !== "string" ||
    !/^-?\d{1,30}\.\d\d$/.test(c.unallocated)
  )
    return null;
  for (let i = 0; i < 7; i++) if (day(days[i]) !== now + i * 86400000) return null;
  const exists = trust.week.opening != null;
  if (exists !== (trust.opening_id != null) || exists === (plan.opening_status === "missing"))
    return null;
  const opening = trust.week.opening_as_of?.slice(0, 10);
  const stamp = day(opening ?? "");
  if (
    exists &&
    (stamp === null ||
      typeof trust.week.opening !== "string" ||
      !/^-?\d{1,30}\.\d\d$/.test(trust.week.opening))
  )
    return null;
  const age = exists && stamp !== null ? (now - stamp) / 86400000 : null;
  const freshness = age === null ? "missing" : age < 0 ? "future" : age > 7 ? "stale" : "current";
  if (
    plan.opening_status !== freshness &&
    !(plan.opening_status === "review" && freshness === "current")
  )
    return null;
  const counts = {
    OPENING_CASH: Number(exists),
    OPEN_BILLS: c.invoice_count,
    CLEARED_ALLOCATIONS: c.receipt_count,
    OBLIGATIONS: plan.rows.length,
  };
  const found = Object.values(counts).filter((n) => n > 0).length;
  const flagged = plan.rows.filter((r) => r.due <= days[6] && (r.duplicate || r.mismatch));
  const excluded = plan.unlinked.filter((r) => r.due <= days[6]);
  const claims = follow.rows.filter((r) => r.review === "PAID_CLAIM_UNMATCHED");
  const overdue = follow.rows.filter(
    (r) => r.due < days[0] && r.group !== "hold" && r.review !== "PAID_CLAIM_UNMATCHED",
  );
  const credit = BigInt(c.unallocated.replace(".", ""));
  const blocked = !baseline(plan, id) || c.issue_count > 0 || credit < 0n;
  const review =
    found < 4 ||
    flagged.length > 0 ||
    excluded.length > 0 ||
    claims.length > 0 ||
    credit > 0n ||
    c.alias_only > 0;
  const status = blocked ? "blocked" : review ? "review" : "clear";
  return {
    counts,
    found,
    coverage: found * 25,
    age,
    opening,
    flagged,
    excluded,
    claims,
    overdue,
    credit,
    status,
    freshness,
    checks: c,
    today: days[0],
    end: days[6],
  } as const;
}
export type Quality = NonNullable<ReturnType<typeof assess>>;

export function issueType(issue: Record<string, unknown>) {
  const message = String(issue.error ?? "");
  if (issue.code === "OPENING_CONFLICT") return "opening";
  if (/^Cash records are closed/i.test(message)) return "closed";
  if (/^Control total mismatch/i.test(message)) return "total";
  if (/duplicate|conflicts with|already belongs|already exists/i.test(message)) return "reference";
  if (/date|YYYY-MM-DD|timestamp/i.test(message)) return "date";
  if (/amount|balance|paise|INR|decimal|positive/i.test(message)) return "amount";
  return "other";
}
