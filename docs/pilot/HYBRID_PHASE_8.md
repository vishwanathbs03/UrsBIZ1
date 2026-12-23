# Hybrid Phase 8 · Recovery and readiness

**R42 remains on HOLD.** No production release, role grants, live partial corrections or customer messages. Keep the eight decisions in WAVE_1_1_DECISION_SHEET.md pending until the named reviewers record their decisions. A healthy server still lacks four audited reversal and key lifecycle routines. Successful probes do not certify those operations.

## Check application health

Use the existing service routes. GET /health/live checks that the process responds. GET /health/ready and its /api/v1 alias require the database, knowledge catalog and current schema. A failure returns 503. AI-only degradation produces a warning while core readiness can still succeed. A full /health response can be 200 during an incident. Inspect its status field. Database and initialization exceptions now use stable public reason strings. Do not put private error details into public monitoring payloads.

Run deployment/scripts/healthcheck.py with Python 3.12 from a monitoring host. PROXY_URL defaults to http://127.0.0.1 on the Compose host. Set a trusted origin without a path or credentials for staging. The script checks live, ready, the reported revision and missing tables, then the frontend root. An explicitly supplied BACKEND_URL also has to pass the direct readiness check. Omit it when the backend is internal. A nonzero result should stop a rollout. The script prints labels only and does not follow redirects. Set HEALTHCHECK_TIMEOUT between 1 and 60 seconds per socket operation. The AI check observes the existing circuit breaker. It cannot verify provider access end to end.

## Rehearse SQLite recovery in a private directory

The old Docker file-copy restore path has been retired. Use Python 3.12 and a host-readable SQLite source. The shell backup wrapper now requires BACKUP_SRC. No container or database path is guessed. Python commands work on Windows and Linux.

    python -B deployment/scripts/sqlite_recovery.py snapshot SOURCE_DB NEW_BACKUP_DIR
    python -B deployment/scripts/sqlite_recovery.py verify NEW_BACKUP_DIR
    python -B deployment/scripts/sqlite_recovery.py recover NEW_BACKUP_DIR NEW_REVIEW_DIR

Use unique, private, access-controlled local directories. The output is plaintext. The restore destination must not exist and must support hard links. No live switch or migration is performed. A failed operation can leave an incomplete folder. Do not reuse it. Verification expects this release's Alembic revision, core tables, manifest, file digest, integrity and foreign keys. The manifest detects accidental corruption. Protect a separate trusted copy against deliberate replacement. Keep original backups. Legacy snapshots without a verified JSON manifest require separate review. Reports, uploads, external storage and credentials need separate recovery processes.

The shell restore wrapper verifies by default. Its --confirm option now also requires a new output directory. The app must never be pointed at a recovery copy without separate reconciliation. These tools are SQLite-only. Production requires PostgreSQL.

## PostgreSQL recovery acceptance

The Linux exercise used a private synthetic cluster, a clean shutdown and an independent copy on the same host and database version. No external tablespaces or running server were copied. This cannot establish provider recovery guarantees. In staging, have the database maintainer restore an approved provider backup into a separate empty environment. Compare schema, business counts, per-business invoice totals, allocations, unallocated credit and orphan rows. Reconcile exports and attachments. Recheck the application's restricted login and worker separately. Record backup age, recovery duration, measured data loss and the operator. No cutover is included.

## Private staging

The root Compose file includes deployment/docker-compose.production.yml. The overlay now defaults to the existing production env path. The deploy wrapper selects a separate private deployment/env/.env.staging file for staging. Use the blank .env.production.example as a field reference. Supply isolated staging values, a separate database, HTTPS ingress, image tag TAG and GRAFANA_ADMIN_PASSWORD without putting secrets in source. Do not share a Docker host or fixed ports and container names with production. Shell scripts require Bash. Use bash explicitly after ZIP extraction.

1. Inspect staging identities, database and upload/report destinations. Build both images with the same explicit versioned TAG using deployment/scripts/build.sh. Images use the ursbiz namespace.
2. Run bash deployment/scripts/deploy.sh staging --check for quiet Compose validation. It does not start containers. Do not print rendered Compose output into logs.
3. Only in a separately authorized staging environment, set PROXY_URL and use the explicit staging --apply mode. It waits for service health and runs the monitoring script. On failure inspect the staging services. The command does not automatically undo a partial launch.
4. The wrapper refuses production --apply during R42. Direct Compose commands are not an approval system. Test TLS, backups, least-privilege roles, incident routing and private staging before seeking release review.

## Next decision

Review D1 first with the finance owner and tech lead. Agree on a single transaction boundary for invoice balances, customer or supplier credit and audit history, including duplicate prevention across both paths. Then resolve D2–D3 for roles and approval rules and D4–D8 for key operation, recovery, immutability, retries and verification. Do not mark the historical failures resolved by changing test expectations. Rerun the six audit modules in isolation after approved implementation.
