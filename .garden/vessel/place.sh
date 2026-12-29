#!/bin/sh
# A machine of its own for Vessel's tests and benchmarks: an isolated privileged container with a
# registry, Docker, Podman, runc and crun, sharing nothing with this machine's own Docker.
# usage: place.sh open | run COMMAND | close. Needs target/linux (.garden/linux.sh). SRC is this
# repository as Docker sees it.
set -eu
cd "$(dirname "$0")/../.."
SRC=${SRC:-$PWD} name=vessel-place
case $1 in
  open)
    # Vessel calls Linux by x86-64's numbers, and an emulator doesn't know every call it makes.
    [ "$(docker version -f '{{.Server.Arch}}')" = amd64 ] || { echo "vessel: skipped, it needs a machine with an x86-64 processor"; exit; }
    docker rm -fv $name >/dev/null 2>&1 || true
    docker build -q -t $name .garden/vessel/place >/dev/null
    docker run -d --init --name $name --privileged --cgroupns private --cpus "${CPUS:-6}" -m 6g --tmpfs /run --tmpfs /tmp \
      -v vessel-bench-data:/data -v "$SRC:/src" -e PATH=/src/target/linux:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin \
      -e VESSEL_ROOT=/data/vessel -e CHECKS_INSTANCE="${CHECKS_INSTANCE:-unnamed}" $name sh -c 'touch /run/ready; exec sleep infinity' >/dev/null
    until docker exec $name test -e /run/ready 2>/dev/null; do
      [ "$(docker inspect -f '{{.State.Running}}' $name)" = true ] || { docker logs --tail 20 $name; docker rm -fv $name >/dev/null; exit 1; }
      sleep 0.5
    done
    docker logs --tail 1 $name ;;
  run) docker exec $name sh -c "$2" ;;
  close) docker rm -fv $name >/dev/null 2>&1 || true ;;
esac
