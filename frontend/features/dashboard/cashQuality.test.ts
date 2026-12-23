import { test } from "node:test";
import assert from "node:assert/strict";
import { assess, issueType, type Sources } from "./cashQuality";
const sample = (): Sources => ({
  trust: {
    business_id: 7,
    opening_id: 1,
    week: { opening: "0.00", opening_as_of: "2026-12-21T12:00:00+05:30" },
    checks: {
      invoice_count: 2,
      receipt_count: 1,
      issue_count: 0,
      issues: [],
      alias_only: 0,
      unallocated: "0.00",
    },
  },
  plan: {
    business_id: 7,
    opening_status: "current",
    days: Array.from({ length: 7 }, (_, i) => "2026-12-" + (21 + i)),
    closes: Array(7).fill("0.00"),
    unlinked: [],
    rows: [
      {
        id: 1,
        ref: "OB",
        amount: "1.00",
        due: "2026-12-25",
        supplier: null,
        duplicate: false,
        mismatch: false,
        bill: null,
        category: "rent",
        label: "rent",
      },
    ],
  },
  follow: { business_id: 7, as_of: "2026-12-21", rows: [] },
});
test("zero opening is present", () => {
  const x = assess(7, sample())!;
  assert.equal(x.coverage, 100);
  assert.equal(x.status, "clear");
  assert.equal(x.age, 0);
});
test("missing opening", () => {
  const s = sample();
  s.trust.week = { opening: null };
  s.trust.opening_id = null;
  s.plan.opening_status = "missing";
  s.plan.closes = null;
  const x = assess(7, s)!;
  assert.equal(x.status, "blocked");
  assert.equal(x.coverage, 75);
  assert.equal(x.age, null);
});
for (const [d, state] of [
  ["13", "stale"],
  ["14", "current"],
  ["22", "future"],
] as const)
  test(state, () => {
    const s = sample();
    s.trust.week.opening_as_of = "2026-12-" + d;
    s.plan.opening_status = state;
    assert.equal(assess(7, s)?.status, state === "current" ? "clear" : "blocked");
  });
for (const k of ["trust", "follow", "plan"] as const)
  test("wrong business " + k, () => {
    const s = sample();
    s[k].business_id = 8;
    assert.equal(assess(7, s), null);
  });
test("day mismatch", () => {
  const s = sample();
  s.follow.as_of = "2026-12-20";
  assert.equal(assess(7, s), null);
});
test("mismatched snapshots", () => {
  const s = sample();
  s.plan.opening_status = "missing";
  assert.equal(assess(7, s), null);
});
test("missing schedule blocks", () => {
  const s = sample();
  s.plan.closes = null;
  assert.equal(assess(7, s)?.status, "blocked");
});
test("full coverage cannot hide a mismatch", () => {
  const s = sample();
  s.trust.checks.issue_count = 60;
  const x = assess(7, s)!;
  assert.equal(x.coverage, 100);
  assert.equal(x.status, "blocked");
});
test("blank optional records invite review", () => {
  const s = sample();
  s.plan.rows = [];
  s.trust.checks.receipt_count = 0;
  const x = assess(7, s)!;
  assert.equal(x.coverage, 50);
  assert.equal(x.status, "review");
});
test("positive credit is not a missing payment", () => {
  const s = sample();
  s.trust.checks.unallocated = "100000000000000.01";
  const x = assess(7, s)!;
  assert.equal(x.credit, 10000000000000001n);
  assert.equal(x.status, "review");
  assert.equal(x.claims.length, 0);
});
test("negative credit", () => {
  const s = sample();
  s.trust.checks.unallocated = "-0.01";
  assert.equal(assess(7, s)?.status, "blocked");
});
test("flag both reasons once, exclude next week", () => {
  const s = sample();
  const row = s.plan.rows[0];
  row.duplicate = row.mismatch = true;
  s.plan.unlinked = [row, { ...row, due: "2026-12-28" }];
  s.plan.opening_status = "review";
  const x = assess(7, s)!;
  assert.equal(x.flagged.length, 1);
  assert.equal(x.excluded.length, 1);
  assert.equal(x.status, "blocked");
});
test("claims kept separate from overdue", () => {
  const s = sample();
  const row = {
    id: 1,
    ref: "A",
    due: "2026-12-15",
    balance: "10.00",
    review: "PAID_CLAIM_UNMATCHED",
    group: "hold" as const,
    buyer_code: null,
    days_late: 6,
    pending: null,
    promise: null,
    checked: null,
  };
  s.follow.rows = [row, { ...row, id: 2, ref: "B", review: null, group: "check" }];
  const x = assess(7, s)!;
  assert.equal(x.claims[0].ref, "A");
  assert.equal(x.overdue.length, 1);
  assert.equal(x.overdue[0].ref, "B");
  assert.equal(x.status, "review");
});
test("do not mutate input", () => {
  const s = sample();
  const before = structuredClone(s);
  assess(7, s);
  assert.deepEqual(s, before);
});
test("invalid dates", () => {
  const s = sample();
  s.plan.days[3] = "2026-02-31";
  assert.equal(assess(7, s), null);
});
test("opening conflict code has priority", () =>
  assert.equal(issueType({ code: "OPENING_CONFLICT", error: "balance" }), "opening"));
for (const [error, kind] of [
  ["Control total mismatch: amount", "total"],
  ["Cash records are closed through 2026-12-10", "closed"],
  ["Duplicate reference in this file.", "reference"],
  ["Missing invoice_id.", "other"],
  ["Enter a positive promise amount.", "amount"],
  ["Invalid date.", "date"],
])
  test(kind, () => assert.equal(issueType({ error }), kind));
