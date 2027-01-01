#!/usr/bin/env sh
# Import the n8n workflow templates into the running n8n container.
#
# n8n answers /healthz as soon as its HTTP server starts (liveness), but it is
# still running database migrations. The import CLI opens the same SQLite file
# and runs its own migration check, so starting it too early races the server
# (SQLITE_BUSY, "index ... already exists"). /healthz/readiness only returns
# 200 once the DB is connected and fully migrated, so we wait for that first,
# then retry a few times in case the server is briefly holding a write lock.
set -eu

URL="${N8N_URL:-http://localhost:5678}"

printf 'Waiting for n8n readiness'
i=0
until curl -fs "$URL/healthz/readiness" > /dev/null 2>&1; do
  i=$((i + 1))
  if [ "$i" -ge 90 ]; then
    echo; echo "n8n was not ready after 180 s" >&2
    exit 1
  fi
  printf '.'; sleep 2
done
echo ' ready'

for attempt in 1 2 3; do
  if docker compose exec -T n8n n8n import:workflow --separate --input=/workflows; then
    exit 0
  fi
  echo "import attempt $attempt failed, retrying in 5 s" >&2
  sleep 5
done
exit 1
