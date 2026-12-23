"use strict";
(() => {
  const { Book, business, owner, reviewer, money } = CorrectionPilot;
  const $ = (id) => document.getElementById(id);
  const el = (tag, text, css) => {
    const node = document.createElement(tag);
    if (text != null) node.textContent = text;
    if (css) node.className = css;
    return node;
  };
  const scenarios = {
    standard: "Send a request as Ravi, then switch to Meera for an independent review.",
    solo: "Ravi can request a correction. With nobody assigned to review, it must stay pending.",
    duplicate: "Send the same instruction twice. The original request ID should appear only once.",
    race: "Two requests use the same starting balance. Confirm one, then check why the other stops.",
    before: "The reply is lost before the change. Check the request ID before reviewing it again.",
    after: "The reply is lost after the change. Recover the saved result without applying it twice.",
    closed: "The period closes after submission. Review is blocked even if the preview looked valid.",
    revoked: "Meera loses her assignment before review. The owner can still withdraw the request.",
    rollback: "The first update stops midway. Check the balances, then retry the same request.",
    unrelated: "A reviewer from a different fictional business tries to open this case.",
  };
  const labels = {
    requested: "Requested",
    applied: "Applied once",
    stale: "Stale request",
    withdrawn: "Withdrawn",
    declined: "Declined",
    found: "Result recovered",
    absent: "No result found",
    close: "Period closed",
    revokeReviewer: "Access revoked",
  };
  const outsider = { id: reviewer.id, business: "DEMO-02" };
  const names = {
    [owner.id]: "Ravi · Owner",
    [reviewer.id]: "Meera · Finance reviewer",
    demo: "Scenario",
  };
  const desk = $("desk");
  const summary = $("summary");
  let side = "customer",
    scenario = "standard",
    stage,
    book,
    current,
    tried,
    projected,
    recent;
  const customer = () => side === "customer";
  const ownerView = () => book.view(owner);
  function notice(text = "", error = false) {
    $("notice").textContent = text;
    $("notice").hidden = !text;
    $("notice").dataset.error = String(error);
  }
  function act(callback) {
    try {
      callback();
    } catch (error) {
      if (!error.code) throw error;
      notice(error.message, true);
      $("notice").focus();
    }
  }
  function button(label, callback, primary = false) {
    const b = el("button", label, primary ? "primary" : "");
    b.type = "button";
    b.onclick = () => act(callback);
    return b;
  }
  function begin() {
    book = new Book(side, { solo: scenario === "solo" });
    stage = "draft";
    current = recent = projected = null;
    tried = false;
    $("scenario").value = scenario;
    $("tip").textContent = scenarios[scenario];
    for (const key of ["customer", "supplier"])
      $(key).setAttribute("aria-pressed", String(side === key));
    notice();
    render();
  }
  function change(nextSide, nextCase) {
    const state = ownerView();
    if (
      (state.pendingLookup || state.requests.length) &&
      !window.confirm("Clear this fictional case and its history?")
    ) {
      $("scenario").value = scenario;
      return;
    }
    side = nextSide;
    scenario = nextCase;
    begin();
  }
  function heading(title, text) {
    const h = el("h2", title);
    h.id = "editor";
    h.tabIndex = -1;
    desk.append(h, el("p", text, "byline"));
  }
  function details(pairs) {
    const dl = el("dl");
    for (const [term, value] of pairs) {
      const row = el("div");
      row.append(el("dt", term), el("dd", value));
      dl.append(row);
    }
    desk.append(dl);
  }
  function drawSummary(s) {
    summary.replaceChildren();
    $("version").textContent = s.pendingLookup ? "Paused" : "Version " + s.version;
    if (s.pendingLookup) {
      $("summary-title").textContent = "Balance check paused";
      summary.append(
        el(
          "p",
          "The outcome is uncertain. Look up " +
            s.pendingLookup +
            " to refresh the totals. Do not create a second correction.",
          "byline",
        ),
      );
      return;
    }
    const r = s.record;
    const before = projected?.before || s.balances;
    const after = projected?.after || s.balances;
    const result = stage === "result" && recent?.status === "applied";
    const preview = !!projected && !result;
    $("summary-title").textContent = result
      ? "Correction result"
      : preview
        ? "Balance preview"
        : "Current balances";
    summary.append(el("p", r.payment + "  /  " + r.document + "  ·  12 Dec 2026", "record"));
    const table = el("table");
    const tr = table.createTHead().insertRow();
    for (const title of [
      "Balance",
      result ? "Before" : "Current",
      result ? "After" : preview ? "If approved" : "Change",
    ]) {
      const th = el("th", title);
      th.scope = "col";
      tr.append(th);
    }
    const body = table.createTBody();
    const free = customer() ? "Customer credit" : "Unapplied payment";
    for (const [key, label] of [
      ["applied", "Still applied"],
      ["due", customer() ? "Invoice due" : "Bill due"],
      ["unapplied", free],
      ["cash", customer() ? "Cash received" : "Cash paid"],
    ]) {
      const row = body.insertRow();
      if (after[key] !== before[key]) row.className = "change";
      const th = el("th", label);
      th.scope = "row";
      row.append(th);
      row.insertCell().textContent = money(before[key]);
      row.insertCell().textContent = projected ? money(after[key]) : "—";
    }
    summary.append(table);
    const bar = el("div", null, "bar");
    const segment = el("span");
    segment.style.width = (100 * after.applied) / after.cash + "%";
    bar.append(segment);
    bar.setAttribute("aria-hidden", "true");
    const legend = el("div", null, "legend");
    legend.append(
      el("span", "Applied " + money(after.applied)),
      el("span", "Available " + money(after.unapplied)),
    );
    const box = el("div", null, "flag");
    box.append(
      el("strong", "Cash unchanged · " + money(after.cash)),
      document.createTextNode(
        customer()
          ? "The correction releases customer credit. No refund is issued."
          : "The supplier retains the original payment. No extra payment is sent.",
      ),
    );
    summary.append(bar, legend, box);
  }
  function drawHistory(s) {
    const history = $("history");
    history.replaceChildren();
    $("export").disabled = Boolean(s.pendingLookup || !s.postings?.length);
    if (s.pendingLookup || !s.history.length) {
      history.append(
        el(
          "p",
          s.pendingLookup
            ? "Waiting for the original result."
            : "No requests yet. Only completed corrections affect these demo balances.",
          "small",
        ),
      );
      return;
    }
    for (const item of [...s.history].reverse()) {
      const q = s.requests.find((x) => x.command.id === item.id);
      const row = el("div", null, "log");
      row.append(
        el("b", item.id || "Case"),
        el("span", names[item.actor]),
        el("span", q ? money(q.command.amount) : ""),
        el("em", labels[item.action]),
      );
      history.append(row);
    }
  }
  const draft = (s, index = 1) => ({
    id: "REQ-" + String(s.requests.length + index).padStart(3, "0"),
    line: s.record.line,
    business,
    version: s.version,
    amount: $("amount").value,
    reason: $("reason").value,
    date: "2026-12-20",
  });
  function form(s) {
    heading("Request a correction", "Ravi · Owner   /   " + business + "   /   20 Dec 2026");
    const label = el("label", "Correction amount (INR)");
    label.htmlFor = "amount";
    const row = el("div", null, "amount-row"),
      wrap = el("div", null, "input");
    const amount = el("input");
    amount.id = "amount";
    amount.inputMode = "decimal";
    amount.autocomplete = "off";
    amount.setAttribute("aria-describedby", "hint");
    const n = Math.min(s.balances.applied, scenario === "race" ? 600000 : customer() ? 250000 : 300000);
    const decimal = (x) => money(x).slice(1).replaceAll(",", "");
    amount.value = decimal(n);
    wrap.append("₹", amount);
    row.append(
      wrap,
      button("Full amount", () => {
        amount.value = decimal(s.balances.applied);
        update();
      }),
    );
    const hint = el("p", "", "hint");
    hint.id = "hint";
    const why = el("label", "Reason for correction");
    why.htmlFor = "reason";
    const reason = el("textarea");
    reason.id = "reason";
    reason.rows = 2;
    reason.maxLength = 160;
    reason.value = customer() ? "Applied to the wrong invoice" : "Applied to the wrong supplier bill";
    const send = button(
      scenario === "race" ? "Send both requests" : "Send for review",
      () => {
        const data = draft(s);
        current = book.submit(owner, data);
        let msg = "Request sent. The balances have not changed.";
        if (scenario === "duplicate") {
          book.submit(owner, data);
          msg = "Submitted twice with the same ID. One request is waiting for review.";
        } else if (scenario === "race") {
          book.submit(owner, { ...draft(s, 2), reason: "Second request on the same balance" });
          msg = "Two requests are pending on the same balance. Review the first to test the second.";
        } else if (scenario === "closed") book.simulate("close", "2026-12-12");
        else if (scenario === "revoked") book.simulate("revokeReviewer");
        stage = "waiting";
        notice(msg);
        render(true);
      },
      true,
    );
    const actions = el("div", null, "actions");
    actions.append(send);
    desk.append(label, row, hint, why, reason, actions);
    function update() {
      notice();
      try {
        projected = book.preview(owner, draft(s));
        hint.textContent =
          "Of " +
          money(s.balances.applied) +
          " applied, " +
          money(projected.after.applied) +
          " would remain.";
        hint.dataset.bad = "false";
        send.disabled = false;
      } catch (error) {
        if (!error.code) throw error;
        projected = null;
        hint.textContent = error.message;
        hint.dataset.bad = "true";
        send.disabled = true;
      }
      amount.setAttribute(
        "aria-invalid",
        String(send.disabled && hint.dataset.bad === "true" && reason.value.trim().length >= 3),
      );
      reason.setAttribute("aria-invalid", String(reason.value.trim().length < 3));
      drawSummary(s);
    }
    amount.oninput = reason.oninput = update;
    update();
  }
  function finish(id, text) {
    const s = ownerView();
    recent = s.requests.find((q) => q.command.id === id);
    stage = "result";
    current = null;
    notice(text);
    render(true);
  }
  function review(s) {
    const c = current.command;
    const waiting = stage === "waiting";
    const blocked = !s.reviewerActive || scenario === "unrelated" || !!s.through;
    projected = blocked ? null : current;
    heading(
      waiting ? "Awaiting review" : "Review the correction",
      waiting
        ? "Ravi · Requester   /   " + business
        : "Meera · Assigned finance reviewer   /   " + business,
    );
    details([
      ["Request", c.id + " · 20 Dec 2026"],
      ["Submitted by", "Ravi · Owner"],
      ["Allocation", c.payment + " → " + c.document],
      ["Amount", money(c.amount)],
      ["Reason", c.reason],
    ]);
    const actions = el("div", null, "actions");
    if (!blocked)
      desk.append(
        el(
          "p",
          "If approved, " +
            money(current.after.applied) +
            " stays applied and " +
            money(current.after.unapplied) +
            (customer()
              ? " becomes customer credit."
              : " remains with the supplier as an unapplied payment."),
          "small",
        ),
      );
    if (waiting) {
      const stop =
        scenario === "solo"
          ? "No reviewer is assigned. A solo owner cannot approve a correction."
          : scenario === "revoked"
            ? "Meera no longer has access. This request cannot be approved."
            : scenario === "closed"
              ? "12 Dec 2026 is now closed. The original payment falls in that period."
              : scenario === "unrelated"
                ? "The other business cannot open this request. Only Ravi’s view is shown."
                : "";
      if (stop) desk.append(el("p", stop, "explain warningBox"));
      actions.append(
        button("Withdraw", () => {
          for (const q of s.requests.filter((x) => x.status === "pending"))
            book.cancel(owner, q.command, "withdrawn");
          finish(c.id, "Pending requests withdrawn. The balances are unchanged.");
        }),
      );
      if (!blocked)
        actions.append(
          button(
            "Review as Meera",
            () => {
              book.view(reviewer);
              stage = "review";
              notice();
              render(true);
            },
            true,
          ),
        );
      else if (scenario === "unrelated")
        actions.append(button("Test other business", () => book.view(outsider)));
    } else {
      actions.append(
        button("Decline", () => {
          book.cancel(reviewer, c, "declined");
          const other = ownerView().requests.find((q) => q.status === "pending");
          if (other) {
            current = other;
            stage = "waiting";
            notice("First request declined. Review the next request.");
            render(true);
          } else finish(c.id, "Request declined. No change to the payment.");
        }),
        button(
          "Approve in demo",
          () => {
            const fault =
              !tried && ["before", "after", "rollback"].includes(scenario) ? scenario : "none";
            tried = true;
            const saved = book.approve(reviewer, c, fault);
            if (!saved) {
              stage = "lookup";
              notice();
              render(true);
              return;
            }
            if (scenario === "duplicate") book.approve(reviewer, c);
            const stale = ownerView().requests.find((q) => q.status === "stale");
            finish(
              c.id,
              scenario === "race" && stale
                ? stale.command.id + " is stale. Only one change was applied."
                : scenario === "duplicate"
                  ? "Repeated confirmation returned the same result. One correction applied."
                  : "Demo correction applied. Cash is unchanged.",
            );
          },
          true,
        ),
      );
    }
    desk.append(actions);
  }
  function render(focus = false) {
    const s = stage === "review" ? book.view(reviewer) : ownerView();
    desk.replaceChildren();
    projected = null;
    const step = stage === "draft" ? 0 : stage === "result" ? 2 : 1;
    [...$("steps").children].forEach(
      (n, i) => (n.className = i === step ? "on" : i < step ? "done" : ""),
    );
    if (stage === "draft") form(s);
    else if (s.pendingLookup) {
      heading("Check the original request", "Meera · Finance reviewer");
      desk.append(
        el(
          "p",
          "No confirmation arrived for " +
            s.pendingLookup +
            ". Further changes are paused until the result is known.",
          "explain warningBox",
        ),
      );
      const actions = el("div", null, "actions");
      actions.append(
        button(
          "Look up " + s.pendingLookup,
          () => {
            const found = book.reconcile(reviewer, s.pendingLookup);
            if (found)
              finish(found.id, "Recovered the original correction. No second change was made.");
            else {
              stage = "review";
              notice("The demo confirmed nothing was saved. Review the same request again.");
              render(true);
            }
          },
          true,
        ),
      );
      desk.append(actions);
    } else if (stage === "result") {
      const applied = recent.status === "applied";
      const c = recent.command;
      projected = applied ? recent : null;
      heading(
        applied ? "Correction recorded" : labels[recent.status],
        c.id + " · " + c.document + " · Demo only",
      );
      if (applied) desk.append(el("h3", money(c.amount), "result"));
      details([
        ["Requested by", "Ravi · Owner"],
        ["Decision", recent.status === "withdrawn" ? "Ravi · Owner" : "Meera · Finance reviewer"],
        ["Reason", c.reason],
        ["Corrections", String(s.postings.length)],
      ]);
      const actions = el("div", null, "actions");
      if (s.balances.applied && scenario === "standard" && s.requests.length < 100) {
        actions.append(
          button(
            "New correction",
            () => {
              stage = "draft";
              render(true);
            },
            true,
          ),
        );
      } else actions.append(button("Start again", () => change(side, scenario), true));
      desk.append(actions);
    } else review(s);
    drawSummary(s);
    drawHistory(s);
    if (focus) {
      $("editor").focus({ preventScroll: true });
      ($("notice").hidden ? desk : $("notice")).scrollIntoView({ block: "nearest" });
    }
  }
  $("scenario").onchange = () => change(side, $("scenario").value);
  $("reset").onclick = () => change(side, scenario);
  for (const key of ["customer", "supplier"])
    $(key).onclick = () => {
      if (side !== key) change(key, scenario);
    };
  $("export").onclick = () =>
    act(() => {
      const data = book.exportReceipt(owner);
      const url = URL.createObjectURL(
        new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
      );
      const a = el("a");
      a.download = "UrsBiz_demo_" + side + ".json";
      a.href = url;
      a.click();
      setTimeout(() => URL.revokeObjectURL(url), 2000);
    });
  function theme(dark) {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    $("theme").textContent = dark ? "Light mode" : "Dark mode";
  }
  $("theme").onclick = () => theme(document.documentElement.dataset.theme !== "dark");
  theme(matchMedia("(prefers-color-scheme: dark)").matches);
  begin();
})();
