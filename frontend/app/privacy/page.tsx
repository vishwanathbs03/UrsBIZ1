import Link from "next/link";
import { ShieldCheck } from "lucide-react";
import { PrivacyDataControls } from "@/components/privacy/PrivacyDataControls";

const RETENTION_ROWS = [
  {
    category: "Business profile & memberships",
    storage: "PostgreSQL (businesses, business_members)",
    visibility: "Active members scoped to business; Owner/Admin manage members",
    retention: "While business is active; provisional pending counsel review",
  },
  {
    category: "Sales uploads & transactions",
    storage: "PostgreSQL (sales_uploads, sales_transactions)",
    visibility: "Active members with DATA_VIEW",
    retention: "Retained for period reconciliation; statutory period pending counsel review",
  },
  {
    category: "Cash review, obligations, invoices & allocation events",
    storage: "PostgreSQL (cash_*, ar_*, receipt_allocation_events, follow_up_outcome_events)",
    visibility: "Active members with DATA_VIEW; mutations/approvals require OWNER/ADMIN/MANAGER",
    retention: "Append-only events retained for ledger integrity (no automated purge)",
  },
  {
    category: "Generated reports (PDF/CSV/XLSX) & report audit",
    storage: "REPORTS_STORAGE_DIR/<business_id>/ + PostgreSQL (business_reports, business_report_audits)",
    visibility: "Active members with REPORTS_DOWNLOAD; archive requires DATA_DELETE",
    retention: "90-day metadata expiry field; soft-archive keeps audit log",
  },
  {
    category: "Business-scoped chat sessions",
    storage: "PostgreSQL (chat_sessions, chat_messages)",
    visibility: "Owning user while active member of business (NULL legacy rows excluded)",
    retention: "Retained until session deletion; automated purge pending policy",
  },
  {
    category: "Privacy & support request logs",
    storage: "PostgreSQL (action_items, task_scope='privacy_request')",
    visibility: "Active members with DATA_VIEW; resolution requires BUSINESS_DELETE",
    retention: "Append-only resolution note; original reason never erased",
  },
];

const OPEN_POLICY_DECISIONS = [
  "Qualified legal counsel sign-off on privacy notice wording and jurisdiction terms",
  "Final statutory retention periods for tax/accounting ledgers vs export files",
  "Designated grievance officer name, email, and SLA response target",
  "Data-residency and sub-processor disclosure for optional external LLM providers",
  "Legacy unassigned (business_id=NULL) chat session retention/migration policy",
];

export default function PrivacyNoticePage() {
  return (
    <main className="container mx-auto max-w-4xl px-4 py-10 space-y-6">
      <div className="flex items-center gap-2 text-primary">
        <ShieldCheck className="size-6 shrink-0" aria-hidden="true" />
        <h1 className="text-2xl font-bold text-foreground">Privacy &amp; Data Notice (Pilot Draft)</h1>
      </div>

      <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-4 text-xs text-amber-800 dark:text-amber-300 leading-relaxed">
        <strong>Legal Review Pending:</strong> Notice version <code>pilot-draft-2026-12</code> is an engineering
        pilot draft prepared for internal review only. It is <strong>not</strong> approved legal advice. Final
        statutory retention dates, privacy notice terms, and grievance contact details require qualified counsel
        sign-off before external customer onboarding.
      </div>

      <section className="space-y-3 text-sm text-muted-foreground leading-relaxed">
        <h2 className="text-base font-semibold text-foreground">1. What Data UrsBiz Stores</h2>
        <p>
          Business profile fields, uploaded CSV/XLSX sales records, optional opening cash balances, confirmed
          obligations (payroll totals only — no employee personal identifiers), AR/AP invoice references, and
          owner-entered tasks/approvals. Every record is scoped to the authenticated active business.
        </p>

        <h2 className="text-base font-semibold text-foreground">2. External Messaging &amp; Live Connectors</h2>
        <p>
          In pilot mode, external buyer messaging (WhatsApp/SMS/email) and live accounting connectors (Tally
          Prime, Zoho Books, remote CSV polling) are disabled. Follow-up reviews generate draft wording only.
        </p>

        <h2 className="text-base font-semibold text-foreground">3. AI Grounding &amp; Redaction</h2>
        <p>
          Deterministic calculation engines perform all financial arithmetic. Unconfigured deployments stay offline
          (<code>placeholder</code> fallback). When an external provider is explicitly enabled, read-only assistant
          tools send redacted summary figures and record references — never full ledgers, contact lists, or raw
          attachments.
        </p>

        <h2 className="text-base font-semibold text-foreground">4. Retention, Storage &amp; Access Visibility</h2>
        <div className="overflow-x-auto rounded-lg border border-border bg-card">
          <table className="w-full min-w-[560px] text-left text-xs">
            <thead className="border-b border-border bg-muted/50 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground">
              <tr>
                <th className="px-3 py-2.5">Data Category</th>
                <th className="px-3 py-2.5">Where Stored</th>
                <th className="px-3 py-2.5">Who Can View</th>
                <th className="px-3 py-2.5">Retention (Provisional)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60 text-foreground/90">
              {RETENTION_ROWS.map((row) => (
                <tr key={row.category}>
                  <td className="px-3 py-2.5 font-medium">{row.category}</td>
                  <td className="px-3 py-2.5 text-muted-foreground">{row.storage}</td>
                  <td className="px-3 py-2.5 text-muted-foreground">{row.visibility}</td>
                  <td className="px-3 py-2.5 text-muted-foreground">{row.retention}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <h2 className="text-base font-semibold text-foreground">5. Access, Export, Correction, Withdrawal &amp; Support</h2>
        <p>
          Active members may export scoped business records, request record access or correction (via new staged
          upload/reversal), or submit support inquiries below. Owners may log data-withdrawal or account
          deletion requests and resolve logged tickets while keeping original request reasons and append-only
          audit history intact. Automated purge is intentionally disabled.
        </p>

        <div className="rounded-lg border border-border bg-muted/30 p-4 text-xs space-y-2">
          <h3 className="font-semibold text-foreground">Open Policy &amp; Legal Decisions Required</h3>
          <ul className="list-disc list-inside space-y-1 text-muted-foreground">
            {OPEN_POLICY_DECISIONS.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
          <p className="pt-1 text-muted-foreground">
            <strong className="text-foreground">Support / Grievance Contact:</strong> Pending counsel designation
            (use the in-app Support Inquiry form below during internal pilot testing).
          </p>
        </div>
      </section>

      <PrivacyDataControls />

      <div className="pt-4">
        <Link href="/dashboard" className="text-sm font-medium text-primary hover:underline">
          ← Back to Dashboard
        </Link>
      </div>
    </main>
  );
}
