#!/usr/bin/env bash
# Validate the canonical Compose file by default. No example credentials.
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
target="${1:-staging}"
mode="${2:---check}"
if [[ $# -gt 2 || ( "$mode" != --check && "$mode" != --apply ) ]]; then
  echo "Usage: deploy.sh [staging|prod] [--check|--apply]" >&2
  exit 2
fi
case "$target" in
  staging|dev|local) export URSBIZ_BACKEND_ENV_FILE="$root/deployment/env/.env.staging" ;;
  prod|production)
    export URSBIZ_BACKEND_ENV_FILE="$root/deployment/env/.env.production"
    if [[ "$mode" == --apply ]]; then
      echo "Production remains on R42 HOLD. Review the release decision first." >&2
      exit 2
    fi ;;
  *) echo "Unknown deployment target." >&2; exit 2 ;;
esac
[[ -s "$URSBIZ_BACKEND_ENV_FILE" && ! -L "$URSBIZ_BACKEND_ENV_FILE" ]] || { echo 'Private service configuration missing.' >&2; exit 2; }
: "${GRAFANA_ADMIN_PASSWORD:?Missing private monitoring configuration}"
: "${TAG:?Provide the same explicit image tag used by build.sh}"
[[ "$TAG" != latest ]] || { echo "Select a versioned build." >&2; exit 2; }
project=ursbiz-staging
if [[ "$target" == prod* ]]; then project=ursbiz; fi
compose=(docker compose -p "$project" -f "$root/docker-compose.yml")
"${compose[@]}" config --quiet
echo "Compose configuration validated for $target."
if [[ "$mode" == --apply ]]; then
  : "${PROXY_URL:?Set the staging origin for readiness verification}"
  "${compose[@]}" up -d --no-build --wait --wait-timeout 180
  bash "$root/deployment/scripts/healthcheck.sh"
fi
