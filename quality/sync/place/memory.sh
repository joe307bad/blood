#!/bin/sh
# Memory in MB of every process whose command line matches, shared pages split fairly.
total=0
for p in /proc/[0-9]*; do
  [ "$p" = "/proc/$$" ] && continue
  tr '\0' ' ' < "$p/cmdline" 2>/dev/null | grep -q "^$1" && total=$((total + $(awk '/^Pss:/{print $2}' "$p/smaps_rollup")))
done
[ $total -gt 0 ] && awk "BEGIN{printf \"%.2f\n\", $total/1024}"
