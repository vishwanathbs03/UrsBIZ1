# First-Time Wholesaler Demo Script (One Page)

**Goal:** Show how a wholesaler with ₹48,000 cash, a ₹45,000 supplier bill, ₹25,000 payroll, and a promised ₹24,000 buyer payment finds the ₹22,000 shortfall, explains its exact cause, tests what happens if the payment clears, and picks a safe next action — without developer help. Use **synthetic data only**.

## Setup (5 minutes)

1. Boot a disposable local session: `python -B scripts/demo/local_cash.py` and open `http://127.0.0.1:3000/register`.
2. Register a test user and create a fictional wholesale business (currency `INR`).
3. Open `/dashboard` and expand **Weekly Cash Review → Open Cash Workspace**.
4. Note the **Opening cash balance missing** alert (UrsBiz refuses to invent a forecast without an owner-confirmed opening balance).

## Step-by-Step Walkthrough (English or ಕನ್ನಡ)

| Step | Owner Action | What You Should See |
|---|---|---|
| **1. Import with blank CSV templates** | In **Imports**, download the template for each step and upload (Preview → Confirm):<br>• `OPENING_CASH`: today `09:00:00+05:30`, `INR`, `48000.00`, `OPEN-WH-1`<br>• `OPEN_BILLS`: `INV-240` (`Sri Ganesh Traders`, `BUYER-NORTH`, `24000.00`, `OPEN`), `INV-DISP` (`Sri Ganesh Traders`, `BUYER-SOUTH`, `6000.00`, `DISPUTED`), `INV-OLD` (`Lakshmi Mart`, `BUYER-EAST`, `5000.00`, `OPEN`)<br>• `CLEARED_ALLOCATIONS`: `REC-OLD`, `INV-OLD`, older date, `5000.00`, `already_in_opening_balance=YES`<br>• `OBLIGATIONS`: `SUP-45` (day +2, `45000.00`), `PAY-25` (day +4, `25000.00`)<br>• `PROMISES`: `PROM-24` (`INV-240`, day +3, `24000.00`, `OPEN`) | Every preview shows `0 issue(s)` before Confirm. `REC-OLD` does **not** raise opening cash. `PROM-24` is stored separately and adds **₹0**. |
| **2. Spot the shortfall & its cause** | Look at **Weekly Cash Review** and click **Inspect evidence & daily schedule** (works on desktop and 390px phone without clipping `Closing`). | **First Projected Shortfall:** `₹22,000.00` on day +4. Schedule shows `Opening balance` `₹48,000.00`, `SUP-45 −₹45,000.00` → `₹3,000.00`, `PAY-25 −₹25,000.00` → **`−₹22,000.00`**. Evidence lists `Promises Excluded: PROM-24`, `Already in Opening Cash: REC-OLD`, and `Holds (do not contact): INV-DISP`. |
| **3. Verify same-name buyers & disputes** | Open **Invoices & Receipts**. | Both invoices show `Sri Ganesh Traders`, distinguished by `BUYER-NORTH` (`INV-240`) vs `BUYER-SOUTH` (`INV-DISP`). `INV-DISP` shows a clear rose **`DISPUTED`** pill with its hold reason. |
| **4. Confirm follow-ups add ₹0 cash** | Open **Follow-Ups & Approvals**, enter `INV-240`, add a note, and click **Log Completed Check**. | Feedback reports `₹0.00` cash collected. Shortfall stays **`₹22,000.00`**. External messaging stays disabled. |
| **5. Test "what if the ₹24,000 clears?"** | Click **Simulate a payment →** on the main card (opens **Cash Simulator** directly). Enter `24000` in **New collection ₹** and pick day +3. | **On time** flips from `−₹22,000.00` to **`₹2,000.00`** (`Reserve maintained`). **No collection** stays `−₹22,000.00`. Base forecast is unchanged. |
| **6. Verify older receipt separation** | Open **Outcomes**. | `REC-OLD` appears under **Already in opening cash** (`₹5,000.00`). New receipt cash stays **`₹0.00`**. |
| **7. Check report & ಕನ್ನಡ agreement** | Open **Weekly Insights**, click **Save report**, then toggle **ಕನ್ನಡ** in the top bar and save again. | Both screens and downloaded `.txt` reports agree on **`₹22,000.00`** and day +4, with card title, workspace tabs, and `ಮೊದಲ ಕೊರತೆ` translated. No email address appears in the file. |

## Safe Next Actions for the Owner

- **Before payroll (day +4):** Internally verify `INV-240` (`BUYER-NORTH`) — never chase `INV-DISP` (`BUYER-SOUTH`, held for dispute).
- **If `INV-240` might slip:** Open **Suppliers & Expenses → Try another date** to test moving `SUP-45` without mutating any record.
- **When money actually hits the bank:** Record the cleared receipt in **Invoices & Receipts** (leave **Already included in confirmed opening balance** unchecked for new receipts).

**Reproducible automated check:** `frontend/e2e/wholesaler-journey.spec.ts` (`desktop-light` and `mobile-light`).
**Status:** Local synthetic pilot only. Live posting and external messaging remain disabled; **R42 on HOLD**.
