#!/usr/bin/env sh
# AegisScan production deployment helpers (Sprint 5).
set -eu

COMPOSE_FILE="docker-compose.prod.yml"

# Generate a missing secrets file with a random value (32+ bytes).
generate_secret() {
  name="$1"
  file="${SECRETS_DIR:-./secrets}/${name}"
  if [ ! -f "$file" ]; then
    mkdir -p "${SECRETS_DIR:-./secrets}"
    od -An -N32 -tx1 /dev/urandom | tr -d ' \n' > "$file"
    echo "generated ${file}"
  else
    echo "exists   ${file}"
  fi
}

up() {
  # Compose uses `env_file: .env` for api/migrate/worker; provide it if absent.
  if [ ! -f .env ]; then
    cp .env.example .env
    echo "created .env from .env.example (review values before production use)"
  fi
  generate_secret POSTGRES_PASSWORD
  generate_secret JWT_SECRET
  generate_secret SECRET_KEY
  generate_secret AI_OPENAI_API_KEY
  generate_secret AI_ANTHROPIC_API_KEY
  generate_secret AI_OPENROUTER_API_KEY
  docker compose -f "$COMPOSE_FILE" up -d --build "$@"
}

down() {
  docker compose -f "$COMPOSE_FILE" down "$@"
}

logs() {
  docker compose -f "$COMPOSE_FILE" logs -f "$@"
}

status() {
  docker compose -f "$COMPOSE_FILE" ps
}

backup_now() {
  docker compose -f "$COMPOSE_FILE" exec backup sh -c \
    'PGPASSWORD="$(cat /run/secrets/POSTGRES_PASSWORD)" pg_dump -h db -U "$POSTGRES_USER" -Fc "$POSTGRES_DB" > "/backups/manual-$(date +%Y%m%d-%H%M%S).dump"'
  echo "backup written to aegisscan_backups volume"
}

restore() {
  dump="${1:?usage: ./deploy.sh restore <dumpfile>}"
  docker compose -f "$COMPOSE_FILE" exec -T backup sh -c \
    'PGPASSWORD="$(cat /run/secrets/POSTGRES_PASSWORD)" pg_restore -h db -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists /backups/'"$dump"
}

case "${1:-help}" in
  up) shift; up "$@";;
  down) shift; down "$@";;
  logs) shift; logs "$@";;
  status) shift; status "$@";;
  backup) shift; backup_now "$@";;
  restore) shift; restore "$@";;
  *) echo "usage: $0 {up|down|logs|status|backup|restore <dumpfile>}"; exit 0;;
esac
