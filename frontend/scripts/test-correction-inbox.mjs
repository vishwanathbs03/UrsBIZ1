import assert from "node:assert/strict";
import { test } from "node:test";
import * as namespace from "../features/dashboard/correction-inbox-rules.ts";
const { amountIssue, feedbackText, reviewError } = namespace.default ?? namespace;

for (const value of ["0", "00", "0.0", "0.00", "-1", "1e2", "1,000", "1.001", "1\n", "", "1000000000000000"]) {
  test(`reject invalid proposal ${JSON.stringify(value)}`, () => assert.ok(amountIssue(value, "3000.25")));
}
for (const value of ["0.01", "00.10", "3000.25"]) {
  test(`allow ${value}`, () => assert.equal(amountIssue(value, "3000.25"), null));
}
test("compare the final paisa exactly, including beyond Number precision", () => {
  assert.ok(amountIssue("3000.26", "3000.25"));
  assert.ok(amountIssue("999999999999999.99", "999999999999999.98"));
  assert.equal(amountIssue("999999999999999.99", "999999999999999.99"), null);
  assert.ok(amountIssue("0.01", "invalid"));
});
test("show approved public reasons and handle unexpected responses", () => {
  const duplicate = "There is already an open review for this allocation.";
  assert.equal(reviewError(409, duplicate), duplicate);
  for (const status of [0, 401, 403, 404, 409, 422, 500]) {
    assert.ok(reviewError(status, "internal details"));
    assert.ok(!reviewError(status, "internal details").includes("internal details"));
  }
  assert.match(reviewError(500, duplicate), /confirm/);
});

test("Kannada feedback retains the exact limit and translates known decisions", () => {
  const tooMuch = amountIssue("123.46","123.45");
  assert.equal(feedbackText(tooMuch,false),tooMuch);
  assert.match(feedbackText(tooMuch,true),/₹123\.45/);
  for (const message of [amountIssue("0"),reviewError(409),reviewError(500),"Review recorded. Balances are unchanged."]) {
    assert.match(feedbackText(message,true),/[\u0c80-\u0cff]/);
  }
});
