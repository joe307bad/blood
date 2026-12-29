#!/bin/sh
# Marrow and BurmillaOS in virtual machines, for tests and benchmarks: a container with QEMU, both
# systems' images and a data disk for each. Every command boots a machine of its own. Wants
# /dev/kvm; without it everything is emulated and slow.
# usage: place.sh open | run COMMAND | close. Needs target/linux (.garden/linux.sh). SRC is this
# repository as Docker sees it.
set -eu
cd "$(dirname "$0")/../.."
SRC=${SRC:-$PWD} name=marrow-place
release=https://github.com/burmilla/os/releases/download/v3.0.0-beta5
case $1 in
  open)
    docker rm -fv $name >/dev/null 2>&1 || true
    mkdir -p target/burmilla target/marrow target/marrow-state target/records
    for f in vmlinuz initrd; do
      [ -s "target/burmilla/burmilla-$f" ] || { curl -fsSL -o "target/burmilla/$f.part" "$release/$f"; mv "target/burmilla/$f.part" "target/burmilla/burmilla-$f"; }
    done
    docker build -q -t marrow-tools marrow/image >/dev/null
    kvm=; [ ! -e /dev/kvm ] || kvm="--device /dev/kvm"
    docker run -d --init --name $name $kvm --cpus "${CPUS:-4}" -m 7g -e CHECKS_INSTANCE="${CHECKS_INSTANCE:-unnamed}" -e HOME=/tmp \
      -e PATH=/src/target/linux:/usr/sbin:/usr/bin:/sbin:/bin -v "$SRC:/src" -w /src \
      -v "$SRC/target/burmilla:/k:ro" -v "$SRC/target/marrow:/m" -v "$SRC/target/marrow-state:/state" marrow-tools sleep 1000000 >/dev/null
    docker exec -e BIN=target/linux $name sh marrow/image/build.sh /m
    # Both get an empty data disk.
    [ -e target/marrow-state/marrow.img ] || docker exec $name sh -c 'truncate -s 1G /state/marrow.img && mkfs.ext4 -q /state/marrow.img' ;;
  # BurmillaOS's first boot fills its own disk, which isn't timed. Only the benchmarks need it.
  rival)
    [ -e target/marrow-state/burmilla.img ] || {
      docker exec $name sh -c 'truncate -s 6G /state/burmilla.img && mkfs.ext4 -q -L RANCHER_STATE /state/burmilla.img'
      docker exec -e KEEP=1 $name sh .garden/marrow/place/machine.sh burmilla after 'docker ps' 20000 'sudo sync; echo installed'
    } ;;
  run) docker exec $name sh -c "$2" ;;
  close) docker rm -fv $name >/dev/null 2>&1 || true ;;
esac
