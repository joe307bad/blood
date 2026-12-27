#!/bin/sh
# Verifies Sync against the official PowerSync service, on a network of their own.
# usage: sh sync/bench.sh [PATH in checks.toml] [garden options]. SRC is this folder as Docker sees it. Needs
# target/{sync-service,sync-load,garden}. KEEP=1 leaves the servers up.
set -eu
[ $# -gt 0 ] || set -- sync
cd "$(dirname "$0")/.."
SRC=${SRC:-$PWD} net=sync-bench key=dGVzdGluZy1vbmx5LXRlc3Rpbmctb25seS10ZXN0aW5nLW9ubHk
stop() { docker rm -fv sync-bench-pg sync-bench-mongo sync-bench-official sync-bench-blood >/dev/null 2>&1 || true; docker network rm $net >/dev/null 2>&1 || true; }
stop; [ "${KEEP:-}" ] || trap stop EXIT
docker network create $net >/dev/null
docker run -d --name sync-bench-pg --network $net --cpus 2 -m 1g -e POSTGRES_PASSWORD=bench -e POSTGRES_DB=app postgres:17-alpine -c wal_level=logical >/dev/null
docker run -d --name sync-bench-mongo --network $net --cpus 2 -m 2g mongo:8 --replSet rs0 --bind_ip_all >/dev/null
sql() { docker exec -i sync-bench-pg psql -qAt -h 127.0.0.1 -U postgres app "$@"; }
until sql -c 'select 1' >/dev/null 2>&1; do sleep 0.5; done
sql <<S
CREATE TABLE runs(id text PRIMARY KEY, team text NOT NULL, product text, candidate text, instance text, started text, ready bigint, record text);
INSERT INTO runs SELECT 'r'||g, CASE WHEN g <= 100000 THEN 'red' ELSE 'blue' END, 'vessel', md5(g::text), 'laptop', '2026-12-26T00:00:00Z', g%2, repeat(md5(g::text), 4) FROM generate_series(1,101000) g;
CREATE PUBLICATION powersync FOR TABLE runs;
S
until docker exec sync-bench-mongo mongosh --quiet --eval 'try{rs.status().ok}catch(e){rs.initiate({_id:"rs0",members:[{_id:0,host:"sync-bench-mongo:27017"}]}).ok}' >/dev/null 2>&1; do sleep 0.5; done
docker run -d --name sync-bench-official --network $net --cpus 2 -m 2g -v "$SRC/sync/bench:/config:ro" -e POWERSYNC_CONFIG_PATH=/config/powersync.yaml journeyapps/powersync-service:latest start -r unified >/dev/null
docker run -d --name sync-bench-blood --network $net --cpus 2 -m 2g --pid container:sync-bench-official -v "$SRC:/src:ro" -e SYNC_RULES=/src/sync/bench/rules.yaml \
  -e SYNC_DATABASE=postgres://postgres:bench@sync-bench-pg:5432/app -e SYNC_KEY=$key -e SYNC_AUDIENCE=sync alpine:3.22 /src/target/sync-service >/dev/null
mkdir -p target/records
client() { docker run --rm --network $net --cpus 2 -m 2g --pid container:sync-bench-official --cap-add SYS_PTRACE -v "$SRC:/src" -w /src -e PATH=/src/target:/usr/sbin:/usr/bin:/sbin:/bin -e HOME=/tmp \
  -e SYNC_KEY=$key -e SYNC_DATABASE_HOST=sync-bench-pg -e SYNC_DATABASE_PASSWORD=bench -e GARDEN_INSTANCE="${GARDEN_INSTANCE:-unnamed}" alpine:3.22 "$@"; }
n=0; until [ "$(client sync-load verify sync-bench-official:8080 red 2>/dev/null)" = 100000 ]; do n=$((n+1)); [ $n -lt 60 ] || { docker logs sync-bench-official | tail -20; exit 1; }; sleep 2; done
docker logs sync-bench-blood
code=0; client garden run "$@" --catalog checks.toml --here --candidate "$(git rev-parse --short HEAD)" --json target/records/sync.json || code=$?
client chmod a+r target/records/sync.json
docker logs --tail 3 sync-bench-blood; exit $code
