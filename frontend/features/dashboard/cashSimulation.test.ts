import { test } from "node:test";
import assert from "node:assert/strict";
import { simulate, breakEven, inr, parseINR, baseline } from "./cashSimulation";
import type { ExpensePlan } from "@/services/weekly-cash-service";

const plan: ExpensePlan = {
  business_id: 2,
  days: Array.from({ length: 7 }, (_, i) => "2026-12-" + (20 + i)),
  closes: Array(7).fill("100.01"),
  opening_status: "current",
  rows: [],
  unlinked: [],
};
const a = {
  receipt: 3000000n,
  purchase: 5000000n,
  expense: 0n,
  reserve: 0n,
  expected: 1,
  delay: 3,
  buy: 2,
  spend: 0,
};
const base = [8000000n, 8000000n, 5000000n, 5000000n, 5000000n, 500000n, 500000n];
test("safe rupee grammar", () => {
  for (const x of ["", "1e3", "1,000", "-1", "0.009", " 1", "1234567890123", "1.", "+2"])
    assert.equal(parseINR(x), null);
});
test("Indian grouping and precision", () => {
  assert.equal(parseINR("01.1"), 110n);
  assert.equal(inr(-123456789n), "−₹12,34,567.89");
});
test("match plan", () => assert.deepEqual(baseline(plan, 2), Array(7).fill(10001n)));
test("reject another business", () => assert.equal(baseline(plan, 3), null));
for (const opening_status of ["missing", "stale", "review", "future"] as const)
  test(opening_status, () => assert.equal(baseline({ ...plan, opening_status }, 2), null));
test("reject broken schedule", () => {
  for (const days of [[], Array(7).fill("2026-02-31"), Array(7).fill("2026-01-01")])
    assert.equal(baseline({ ...plan, days }, 2), null);
});
test("reject malformed closes", () => {
  for (const closes of [null, [], Array(7).fill("1.2")])
    assert.equal(baseline({ ...plan, closes }, 2), null);
});
test("no double counting", () => {
  const [on, late, absent] = simulate(base, a);
  assert.deepEqual(on.closes, [
    8000000n,
    11000000n,
    3000000n,
    3000000n,
    3000000n,
    -1500000n,
    -1500000n,
  ]);
  assert.equal(late.closes[3], 0n);
  assert.equal(absent.low, -4500000n);
  assert.equal(on.capacity, 3500000n);
  assert.equal(on.earliest, -1);
  assert.equal(on.runway, 5);
});
test("no input mutation", () => {
  const src = base.slice();
  simulate(base, a);
  assert.deepEqual(base, src);
});
test("late beyond week", () => {
  const [, late, absent] = simulate(base, { ...a, delay: 6 });
  assert.deepEqual(late.closes, absent.closes);
});
test("expense and reserve", () => {
  const [r] = simulate(base, { ...a, expense: 1n, reserve: 2n });
  assert.equal(r.capacity, 3499997n);
  assert.equal(r.need, 1500003n);
});
test("early deficit survives later recovery", () => {
  const [r] = simulate(Array(7).fill(0n), { ...a, purchase: 1n, buy: 0 });
  assert.equal(r.runway, 0);
  assert.equal(r.earliest, 1);
  assert.equal(r.capacity, 0n);
});
test("pre-existing gap", () => {
  const [r] = simulate(Array(7).fill(-1n), a);
  assert.equal(r.capacity, null);
  assert.equal(r.earliest, -1);
});
test("zero is covered", () =>
  assert.equal(simulate(Array(7).fill(0n), { ...a, receipt: 0n, purchase: 0n })[0].runway, 7));
test("bounds", () => {
  for (const x of [{ delay: 0 }, { expected: 7 }, { spend: -1 }, { buy: 1.5 }, { reserve: -1n }])
    assert.throws(() => simulate(base, { ...a, ...x }));
});
test("break even rounds up", () => {
  assert.equal(breakEven(1n, 3000n), 4n);
  assert.equal(breakEven(1000000n, 2500n), 4000000n);
});
test("impossible margins", () => {
  for (const m of [-1n, 0n, 10001n]) assert.equal(breakEven(100n, m), null);
});
test("capacity and first viable date against independent brute force", () => {
  for (let seed = 0; seed < 80; seed++) {
    const b = base.map((_, i) => BigInt((seed * 11 + i * 7) % 19));
    const x = {
      ...a,
      receipt: 7n,
      expense: 2n,
      buy: seed % 7,
      spend: (seed + 3) % 7,
      purchase: 4n,
      reserve: 1n,
    };
    for (const r of simulate(b, x)) {
      const ok = (d: number, p: bigint) =>
        b.every(
          (v, i) =>
            v + (i >= r.arrival ? 7n : 0n) - (i >= x.spend ? 2n : 0n) - (i >= d ? p : 0n) >= 1n,
        );
      assert.equal(
        r.earliest,
        b.findIndex((_, i) => ok(i, 4n)),
      );
      let max: bigint | null = null;
      for (let p = 0n; p <= 25n; p++) if (ok(x.buy, p)) max = p;
      assert.equal(r.capacity, max);
    }
  }
});
