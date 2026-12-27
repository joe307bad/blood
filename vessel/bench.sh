#!/bin/sh
# Verifies Vessel against Docker, Podman, runc and crun, in an isolated privileged container.
# usage: sh vessel/bench.sh [PATH in checks.toml] [garden options, such as --only NAME]
# Needs target/vessel, target/vessel-runc and target/garden. SRC is this folder as Docker sees it.
set -eu
[ $# -gt 0 ] || set -- vessel
cd "$(dirname "$0")/.."
SRC=${SRC:-$PWD}
docker build -q -t vessel-bench -f vessel/bench.Dockerfile . >/dev/null
mkdir -p target/records
code=0
docker run --rm --privileged --cgroupns private --cpus "${CPUS:-6}" -m 6g --tmpfs /run --tmpfs /tmp \
  -v vessel-bench-data:/data -v "$SRC:/src" -e PATH=/src/target:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  -e VESSEL_ROOT=/data/vessel -e GARDEN_INSTANCE="${GARDEN_INSTANCE:-unnamed}" vessel-bench \
  garden run "$@" --catalog checks.toml --here --candidate "$(git rev-parse --short HEAD)" --json target/records/vessel.json || code=$?
docker run --rm -v "$SRC/target/records:/r" --entrypoint chmod vessel-bench a+r /r/vessel.json
exit $code
