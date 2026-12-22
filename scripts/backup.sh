#!/usr/bin/env bash
# Hazarus AIE — backup script (Phase 8).
#
# Captures:
#   1. Postgres dump   -> <out>/hazarus-db-<timestamp>.sql.gz
#   2. App data volume -> <out>/hazarus-data-<timestamp>.tar.gz  (uploads, vector store, etc.)
#   3. Manifest        -> <out>/hazarus-backup-<timestamp>.manifest
#
# Secrets (.env files) are intentionally NOT backed up — store them in your
# secrets manager. Restore with scripts/restore.sh.
#
# Usage:
#   ./scripts/backup.sh [OPTIONS]
#
# Options:
#   -o, --out DIR        Output directory (default: ./backups)
#   -f, --compose FILE   Compose file (default: deploy/docker-compose.prod.yaml)
#   -e, --env-file FILE  Env file passed to docker compose (default: .env.prod if present)
#   -v, --volume NAME    App data volume name (default: <project>_hazarus-data)
#   -h, --help           Show this help
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

COMPOSE_FILE="deploy/docker-compose.prod.yaml"
ENV_FILE=""
OUT_DIR="backups"
DATA_VOLUME=""

while [[ $# -gt 0 ]]; do
	case "$1" in
		-o|--out) OUT_DIR="$2"; shift 2 ;;
		-f|--compose) COMPOSE_FILE="$2"; shift 2 ;;
		-e|--env-file) ENV_FILE="$2"; shift 2 ;;
		-v|--volume) DATA_VOLUME="$2"; shift 2 ;;
		-h|--help) sed -n '2,/^set -euo/p' "$0" | sed 's/^# \{0,1\}//;/^set -euo/d'; exit 0 ;;
		*) echo "Unknown option: $1" >&2; exit 1 ;;
	esac
done

if [[ -z "$ENV_FILE" && -f .env.prod ]]; then ENV_FILE=".env.prod"; fi

COMPOSE_ARGS=(-f "$COMPOSE_FILE")
[[ -n "$ENV_FILE" ]] && COMPOSE_ARGS+=(--env-file "$ENV_FILE")

PROJECT_NAME="${COMPOSE_PROJECT_NAME:-$(basename "$REPO_ROOT")}"
DATA_VOLUME="${DATA_VOLUME:-${PROJECT_NAME}_hazarus-data}"

TIMESTAMP="$(date +%Y%m%d-%H%M%S)"
DB_DUMP="$OUT_DIR/hazarus-db-$TIMESTAMP.sql.gz"
DATA_TAR="$OUT_DIR/hazarus-data-$TIMESTAMP.tar.gz"
MANIFEST="$OUT_DIR/hazarus-backup-$TIMESTAMP.manifest"

mkdir -p "$OUT_DIR"

echo "==> Backing up Postgres -> $DB_DUMP"
docker compose "${COMPOSE_ARGS[@]}" exec -T postgres \
	sh -c 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip > "$DB_DUMP"

echo "==> Backing up data volume '$DATA_VOLUME' -> $DATA_TAR"
docker run --rm \
	-v "$DATA_VOLUME:/data:ro" \
	-v "$REPO_ROOT/$OUT_DIR:/backup" \
	alpine tar czf "/backup/$(basename "$DATA_TAR")" -C /data .

{
	echo "hazarus backup manifest"
	echo "timestamp:  $TIMESTAMP"
	echo "compose:    $COMPOSE_FILE"
	echo "project:    $PROJECT_NAME"
	echo "db_dump:    $(basename "$DB_DUMP")"
	echo "data_tar:   $(basename "$DATA_TAR")"
	echo "git_rev:    $(git rev-parse HEAD 2>/dev/null || echo unknown)"
	echo "created_by: $(whoami)@$(hostname)"
} > "$MANIFEST"

echo "==> Backup complete:"
ls -lh "$DB_DUMP" "$DATA_TAR" "$MANIFEST"
echo
echo "Restore with: ./scripts/restore.sh --db $DB_DUMP --data $DATA_TAR"
