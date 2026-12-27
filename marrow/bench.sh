#!/bin/sh
# Verifies Marrow against BurmillaOS in virtual machines. Wants /dev/kvm; without it everything is
# emulated and slow. usage: sh marrow/bench.sh [PATH in checks.toml] [garden options]. SRC is this folder as Docker
# sees it. Needs target/{marrow-init,marrow-net,marrow-watch,vessel,garden}.
set -eu
[ $# -gt 0 ] || set -- marrow
cd "$(dirname "$0")/.."
SRC=${SRC:-$PWD}
release=https://github.com/burmilla/os/releases/download/v3.0.0-beta5
mkdir -p target/burmilla target/marrow target/marrow-state target/records
for f in vmlinuz initrd; do
  [ -s "target/burmilla/burmilla-$f" ] || curl -fsSL -o "target/burmilla/burmilla-$f" "$release/$f"
done
docker build -q -t marrow-tools marrow/image >/dev/null
kvm=
if [ -e /dev/kvm ]; then kvm="--device /dev/kvm"; fi
tools() {
  docker run --rm $kvm --cpus "${CPUS:-4}" -m 7g -e KEEP="${KEEP:-}" -e GARDEN_INSTANCE="${GARDEN_INSTANCE:-unnamed}" -e HOME=/tmp \
    -e PATH=/src/target:/usr/sbin:/usr/bin:/sbin:/bin -v "$SRC:/src" -w /src \
    -v "$SRC/target/burmilla:/k:ro" -v "$SRC/target/marrow:/m" -v "$SRC/target/marrow-state:/state" marrow-tools "$@"
}
tools sh marrow/image/build.sh /m
if ! [ -e target/marrow-state/burmilla.img ]; then
  # Both get an empty data disk. BurmillaOS's first boot fills its own, which isn't timed.
  tools sh -c 'truncate -s 1G /state/marrow.img && mkfs.ext4 -q /state/marrow.img && truncate -s 6G /state/burmilla.img && mkfs.ext4 -q -L RANCHER_STATE /state/burmilla.img'
  KEEP=1 tools sh marrow/image/machine.sh burmilla after 'docker ps' 20000 'sudo sync; echo installed'
fi
code=0
tools garden run "$@" --catalog checks.toml --here --candidate "$(git rev-parse --short HEAD)" --json target/records/marrow.json || code=$?
tools chmod a+r target/records/marrow.json
exit $code
