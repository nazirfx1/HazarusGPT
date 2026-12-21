# Deployment Guide — Hazarus AIE

## Prerequisites
Linux VPS (Ubuntu LTS recommended), Docker + Compose v2, ≥4 GB RAM, domain + TLS.

## Environments

| Env | Compose | Purpose |
|---|---|---|
| Development | `docker-compose.yaml` (+ `docker-compose.data.yaml`, `*.gpu`, `*.otel` variants) | Local dev |
| Staging | `docker-compose.prod.yaml` with staging env values | Pre-prod verification |
| Production | `docker-compose.prod.yaml` | Live (≤50 users under current license) |

## Production deploy

```bash
cp .env.example .env.prod   # fill in real values — NEVER commit
docker compose -f docker-compose.prod.yaml --env-file .env.prod up -d --build
```

Required env: `WEBUI_SECRET_KEY` (long random), `POSTGRES_PASSWORD`, `POSTGRES_USER`, `POSTGRES_DB`, `HAZARUS_PORT`, `ENABLE_SIGNUP=False` for private instances.

Optional auth-page env: `TERMS_OF_SERVICE_URL`, `PRIVACY_POLICY_URL` (footer links, hidden when unset), `SMTP_HOST`/`SMTP_PORT`/`SMTP_USER`/`SMTP_PASSWORD`/`SMTP_FROM`/`SMTP_TLS` (password-reset emails; without SMTP the reset link is only returned in non-production).

## Database

- Prod compose runs Postgres 16 internally; app connects via `DATABASE_URL`.
- Migrations run automatically on startup (Alembic via app init) — verify `alembic` logs on first boot.
- Manual: `docker compose -f docker-compose.prod.yaml exec open-webui alembic upgrade head` (path per backend layout).

## Backups

Automated scripts (Phase 8):

```bash
./scripts/backup.sh            # -> backups/hazarus-db-*.sql.gz + hazarus-data-*.tar.gz + manifest
./scripts/restore.sh --db <dump.sql.gz> --data <data.tar.gz>   # prompts for confirmation; --yes to skip
```

Options: `-o` output dir, `-f` compose file, `-e` env file, `-v` data volume override. Secrets (`.env*`) are intentionally excluded — manage them in your secrets manager.

Manual equivalent:

```bash
docker compose -f docker-compose.prod.yaml exec postgres pg_dump -U $POSTGRES_USER $POSTGRES_DB | gzip > backup-$(date +%F).sql.gz
docker run --rm -v hazarus-data:/data -v $PWD:/backup alpine tar czf /backup/hazarus-data-$(date +%F).tar.gz -C /data .
```

Test restores quarterly — schedule a drill against staging.

## Reverse proxy / TLS
Put Traefik or nginx in front; forward `X-Forwarded-Proto`/`X-Forwarded-For`; WebSocket upgrade headers required for `/ws`.

## Health & ops
- Healthcheck: `GET /health` (configured in compose).
- Logs: `docker compose -f docker-compose.prod.yaml logs -f open-webui`.
- Restart: `docker compose -f docker-compose.prod.yaml restart open-webui`.
- Upgrade: pull new image → `up -d` → Alembic migrates → verify `/health` → rollback = previous image tag.

## Do NOT expose
Postgres (5432), Redis (6379), Ollama (11434) — internal only by compose design.
