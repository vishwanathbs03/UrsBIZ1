# UrsBiz · Instructions for the merge agent

Please merge the attached Trust Centre update locally into a separate working copy of my UrsBiz development project. Preserve my theme, navigation, business rules, other edits, environment files and original ZIP. Use synthetic records only. Keep R42 on hold. Do not push, deploy, run live integrations, send messages, change grants or assume approvals.

## 1. Identify my baseline

Extract the kit next to the working copy. Use the folder with merge.py as the current directory. The target is the folder containing backend, frontend and scripts. Review README.md, manifest.json and the current Git status and diff. Keep a separate copy of any local edits. Use a fresh branch or scratch copy and stop other writers to the target.

- For the last delivered UrsBIZ2_Updated.zip, use updated. This applies only the new work.
- For the uploaded UrsBIZ2-dev.zip, use original. This includes the preceding development update as well. Review its existing CI and deployment file diffs without running them.
- The substantially older UrsBIZ2.zip and a different GitHub checkout require a manual three-way comparison. Never force a baseline by modifying the manifest. If I supplied the complete, already-assembled project, use it as a reference or for tests. Do not overlay it on my repository.

## 2. Preview, then merge

Adjust paths for my machine. Windows PowerShell example for the last delivered build follows. Use the original option for the development upload. On macOS or Linux replace the launcher with python3.12 and use local paths.

```powershell
$project = "D:\work\UrsBiz-review"
$backup = "D:\work\UrsBiz-before-trust"
$base = "updated"
py -3.12 .\merge.py --target "$project" --base $base
if ($LASTEXITCODE -ne 0) { throw "Resolve conflicts before applying" }
py -3.12 .\merge.py --target "$project" --base $base --apply --backup "$backup"
if ($LASTEXITCODE -ne 0) { throw "Inspect backup and merge output" }
py -3.12 .\merge.py --target "$project" --base $base
```

Use a fresh backup directory. The second preview should show zero changes. If there is a conflict, compare my file, the corresponding baseline and the file inside payload. Merge the intended hunks by hand in the scratch copy, retaining my edits. Never replace an unknown file wholesale. Account for every reported path. Report unresolved conflicts with the specific decision required. Use only one route. Do not stack the helper, the Git patch, the older worker patch or the full ZIP.

## 3. Verify locally before proposing a merge

1. Read docs/pilot/TRUST_UPDATE.md and docs/pilot/LOCAL_REVIEW.md. Review migration 20261219_0003 after 20261219_0002. Check for a competing Alembic head. Do not alter an existing database. Use only a fresh, disposable local database with placeholder AI.
2. Use the setup, type-check, lint, build, restricted pytest and local browser commands in those two guides. The local launcher runs migrations itself. Check every exit code. Do not run a broad provider-enabled suite or privileged tests against a shared database.
3. Confirm that the same OPEN-01 reference changing from ₹48,000 to ₹50,000 is blocked. A different authorized reviewer must approve a separate request before the opening changes. The sample Friday gap then goes from ₹22,000 to ₹20,000. Confirm closed dates and tenant isolation, same-name buyers with different IDs, unmatched receipts, the one-paisa mismatch and the bilingual cash calculation.
4. Inspect the final diff including untracked files and line endings. Verify the theme, mobile width and both color modes. Return a summary by phase, tests passed and failed, manual conflicts, branch/diff location, backup location and any remaining blockers. Keep production, the original archive and remote repositories untouched. Do not mark this build ready for real business data.
