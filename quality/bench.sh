#!/bin/sh
# Measures a product against its rivals: the [[benchmark]]s and [[guardrail]]s of its product.toml. Ends
# well only if every limit clearly holds. The record is written to target/records/PRODUCT.json.
# usage: sh quality/bench.sh vessel|sync|marrow [--only BENCHMARK] [--samples N]
# Needs Docker and target/linux (sh quality/linux.sh).
set -eu
product=$1; shift
cd "$(dirname "$0")/.."
mkdir -p target/records
now=$(git rev-parse --short HEAD) record=target/records/$product.json
quoted=; for a in "$@"; do quoted="$quoted '$(printf %s "$a" | sed "s/'/'\\\\''/g")'"; done

place=quality/$product/place.sh
trap 'sh $place close' EXIT
out=$(sh $place open); echo "$out"
case $out in *": skipped"*) exit 1 ;; esac
[ "$product" != marrow ] || sh $place rival
code=0; sh $place run "checks quality/$product/product.toml$quoted --candidate $now --json $record" || code=$?
sh $place run "chmod a+rw $record"
exit $code
