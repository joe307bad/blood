#!/bin/sh
# Verifies Vessel against Docker, Podman, runc and crun, in an isolated privileged container.
# usage: sh vessel/bench.sh [garden options, such as --only NAME or --samples N]
# Needs target/vessel, target/vessel-runc and target/garden. SRC is this folder as Docker sees it.
set -eu
cd "$(dirname "$0")/.."
SRC=${SRC:-$PWD}
docker build -q -t vessel-bench -f vessel/bench.Dockerfile . >/dev/null
mkdir -p target/records
exec docker run --rm --privileged --cgroupns private --cpus "${CPUS:-6}" -m 6g --tmpfs /run --tmpfs /tmp \
  -v vessel-bench-data:/data -v "$SRC:/src" -e PATH=/src/target:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
  -e VESSEL_ROOT=/data/vessel -e GARDEN_INSTANCE="${GARDEN_INSTANCE:-unnamed}" vessel-bench \
  garden run -f vessel/garden.toml --candidate "$(git rev-parse --short HEAD)" --json target/records/vessel.json "$@"
