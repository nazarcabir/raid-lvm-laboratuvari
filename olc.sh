#!/usr/bin/env bash
set -Eeuo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
[[ $# == 0 && $EUID == 0 ]] || { echo 'Ubuntu Hyper-V konuğunda sudo bash olc.sh kullanın.' >&2; exit 1; }
summary=$(mktemp /var/tmp/depolab-izleme.XXXXXXXX)
trap 'rm -f -- "$summary"' EXIT
set +e
python3 tools/olcum-izleyici.py bash tools/olcum-serisi.sh | tee "$summary"
statuses=("${PIPESTATUS[@]}")
set -e
evidence=$(sed -nE 's/^EVIDENCE=(\/var\/tmp\/depolab-evidence\.[[:alnum:]]{8})$/\1/p' "$summary" | tail -n1)
if [[ -n $evidence ]]; then
    cp -- "$summary" "$evidence/verified-series-console.txt"
    python3 tools/olcum-birlestir.py "$evidence"
fi
(( statuses[0] == 0 && statuses[1] == 0 ))
