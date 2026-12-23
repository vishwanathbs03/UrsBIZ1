import { test, expect, type Page } from "@playwright/test";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";
import { readFileSync } from "node:fs";

const html = pathToFileURL(resolve(process.env.URSBIZ_PILOT_FILE ||
  "../scripts/demo/correction_pilot/index.html")).href;
const faults = new WeakMap<Page, string[]>();
const button = (p: Page, name: string) => p.getByRole("button", {name, exact:true});
const click = (p: Page, name: string) => button(p,name).click();
const scenario = (p: Page, name: string) => p.locator("#scenario").selectOption(name);
const review = async (p: Page, send = "Send for review") => {
  await click(p,send);
  await click(p,"Review as Meera");
  await click(p,"Approve in demo");
};
test.beforeEach(async ({page})=>{
  const issues: string[] = [];
  faults.set(page,issues);
  page.on("pageerror",error=>issues.push(error.message));
  page.on("console",msg=>{if(msg.type()==="error") issues.push(msg.text());});
  page.on("request",r=>{ if(/^https?:/.test(r.url())) issues.push(r.url()); });
  await page.context().setOffline(true);
  await page.goto(html);
  await expect(page.locator("#editor")).toHaveText("Request a correction");
});
test.afterEach(async ({page})=>{
  expect(faults.get(page)).toEqual([]);
  expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
});
test("owner, reviewer, second partial and receipt export",async({page:p})=>{
  await expect(p.locator("#summary")).toContainText("₹7,500.00");
  await click(p,"Send for review");
  await expect(button(p,"Approve in demo")).toHaveCount(0);
  await expect(p.locator("#history .log")).toHaveCount(1);
  await click(p,"Review as Meera");
  await expect(p.locator("#desk")).toContainText("₹7,500.00");
  await click(p,"Approve in demo");
  await expect(p.locator("#editor")).toHaveText("Correction recorded");
  await click(p,"New correction"); await review(p);
  const download = p.waitForEvent("download");
  await click(p,"Export demo receipt");
  const file = await download;
  const data = JSON.parse(readFileSync(await file.path(),"utf8"));
  expect(data.postings.map((x:{id:string})=>x.id)).toEqual(["REQ-001","REQ-002"]);
  expect(data.balances).toEqual({cash:1000000,applied:500000,due:500000,unapplied:500000});
  await p.reload(); await expect(p.locator("#history")).toContainText("No requests yet");
});
test("supplier, full amount, exact input and plain-text reasons",async({page:p})=>{
  await click(p,"Supplier payment");
  await expect(p.locator("#summary")).toContainText("₹5,000.00");
  await p.locator("#amount").fill("1.123");
  await expect(button(p,"Send for review")).toBeDisabled();
  await p.locator("#amount").fill("8000.01");
  await expect(button(p,"Send for review")).toBeDisabled();
  await click(p,"Full amount");
  await p.locator("#reason").fill("<b>ಬಿಲ್</b>");
  await review(p);
  await expect(p.locator("#desk dd").last()).toHaveText("1");
  await expect(p.locator("#desk")).toContainText("<b>ಬಿಲ್</b>");
  await expect(p.locator("#desk b")).toHaveCount(0);
  await expect(p.locator("#summary tbody tr td:last-child")).toHaveText(["₹0.00","₹8,000.00","₹8,000.00","₹8,000.00"]);
});
test("duplicate submit and competing requests",async({page:p})=>{
  await scenario(p,"duplicate"); await review(p);
  await expect(p.locator("#history .log")).toHaveCount(2);
  p.once("dialog", d=>d.accept());
  await scenario(p,"race"); await review(p,"Send both requests");
  await expect(p.locator("#history")).toContainText("Stale request");
  await expect(p.locator("#history").getByText("Applied once")).toHaveCount(1);
  await expect(p.locator("#summary")).toContainText("₹4,000.00");
});
test("both lost outcomes require a lookup",async({page:p})=>{
  for (const fault of ["after","before"]) {
    if(fault==="before")p.once("dialog",d=>d.accept());
    await scenario(p,fault); await review(p);
    await expect(button(p,"Export demo receipt")).toBeDisabled();
    await expect(p.locator("#summary table")).toHaveCount(0);
    await expect(button(p,"Approve in demo")).toHaveCount(0);
    await click(p,"Look up REQ-001");
    if(fault==="before") await click(p,"Approve in demo");
    await expect(p.locator("#history").getByText("Applied once")).toHaveCount(1);
  }
});
test("solo, closed period, lost role and other business",async({page:p})=>{
  for(const kind of ["solo","closed","revoked","unrelated"]) {
    if(kind!=="solo")p.once("dialog",d=>d.accept());
    await scenario(p,kind); await click(p,"Send for review");
    await expect(button(p,"Review as Meera")).toHaveCount(0);
    if(kind==="unrelated"){
      await click(p,"Test other business");
      await expect(p.locator("#notice")).toContainText("outside");
    }
    await click(p,"Withdraw");
    await expect(button(p,"Export demo receipt")).toBeDisabled();
    await expect(p.locator("#summary tbody tr:first-child td:first-of-type")).toHaveText("₹10,000.00");
  }
});
test("decline, cancelled reset and interrupted transaction",async({page:p})=>{
  await click(p,"Send for review");
  p.once("dialog",d=>d.dismiss()); await click(p,"Reset case");
  await click(p,"Review as Meera"); await click(p,"Decline");
  await expect(p.locator("#history")).toContainText("Declined");
  p.once("dialog",d=>d.accept()); await scenario(p,"rollback");
  await review(p);
  await expect(p.locator("#notice")).toContainText("No changes were saved");
  await expect(button(p,"Export demo receipt")).toBeDisabled();
  await click(p,"Approve in demo");
  await expect(p.locator("#history").getByText("Applied once")).toHaveCount(1);
});
