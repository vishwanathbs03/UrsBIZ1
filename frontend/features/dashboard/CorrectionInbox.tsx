"use client";

import {useId, useState} from "react";
import {useQuery} from "@tanstack/react-query";
import {useLanguage} from "@/context/language-context";
import {useAuth} from "@/hooks/use-auth";
import {Button} from "@/components/ui/button";
import {Input} from "@/components/ui/input";
import {amountIssue, feedbackText, reviewError} from "./correction-inbox-rules";
import {ApiError, apiClient} from "@/services/api-client";
import type {CashAllocationItem} from "@/services/weekly-cash-service";

type Item = {id:number; allocation_id:number; remaining:string; correction:string; state:string;
  invoice:string|null; receipt:string|null; mine:boolean; reason:string};
type Inbox = {business_id:number; version:number; can_request:boolean; can_review:boolean; items:Item[]; history?:{request_id:number; action:string; correction:string; decided_at:string}[]};
const path="/api/v1/finance/correction-inbox";

export function CorrectionInbox({business, allocations}:{business:number; allocations:CashAllocationItem[]}) {
  const {user}=useAuth();
  const {language} = useLanguage();
  const kn = language === "kn";
  const label = (english: string, kannada: string) => kn ? kannada : english;
  const decisionLabels: Record<string, string> = {
    ALLOCATION_RECOMMENDED: label("Recommended", "ಶಿಫಾರಸು ಮಾಡಲಾಗಿದೆ"),
    ALLOCATION_DECLINED: label("Declined", "ತಿರಸ್ಕರಿಸಲಾಗಿದೆ"),
    ALLOCATION_WITHDRAWN: label("Withdrawn", "ಹಿಂಪಡೆಯಲಾಗಿದೆ"),
  };
  const stateLabels: Record<string, string> = {
    Pending: label("Pending", "ಪರಿಶೀಲನೆಗೆ ಬಾಕಿ"), Expired: label("Expired", "ಅವಧಿ ಮುಗಿದಿದೆ"),
    Unavailable: label("Unavailable", "ಲಭ್ಯವಿಲ್ಲ"), Changed: label("Changed", "ಬದಲಾಗಿದೆ"),
  };
  const [open,setOpen]=useState(false);
  const [reason,setReason]=useState("");
  const [amount,setAmount]=useState("");
  const [line,setLine]=useState("");
  const [message,setMessage]=useState("");
  const [busy,setBusy]=useState(false);
  const inbox=useQuery({queryKey:["correction-inbox",user?.id,business],enabled:open,retry:false,
    queryFn:()=>apiClient.get<Inbox>(path,{query:{business_id:business}})});
  const view=inbox.data?.business_id===business?inbox.data:undefined;
  const selected=allocations.find(a=>a.status==="ALLOCATED" && String(a.allocation_id)===line);
  const amountHintId = useId();
  const amountError = amountIssue(amount, selected?.allocated_inr);
  const canAct=!!view && !busy && !inbox.isFetching && !inbox.isError && reason.trim().length>=5;
  async function record(fields:Record<string,unknown>){
    if(!canAct || !view)return;
    setBusy(true);
    try{
      await apiClient.post(path,{...fields,business_id:business,version:view.version,reason:reason.trim()});
      setMessage("Review recorded. Balances are unchanged.");setReason("");setAmount("");
    } catch (error) {
      setMessage(error instanceof ApiError ? reviewError(error.status, error.message) : reviewError());
    }
    finally{await inbox.refetch();setBusy(false);}
  }
  return <details className="rounded-xl border border-border bg-card p-4" onToggle={e=>setOpen(e.currentTarget.open)}>
    <summary className="cursor-pointer font-semibold">{label("Correction inbox", "ತಿದ್ದುಪಡಿ ವಿನಂತಿಗಳು")}</summary>
    <p className="my-3 text-sm">{label("Request a review of a customer allocation. Decisions are recorded in Trust Centre. Posting is disabled.", "ಗ್ರಾಹಕರ ಪಾವತಿ ಹಂಚಿಕೆಯ ಪರಿಶೀಲನೆ ಕೇಳಿ. ನಿರ್ಧಾರಗಳು ಟ್ರಸ್ಟ್ ಸೆಂಟರ್‌ನಲ್ಲಿ ದಾಖಲಾಗುತ್ತವೆ. ಇದರಿಂದ ಹಣದ ಬಾಕಿ ಬದಲಾಗುವುದಿಲ್ಲ.")}</p>
    {open && <div className="space-y-3">
      <Button type="button" variant="outline" size="sm" disabled={busy} onClick={()=>void inbox.refetch()}>{label("Refresh inbox", "ವಿನಂತಿಗಳನ್ನು ನವೀಕರಿಸಿ")}</Button>
      {inbox.isFetching && <p role="status">{label("Loading reviews…", "ಪರಿಶೀಲನೆಗಳು ಲೋಡ್ ಆಗುತ್ತಿವೆ…")}</p>}
      {inbox.isError && <p role="alert">{label("Inbox unavailable. Check your access and refresh.", "ವಿನಂತಿಗಳು ಲಭ್ಯವಿಲ್ಲ. ನಿಮ್ಮ ಪ್ರವೇಶವನ್ನು ಪರಿಶೀಲಿಸಿ ನವೀಕರಿಸಿ.")}</p>}
      {view && <>
        <label className="block text-sm">{label("Review note", "ಪರಿಶೀಲನೆಯ ಟಿಪ್ಪಣಿ")}<Input value={reason} maxLength={240} onChange={e=>setReason(e.target.value)} /></label>
        {view.can_request && <fieldset className="grid gap-3 sm:grid-cols-2">
          <label className="text-sm">{label("Allocation", "ಹಂಚಿಕೆ")}<select className="block w-full rounded border bg-background p-2" value={line} onChange={e=>setLine(e.target.value)}>
            <option value="">{label("Select a receipt and invoice", "ರಸೀದಿ ಮತ್ತು ಬಿಲ್ ಆಯ್ಕೆಮಾಡಿ")}</option>
            {allocations.filter(a=>a.status==="ALLOCATED").map(a=><option key={a.allocation_id} value={a.allocation_id}>{a.receipt_ref} · {a.invoice_ref} · ₹{a.allocated_inr}</option>)}
          </select></label>
          <label className="text-sm">{label("Proposed correction (₹)", "ಪ್ರಸ್ತಾವಿತ ತಿದ್ದುಪಡಿ (₹)")}<Input inputMode="decimal" invalid={Boolean(amount && amountError)}
            aria-describedby={amount && amountError ? amountHintId : undefined} value={amount} onChange={e=>setAmount(e.target.value)} /></label>
          {amount && amountError && <p id={amountHintId} className="text-sm text-destructive" role="status">{feedbackText(amountError, kn)}</p>}
          <Button type="button" disabled={!canAct || !selected || amountError !== null} onClick={()=>selected && void record({
            action:"propose",allocation_id:selected.allocation_id,original:selected.allocated_inr,correction:amount})}>{label("Send proposal", "ವಿನಂತಿ ಸಲ್ಲಿಸಿ")}</Button>
        </fieldset>}
        <h4 className="font-semibold">{label("Open reviews", "ಬಾಕಿ ವಿನಂತಿಗಳು")} ({view.items.length})</h4>
        {view.items.map(item=><article key={item.id} className="space-y-2 rounded border border-border p-3 text-sm">
          <p>{item.receipt || "Allocation #"+item.allocation_id} {item.invoice} · {stateLabels[item.state] ?? item.state}</p>
          <p>{label("Proposed", "ಪ್ರಸ್ತಾವಿತ ಮೊತ್ತ")} ₹{item.correction} · {label("Applied after correction", "ತಿದ್ದುಪಡಿಯ ನಂತರದ ಹಂಚಿಕೆ")} ₹{item.remaining}</p>
          <p className="break-words">{item.reason}</p>
          <div className="flex flex-wrap gap-2">
          {(item.mine?["withdraw"]:view.can_review?["recommend","decline"]:[]).map(action=><Button key={action} type="button" size="sm" variant="outline"
            disabled={!canAct||(action==="recommend" && item.state!=="Pending")} onClick={()=>void record({action,request_id:item.id})}>
            {action==="recommend"?label("Recommend correction","ತಿದ್ದುಪಡಿಗೆ ಶಿಫಾರಸು ಮಾಡಿ"):action==="decline"?label("Decline proposal","ವಿನಂತಿ ತಿರಸ್ಕರಿಸಿ"):label("Withdraw proposal","ವಿನಂತಿ ಹಿಂಪಡೆಯಿರಿ")}
          </Button>)}</div>
        </article>)}
        {Boolean(view.history?.length) && <section className="space-y-2 text-sm">
          <h4 className="font-semibold">{label("Recent decisions", "ಇತ್ತೀಚಿನ ನಿರ್ಧಾರಗಳು")}</h4>
          {view.history?.map(row => <p key={row.request_id}>
            {label("Request", "ವಿನಂತಿ")} #{row.request_id} · ₹{row.correction} · {decisionLabels[row.action]}
            {" · "}<time dateTime={row.decided_at}>{new Intl.DateTimeFormat(kn ? "kn-IN" : "en-IN",
              {dateStyle:"medium", timeStyle:"short", timeZone:"Asia/Kolkata"}).format(new Date(row.decided_at))} IST</time>
          </p>)}
        </section>}
      </>}
      {message && <p role="status">{feedbackText(message, kn)}</p>}
    </div>}
  </details>;
}
