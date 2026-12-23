"use strict";
const { test } = require("node:test");
const assert = require("node:assert/strict");
const { Book, paise, money, fixtures, owner, reviewer, business } = require("./model.js");
const record = (b, patch = {}) => {
  const s = b.view(owner);
  return {
    business,
    id: "REQ-001",
    amount: "2500.00",
    date: "2026-12-20",
    reason: "Wrong invoice",
    line: s.record.line,
    version: s.version,
    ...patch,
  };
};
const submit = (b, patch) => b.submit(owner, record(b, patch)).command;
const fails = (code, fn) => assert.throws(fn, (e) => e.code === code);
const checks = (b, applied, num) => {
  const state = b.view(owner);
  const v = state.record.original;
  assert.deepEqual(state.balances, { applied, due: v - applied, unapplied: v - applied, cash: v });
  assert.equal(state.version, num);
  assert.equal(state.postings.length, num);
  assert.equal(state.history.filter((e) => e.action === "applied").length, num);
  assert.equal(new Set(state.postings.map((e) => e.id)).size, num);
};
test("strict decimal rupees convert to exact paise", () => {
  assert.equal(paise("0.01"), 1);
  assert.equal(paise("12.1"), 1210);
  assert.equal(money(12450726), "₹1,24,507.26");
  for (const x of [
    "0",
    "-20",
    "1.001",
    "01.00",
    "1e3",
    "2,500",
    "+4",
    " ",
    "",
    null,
    "0.",
    "0.00",
    "0.009",
    NaN,
    2500,
    {},
    true,
    "0x12",
    "9".repeat(70),
  ]) {
    fails("amount", () => paise(x));
  }
});
for (const [side, amount, remainder] of [
  ["customer", "2500.00", 750000],
  ["supplier", "3000", 500000],
]) {
  const start = fixtures[side].original;
  test(side + " preview, submit, apply once, retrieve", () => {
    const b = new Book(side);
    const d = record(b, { amount });
    const before = b.view(owner);
    const preview = b.preview(owner, d);
    assert.equal(preview.after.applied, remainder);
    assert.deepEqual(b.view(owner), before);
    const q = b.submit(owner, d);
    assert.equal(q.status, "pending");
    checks(b, start, 0);
    const receipt = b.approve(reviewer, q.command);
    assert.deepEqual(receipt.after, preview.after);
    assert.equal(receipt.reviewer, reviewer.id);
    assert.equal(receipt.requester, owner.id);
    assert.deepEqual(b.approve(reviewer, q.command), receipt);
    assert.equal(b.submit(owner, d).status, "applied");
    checks(b, remainder, 1);
  });
  test(side + " whole line and over-correction", () => {
    const b = new Book(side);
    fails("excess", () => submit(b, { amount: String(start / 100 + 1) }));
    b.approve(reviewer, submit(b, { amount: String(start / 100) }));
    checks(b, 0, 1);
    fails("excess", () => submit(b, { amount: "0.01", id: "REQ-002" }));
  });
  test(side + " competing submissions see the same starting version", async () => {
    const b = new Book(side);
    const a = submit(b, { amount: "6000" });
    const c = submit(b, { amount: "6000", id: "REQ-002" });
    const outcomes = await Promise.allSettled([a, c].map(async (x) => b.approve(reviewer, x)));
    assert.equal(outcomes.filter((x) => x.status === "fulfilled").length, 1);
    assert.equal(outcomes.find((x) => x.status === "rejected").reason.code, "stale");
    checks(b, start - 600000, 1);
  });
  test(side + " a fresh second review may use the same amount", () => {
    const b = new Book(side);
    b.approve(reviewer, submit(b));
    b.approve(reviewer, submit(b, { id: "REQ-002" }));
    checks(b, start - 500000, 2);
    fails("stale", () => submit(b, { id: "REQ-003", version: 0, amount: "0.01" }));
  });
  test(side + " amounts retain each paisa", () => {
    const b = new Book(side);
    for (let i = 0; i < 50; i++) {
      b.approve(reviewer, submit(b, { id: "REQ-" + String(i).padStart(3, "0"), amount: "0.01" }));
      checks(b, start - i - 1, i + 1);
    }
    b.approve(reviewer, submit(b, { id: "REQ-100", amount: String((start - 50) / 100) }));
    checks(b, 0, 51);
  });
  for (const fault of ["before", "after"])
    test(side + " resolve a lost response " + fault + " saving", () => {
      const b = new Book(side);
      const d = record(b, { amount });
      const c = b.submit(owner, d).command;
      assert.equal(b.approve(reviewer, c, fault), null);
      assert.equal(b.view(owner).balances, undefined);
      fails("unknown", () => b.exportReceipt(owner));
      fails("unknown", () => b.approve(reviewer, c));
      fails("unknown", () => b.submit(owner, d));
      fails("unknown", () => b.cancel(owner, c, "withdrawn"));
      fails("missing", () => b.reconcile(reviewer, "REQ-002"));
      const result = b.reconcile(reviewer, c.id);
      if (fault === "before") {
        assert.equal(result, null);
        checks(b, start, 0);
      } else assert.equal(result.id, c.id);
      b.approve(reviewer, c);
      checks(b, remainder, 1);
    });
  test(side + " simulated write failure restores every field", () => {
    const b = new Book(side);
    const c = submit(b);
    const prior = b.view(owner);
    fails("rollback", () => b.approve(reviewer, c, "rollback"));
    assert.deepEqual(b.view(owner), prior);
    b.approve(reviewer, c);
    checks(b, start - 250000, 1);
  });
}
test("no loose fields, invalid dates, empty or oversized reasons", () => {
  const b = new Book("customer");
  for (const patch of [
    { wrong: true },
    { date: "2026-12-32" },
    { version: true },
    { id: "__proto__" },
    { amount_paise: 3 },
  ]) {
    fails("fields", () => submit(b, patch));
  }
  for (const reason of ["  ", "aa", "a".repeat(161), null, "bad\ntext"])
    fails("reason", () => submit(b, { reason }));
  checks(b, 1000000, 0);
});
test("partial changes bind all details, including reason and version", () => {
  const b = new Book("customer");
  const c = submit(b);
  assert.deepEqual(submit(b, { amount: "2500" }), c);
  assert.equal(b.view(owner).history.length, 1);
  for (const patch of [
    { amount: "1" },
    { version: 7 },
    { date: "2026-12-21" },
    { reason: "Another reason" },
  ]) {
    fails("changed", () => submit(b, patch));
  }
  for (const k of Object.keys(c).filter((k) => k !== "id")) {
    fails("changed", () => b.approve(reviewer, { ...c, [k]: "changed" }));
  }
  fails("fields", () => b.approve(reviewer, { ...c, override: true }));
  checks(b, 1000000, 0);
});
test("self-approval and generic admin are denied, even for one paisa", () => {
  const b = new Book("customer");
  const c = submit(b, { amount: "0.01" });
  fails("reviewer", () => b.approve(owner, c));
  fails("scope", () => b.approve({ id: "Administrator", business }, c));
  fails("owner", () => b.submit(reviewer, record(b)));
  fails("reviewer", () => b.cancel(owner, c, "declined"));
  fails("owner", () => b.cancel(reviewer, c, "withdrawn"));
  checks(b, 1000000, 0);
});
test("unrelated business cannot read, submit, approve, export or reconcile", () => {
  const b = new Book("customer");
  const c = submit(b);
  for (const actor of [owner, reviewer]) {
    const other = { ...actor, business: "OTHER" };
    for (const call of [
      () => b.view(other),
      () => b.exportReceipt(other),
      () => b.submit(other, record(b)),
      () => b.approve(other, c),
      () => b.reconcile(other, c.id),
    ])
      fails("scope", call);
  }
  fails("scope", () => submit(b, { business: "OTHER" }));
  fails("scope", () => submit(b, { line: "AP-01" }));
  checks(b, 1000000, 0);
});
test("solo owners can only request and withdraw", () => {
  const b = new Book("supplier", { solo: true });
  const c = submit(b);
  fails("scope", () => b.approve(reviewer, c));
  fails("reviewer", () => b.approve(owner, c));
  b.cancel(owner, c, "withdrawn");
  checks(b, 800000, 0);
});
test("revocation is rechecked for both people", () => {
  for (const kind of ["revokeOwner", "revokeReviewer"]) {
    const b = new Book("customer");
    const c = submit(b);
    b.simulate(kind);
    fails(kind === "revokeOwner" ? "owner" : "scope", () => b.approve(reviewer, c));
    const active = kind === "revokeOwner" ? reviewer : owner;
    assert.equal(b.view(active).postings.length, 0);
  }
});
test("close-through date is inclusive for payment or effective date", () => {
  for (const [when, through] of [
    ["2026-12-20", "2026-12-12"],
    ["2026-12-09", "2026-12-09"],
  ]) {
    const b = new Book("customer");
    const c = submit(b, { date: when });
    b.simulate("close", through);
    fails("closed", () => b.approve(reviewer, c));
    fails("closed", () => submit(b, { date: when, id: "REQ-002" }));
    checks(b, 1000000, 0);
  }
});
test("withdrawal and decline prevent later approval", () => {
  for (const [actor, action] of [
    [owner, "withdrawn"],
    [reviewer, "declined"],
  ]) {
    const b = new Book("customer");
    const c = submit(b);
    b.cancel(actor, c, action);
    fails("finished", () => b.approve(reviewer, c));
    checks(b, 1000000, 0);
  }
});
test("external edits to copies cannot change stored figures or history", () => {
  const b = new Book("customer");
  const c = submit(b);
  const p = b.approve(reviewer, c);
  c.reason = "changed";
  p.after.applied = 0;
  const data = b.exportReceipt(owner);
  data.postings.splice(0);
  b.view(owner).balances.cash = 1;
  assert.equal(b.exportReceipt(owner).postings[0].reason, "Wrong invoice");
  checks(b, 750000, 1);
});
