#!/bin/sh
# Loads the 200 real records of pack/sample-200.jsonl into their own folder, so that you can try
# tomeseek without the big download. It does not touch your real catalogue.
# Use: tools/try.sh [folder]     The folder is ~/.tomeseek-try when you give none.
set -eu
cd "$(dirname "$0")/.."
home="${1:-$HOME/.tomeseek-try}"
[ -x ./tomeseek ] || { echo "Build tomeseek first: blood build tomeseek.main -o tomeseek" >&2; exit 1; }
mkdir -p "$home"
gzip -c pack/sample-200.jsonl > "$home/sample.jsonl.gz"
if command -v sha256sum > /dev/null; then sum=$(sha256sum "$home/sample.jsonl.gz"); else sum=$(shasum -a 256 "$home/sample.jsonl.gz"); fi
lines=$(($(wc -l < pack/sample-200.jsonl)))
printf '{"source": "sample", "date": "2026-02", "pack": "sample.jsonl.gz", "lines": %s, "sha256": "%s", "made_on": "2026-02"}\n' \
    "$lines" "${sum%% *}" > "$home/manifest.json"
TOMESEEK_HOME="$home" ./tomeseek load "$home/sample.jsonl.gz"
echo
echo "Ready. Now try:"
echo "  TOMESEEK_HOME=\"$home\" ./tomeseek chapters \"Hedy's folly\""
