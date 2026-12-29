#!/bin/sh
# Boots Marrow or BurmillaOS on the same virtual machine with the same kernel, and runs
# marrow-watch on its console. usage: machine.sh marrow|burmilla until|after ARG...
# Needs /k (BurmillaOS's vmlinuz and initrd), /m (Marrow's image) and /state/{marrow,burmilla}.img.
set -eu
who=$1 what=$2
shift 2
accel=tcg cpu=max
if [ -w /dev/kvm ]; then accel=kvm cpu=host; fi
case $who in
  marrow) initrd=/m/initrd system="-drive file=/m/system.img,if=virtio,format=raw,readonly=on" args= ;;
  *) initrd=/k/burmilla-initrd system= args="rancher.autologin=ttyS0 rancher.state.dev=LABEL=RANCHER_STATE" ;;
esac
# Disk writes are thrown away, so every boot starts from the same state. KEEP=1 keeps them.
snapshot=-snapshot
if [ "${KEEP:-}" ]; then snapshot=; fi
qemu-system-x86_64 -M q35 -accel $accel -cpu $cpu -m 4096 -smp 2 -display none -vga none -monitor none -no-reboot \
  -kernel /k/burmilla-vmlinuz -initrd $initrd -append "console=ttyS0 quiet $args" \
  $system -drive file=/state/$who.img,if=virtio,format=raw $snapshot \
  -nic user,model=virtio-net-pci -serial tcp:127.0.0.1:20000,server=on,wait=on 2>/tmp/qemu.log &
machine=$!
code=0
marrow-watch "$what" 127.0.0.1:20000 "$@" || code=$?
kill $machine
wait $machine || true
exit $code
