#!/bin/bash
# Run Lighthouse (mobile by default) for each URL and write JSON reports.
# usage: MODES="mobile desktop" scripts/run_lh.sh <outdir> <url> [url...]
# Requires: npm i -g lighthouse  (or npx lighthouse) and Google Chrome.
OUT=$1; shift
mkdir -p "$OUT"
LH=${LIGHTHOUSE_BIN:-lighthouse}
export CHROME_PATH=${CHROME_PATH:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
for u in "$@"; do
  slug=$(echo "$u" | sed -E 's#https?://##; s#[/?=&.]+#_#g; s#_$##')
  for mode in ${MODES:-mobile}; do
    f="$OUT/${slug}__${mode}.json"
    [ -s "$f" ] && continue
    extra=""; [ "$mode" = desktop ] && extra="--preset=desktop"
    $LH "$u" $extra --quiet --output=json --output-path="$f" --only-categories=performance,accessibility,best-practices,seo \
      --chrome-flags="--headless=new" --max-wait-for-load=45000 2>>"$OUT/errors.log" || echo "FAIL $u $mode" >> "$OUT/errors.log"
    echo "done $slug $mode"
  done
done
