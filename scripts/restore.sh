#!/usr/bin/env bash
# Hazarus AIE — restore script (Phase 8).
#
# Restores a backup produced by scripts/backup.sh:
#   --db FILE    Postgres dump (.sql.gz) — restores into the compose postgres service
#   --data FILE  App data tarball (.tar.gz) — restores into the app data volume
#
# DESTRUCTIVE: the database restore drops and recreates the public schema via
# pg_dump's clean output is NOT guaranteed — we restore into the live DB after
# an explicit confirmation. Take a fresh backup first (scripts/backup.sh).
#
# Usage:
#   ./scripts/restore.sh --db PATH --data PATH [OPTIONS] [--yes]
#
# Options:
#   -f, --compose FILE   Compose file (default: deploy/docker-compose.prod.yaml)
#   -e, --env-file FILE  Env file for docker compose (default: .env.prod if present)
#   -v, --volume NAME    App data volume name (default: <project>_hazarus-data)
#   -y, --yes            Skip the interactive confirmation
#   -h, --help           Show this help
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

COMPOSE_FILE="deploy/docker-compose.prod.yaml"
ENV_FILE=""
DATA_VOLUME=""
DB_FILE=""
DATA_FILE=""
ASSUME_YES=0

while [[ $# -gt 0 ]]; do
	case "$1" in
		--db) DB_FILE="$2"; shift 2 ;;
		--data) DATA_FILE="$2"; shift 2 ;;
		-f|--compose) COMPOSE_FILE="$2"; shift 2 ;;
		-e|--env-file) ENV_FILE="$2"; shift 2 ;;
		-v|--volume) DATA_VOLUME="$2"; shift 2 ;;
		-y|--yes) ASSUME_YES=1; shift ;;
		-h|--help) sed -n '2,/^set -euo/p' "$0" | sed 's/^# \{0,1\}//;/^set -euo/d'; exit 0 ;;
		*) echo "Unknown option: $1" >&2; exit 1 ;;
	esac
done

if [[ -z "$DB_FILE" && -z "$DATA_FILE" ]]; then
	echo "Nothing to restore — pass --db and/or --data." >&2
	exit 1
fi
for f in "$DB_FILE" "$DATA_FILE"; do
	if [[ -n "$f" && ! -f "$f" ]]; then
		echo "File not found: $f" >&2
		exit 1
	fi
done

if [[ -z "$ENV_FILE" && -f .env.prod ]]; then ENV_FILE=".env.prod"; fi

COMPOSE_ARGS=(-f "$COMPOSE_FILE")
[[ -n "$ENV_FILE" ]] && COMPOSE_ARGS+=(--env-file "$ENV_FILE")

PROJECT_NAME="${COMPOSE_PROJECT_NAME:-$(basename "$REPO_ROOT")}"
DATA_VOLUME="${DATA_VOLUME:-${PROJECT_NAME}_hazarus-data}"

echo "This will OVERWRITE live data:"
[[ -n "$DB_FILE" ]] && echo "  database  <- $DB_FILE"
[[ -n "$DATA_FILE" ]] && echo "  volume    <- $DATA_FILE  ($DATA_VOLUME)"
echo
if [[ "$ASSUME_YES" -ne 1 ]]; then
	read -r -p "Type 'restore' to continue: " confirm
	[[ "$confirm" == "restore" ]] || { echo "Aborted."; exit 1; }
fi

if [[ -n "$DB_FILE" ]]; then
	echo "==> Restoring Postgres from $DB_FILE"
	# pg_dump output is plain SQL; pipe through psql inside the container.
	gunzip -c "$DB_FILE" | docker compose "${COMPOSE_ARGS[@]}" exec -T postgres \
		sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -v ON_ERROR_STOP=1'
fi

if [[ -n "$DATA_FILE" ]]; then
	echo "==> Restoring data volume '$DATA_VOLUME' from $DATA_FILE"
	# Clear then extract so removed files do not linger.
	docker run --rm -v "$DATA_VOLUME:/data" alpine sh -c 'rm -rf /data/* /data/.[!.]* 2>/dev/null || true'
	docker run --rm \
		-v "$DATA_VOLUME:/data" \
		-v "$REPO_ROOT/$(dirname "$DATA_FILE"):/backup:ro" \
		alpine sh -c "tar xzf '/backup/$(basename "$DATA_FILE")' -C /data"
fi

echo "==> Restore complete. Restart the app to pick up restored state:"
echo "    docker compose ${COMPOSE_ARGS[*]} restart open-webui"
