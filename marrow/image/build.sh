#!/bin/sh
# Packs Marrow into OUT: `initrd` (marrow-init alone) and `system.img` (read-only; everything
# else). Runs in the image from ./Dockerfile, in the repository's folder. usage: build.sh OUT
# BIN is where the programs built for Linux are.
set -eu
bin=${BIN:-target}
out=$1; mkdir -p "$out"; work=$(mktemp -d); sys=$work/system
mkdir -p "$work/initrd" "$sys"/etc "$sys"/dev "$sys"/proc "$sys"/sys "$sys"/run "$sys"/var "$sys"/services
cp "$bin/marrow-init" "$work/initrd/init"
(cd "$work/initrd" && find . | cpio -o -H newc --quiet) > "$out/initrd"

cp marrow/image/services.toml "$sys/etc/"
ln -s /run/net/resolv.conf "$sys/etc/resolv.conf"
# The network service is one static program.
net=$sys/services/network/rootfs; mkdir -p "$net"/etc "$net"/run/net "$net"/dev "$net"/proc "$net"/sys
cp "$bin/marrow-net" "$net/"; ln -s /run/net/resolv.conf "$net/etc/resolv.conf"
# The console is Alpine with Vessel.
con=$sys/services/console/rootfs; mkdir -p "$con"
apk add -q --arch x86_64 --root "$con" --initdb --no-cache --keys-dir /usr/share/apk/keys/x86_64 -X "$(head -1 /etc/apk/repositories)" alpine-baselayout busybox busybox-binsh ca-certificates-bundle alpine-keys apk-tools
cp "$bin/vessel" "$con/usr/bin/"; mkdir -p "$con/run" "$con/var"; ln -sf /run/net/resolv.conf "$con/etc/resolv.conf"
cp /etc/apk/repositories "$con/etc/apk/"
printf 'Marrow\n' > "$con/etc/motd"
cat > "$con/etc/profile.d/marrow.sh" <<'P'
PS1='marrow# '
P
for s in network console; do mv "$sys/services/$s/rootfs" "$sys/services/$s.tmp"; rmdir "$sys/services/$s"; mv "$sys/services/$s.tmp" "$sys/services/$s"; done
rm -f "$out/system.img"; mksquashfs "$sys" "$out/system.img" -comp lz4 -Xhc -all-root -no-progress -quiet
ls -l "$out"; rm -rf "$work"
