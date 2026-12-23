// Offline model for two fixed, fictional records. No storage, transport or account APIs.
// Node tests and the local browser use exactly this source.
"use strict";
const CorrectionPilot = (() => {
  const owner = "owner-01";
  const reviewer = "finance-02";
  const business = "DEMO-01";
  const fixtures = Object.freeze({
    customer: Object.freeze({
      side: "customer",
      payment: "REC-104",
      document: "INV-104",
      line: "AR-01",
      original: 1000000,
    }),
    supplier: Object.freeze({
      side: "supplier",
      payment: "PAY-208",
      document: "BILL-208",
      line: "AP-01",
      original: 800000,
    }),
  });
  const messages = Object.freeze({
    scope: "This person or record is outside the selected demo business.",
    owner: "Only the active demo owner can send this request.",
    reviewer: "A different, assigned finance reviewer is required.",
    amount: "Enter a positive amount with at most two decimal places.",
    excess: "The correction exceeds the amount still applied.",
    reason: "Give a reason using 3 to 160 characters.",
    fields: "The request format is invalid.",
    changed: "These details differ from the original request. Start a new review.",
    closed: "The payment or correction date is in a closed period.",
    stale: "Another correction changed this allocation. Review the new balance.",
    unknown: "Look up the original request before continuing.",
    finished: "This request has already been decided.",
    missing: "No matching demo request was found.",
    rollback: "Simulated interruption. No changes were saved.",
    limit: "The demo has reached 100 requests. Reset to start again.",
  });
  function check(ok, code) {
    if (!ok) throw Object.assign(new Error(messages[code]), { code });
  }
  function paise(text) {
    check(typeof text === "string" && /^(0|[1-9]\d{0,7})(?:\.\d{1,2})?$/.test(text), "amount");
    const [whole, part = ""] = text.split(".");
    const n = Number(whole) * 100 + Number(part.padEnd(2, "0"));
    check(Number.isSafeInteger(n) && n > 0, "amount");
    return n;
  }
  function money(n) {
    check(Number.isSafeInteger(n) && n >= 0, "amount");
    return "₹" + Math.floor(n / 100).toLocaleString("en-IN") + "." + String(n % 100).padStart(2, "0");
  }
  function totals(original, applied) {
    check(Number.isSafeInteger(applied) && applied >= 0 && applied <= original, "excess");
    return { applied, due: original - applied, unapplied: original - applied, cash: original };
  }
  function shape(record, fields) {
    check(
      record &&
        typeof record === "object" &&
        !Array.isArray(record) &&
        Object.keys(record).length === fields.length &&
        fields.every((k) => Object.hasOwn(record, k)),
      "fields",
    );
  }
  function day(date) {
    check(typeof date === "string" && /^2026-12-(0[1-9]|[12][0-9]|3[01])$/.test(date), "fields");
    return date;
  }
  const inputFields = ["business", "line", "id", "version", "amount", "reason", "date"];
  const commandFields = [...inputFields, "requester", "payment", "document", "side"];
  const same = (a, b) => commandFields.every((k) => a[k] === b[k]);
  const copy = (value) => structuredClone(value);
  const entry = (s, action, id, actor) =>
    s.history.push({ seq: s.history.length + 1, action, id, actor });
  const find = (s, id) => s.requests.find((q) => q.command.id === id);

  class Book {
    #s;
    constructor(side, { solo = false } = {}) {
      check(Object.hasOwn(fixtures, side), "scope");
      const record = fixtures[side];
      this.#s = {
        record,
        business,
        paid: "2026-12-12",
        through: null,
        version: 0,
        ownerActive: true,
        reviewerActive: !solo,
        pendingLookup: null,
        balances: totals(record.original, record.original),
        requests: [],
        postings: [],
        history: [],
      };
    }

    #access(actor) {
      const s = this.#s;
      check(
        actor &&
          actor.business === business &&
          ((actor.id === owner && s.ownerActive) || (actor.id === reviewer && s.reviewerActive)),
        "scope",
      );
    }
    #owner(actor) {
      this.#access(actor);
      check(actor.id === owner, "owner");
    }
    #reviewer(actor) {
      this.#access(actor);
      check(actor.id === reviewer && actor.id !== owner, "reviewer");
    }
    #ready() {
      check(!this.#s.pendingLookup, "unknown");
    }
    #validate(c) {
      const s = this.#s;
      check(s.ownerActive, "owner");
      check(c.version === s.version, "stale");
      check(!s.through || (s.paid > s.through && c.date > s.through), "closed");
      check(c.amount <= s.balances.applied, "excess");
    }
    #command(draft) {
      shape(draft, inputFields);
      const r = this.#s.record;
      check(draft.business === business && draft.line === r.line, "scope");
      check(
        typeof draft.id === "string" &&
          /^REQ-[0-9]{3,6}$/.test(draft.id) &&
          Number.isSafeInteger(draft.version) &&
          draft.version >= 0,
        "fields",
      );
      check(
        typeof draft.reason === "string" &&
          draft.reason.trim().length >= 3 &&
          draft.reason.trim().length <= 160 &&
          !/[\u0000-\u001f\u007f]/.test(draft.reason),
        "reason",
      );
      return {
        business,
        id: draft.id,
        version: draft.version,
        amount: paise(draft.amount),
        reason: draft.reason.trim(),
        date: day(draft.date),
        requester: owner,
        side: r.side,
        line: r.line,
        document: r.document,
        payment: r.payment,
      };
    }
    view(actor) {
      this.#access(actor);
      const s = this.#s;
      // An uncertain result must not leak through the visible totals or history.
      if (s.pendingLookup) return { pendingLookup: s.pendingLookup, business, record: copy(s.record) };
      return copy(s);
    }
    preview(actor, draft) {
      this.#owner(actor);
      this.#ready();
      const command = this.#command(draft);
      this.#validate(command);
      const before = this.#s.balances;
      return copy({ command, before, after: totals(before.cash, before.applied - command.amount) });
    }
    submit(actor, draft) {
      this.#owner(actor);
      this.#ready();
      const command = this.#command(draft);
      const existing = find(this.#s, command.id);
      if (existing) {
        check(same(existing.command, command), "changed");
        return copy(existing);
      }
      check(this.#s.requests.length < 100, "limit");
      const q = { ...this.preview(actor, draft), status: "pending" };
      const next = copy(this.#s);
      next.requests.push(q);
      entry(next, "requested", command.id, owner);
      this.#s = next;
      return copy(q);
    }
    #match(command) {
      shape(command, commandFields);
      const q = find(this.#s, command.id);
      check(q, "missing");
      check(same(q.command, command), "changed");
      return q;
    }
    cancel(actor, command, action) {
      if (action === "withdrawn") this.#owner(actor);
      else {
        check(action === "declined", "fields");
        this.#reviewer(actor);
      }
      this.#ready();
      const q = this.#match(command);
      check(q.status === "pending", "finished");
      const next = copy(this.#s);
      find(next, command.id).status = action;
      entry(next, action, command.id, actor.id);
      this.#s = next;
    }
    approve(actor, reviewed, fault = "none") {
      this.#reviewer(actor);
      this.#ready();
      check(["none", "before", "after", "rollback"].includes(fault), "fields");
      const q = this.#match(reviewed);
      const c = q.command;
      if (q.status === "applied") return copy(this.#s.postings.find((p) => p.id === c.id));
      check(q.status === "pending", q.status === "stale" ? "stale" : "finished");
      this.#validate(c);
      if (fault === "before") {
        this.#s = { ...this.#s, pendingLookup: c.id };
        return null;
      }
      // One synchronous state swap, with no await between version check and write.
      // Production would need a shared transactional database and independent identities.
      const next = copy(this.#s);
      const result = {
        ...c,
        reviewer: actor.id,
        before: next.balances,
        after: totals(next.record.original, next.balances.applied - c.amount),
      };
      next.balances = result.after;
      next.version += 1;
      next.postings.push(result);
      find(next, c.id).status = "applied";
      entry(next, "applied", c.id, actor.id);
      for (const item of next.requests) {
        if (item.status === "pending") {
          item.status = "stale";
          entry(next, "stale", item.command.id, "demo");
        }
      }
      check(fault !== "rollback", "rollback");
      if (fault === "after") next.pendingLookup = c.id;
      this.#s = next;
      return fault === "after" ? null : copy(result);
    }
    reconcile(actor, id) {
      this.#access(actor);
      check(this.#s.pendingLookup && this.#s.pendingLookup === id, "missing");
      const next = copy(this.#s);
      const saved = next.postings.find((p) => p.id === id);
      next.pendingLookup = null;
      entry(next, saved ? "found" : "absent", id, actor.id);
      this.#s = next;
      return saved ? copy(saved) : null;
    }
    exportReceipt(actor) {
      this.#access(actor);
      this.#ready();
      const { record, balances, version, postings } = this.#s;
      return copy({
        format: "UrsBiz-demo-v1",
        fictional: true,
        business,
        record,
        version,
        balances,
        postings,
      });
    }
    // Scenario controls change fixture conditions only. No roles are granted.
    simulate(kind, through) {
      this.#ready();
      const s = copy(this.#s);
      if (kind === "close") {
        day(through);
        check(!s.through || s.through <= through, "closed");
        s.through = through;
      } else if (kind === "revokeReviewer") s.reviewerActive = false;
      else if (kind === "revokeOwner") s.ownerActive = false;
      else check(false, "fields");
      entry(s, kind, null, "demo");
      this.#s = s;
    }
  }
  return Object.freeze({
    Book,
    business,
    fixtures,
    paise,
    money,
    totals,
    owner: Object.freeze({ id: owner, business }),
    reviewer: Object.freeze({ id: reviewer, business }),
  });
})();
if (typeof module !== "undefined" && module.exports) module.exports = CorrectionPilot;
