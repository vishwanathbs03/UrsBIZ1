> Historical build. For the current update see [Trust Centre](TRUST_UPDATE.md) and [merge instructions](UrsBiz_Merge_Prompt.md).

# Next task for the local coding agent

Use the following as one prompt. The source ZIP already contains the implementation and a copy of this prompt.

> Validate the supplied UrsBiz development candidate on my Windows machine. Work on the extracted candidate in a separate folder. Preserve my existing repositories, local databases, credentials and ZIP files. Keep the existing architecture, routes, theme, branding and business isolation. Do not apply the included worker patch again.
>
> 1. Read docs/AGENT_RULES.md, docs/pilot/LOCAL_REVIEW.md, docs/pilot/UrsBiz_Change_Report.md and docs/pilot/worker-review/README.md. Record the candidate's file hashes and tool versions. Check the source manifest in docs/pilot. If there are differences, show them before making changes.
>
> 2. In a fresh environment install the pinned backend dependencies and run npm ci, type checking, lint and a local production build. Run the local launcher with --check. Use synthetic accounts, temporary storage and a fresh database. Do not configure or call a live AI service, send a message, deploy, push or merge. Keep outgoing network access disabled during tests. Do not rely on a placeholder key to enforce isolation.
>
> 3. Run the focused checks from LOCAL_REVIEW.md. Verify all four Playwright projects for cash-workspace-local.spec.ts against a disposable localhost backend. Then check the first chat appearing in the history list, unverified schemes, the refreshed report preview and the What-If panel using a forecast beginning on a Wednesday. Test sign-out during preview, business switching, two concurrent submissions, and an expired session. Save redacted evidence for behavior that differs from the report.
>
> 4. On an isolated local PostgreSQL 18 cluster only, run the two migration checks and the six audit test files listed in worker-review/README.md. Separate setup errors, missing database routines, stale-claim results and other regressions. Keep nonzero exits visible. Use a database with no other users or workers. Do not create dummy procedures, grant access, change migrations or invent policy decisions to obtain passing results. Confirm the owner access mismatch against the application and database roles.
>
> 5. Review the incomplete broader test run. Identify all possible external-service calls before attempting a full offline run. Use an environment with network egress disabled, the unit-test HTTP guard and mocked providers. Exclude integration tests. Report each remaining failure by cause. Keep the four unsigned audit routines on hold unless I supply reviewed database specifications and explicit authorization.
>
> 6. Check the Kannada PDF with a fluent reader, review the alert rules with promtool, and rehearse backup and restore in a disposable environment. Do not start remote CI, staging, external alert delivery, billing or live onboarding. Return a short report showing commands, pass/fail/skip counts, changed files, evidence, rollback instructions, and the next decision I must make. Fix only independently reproducible, in-scope engineering defects in the working copy and rerun affected tests. Leave R42 on HOLD while any release gate remains open.
