#!/bin/bash
# Prints the memory (PSS, in MB) a tool's own processes use while 10 containers run.
# usage: memory.sh vessel|docker|podman
set -eu
tool=$1; image=localhost:5000/alpine:3.22; pids=()
for i in $(seq 10); do "$tool" run --rm --network host --name "m$i" $image sleep 15 >/dev/null 2>&1 & pids+=($!); done
# All ten are up, and then a second of calm.
for _ in $(seq 100); do [ "$(pgrep -cx sleep || true)" -ge 10 ] && break; read -rt 0.1 <> <(:) || true; done
sleep 1
case $tool in
  docker) names='^(docker|dockerd|containerd|containerd-shim.*|docker-proxy)$' ;;
  podman) names='^(podman|conmon|catatonit)$' ;;
  vessel) names='^vessel$' ;;
esac
total=0; count=0
for p in /proc/[0-9]*; do
  exe=$(basename "$(readlink "$p/exe" 2>/dev/null)" 2>/dev/null) || continue
  [[ $exe =~ $names ]] || continue
  kb=$(awk '/^Pss:/{print $2}' "$p/smaps_rollup" 2>/dev/null) || continue
  total=$((total + ${kb:-0})); count=$((count + 1))
done
running=$(pgrep -cx sleep || true)
wait "${pids[@]}"
[ "$running" -ge 10 ] && [ "$count" -gt 0 ] || { echo "only $running containers ran, $count tool processes" >&2; exit 1; }
awk "BEGIN{printf \"%.2f\n\", $total/1024}"
