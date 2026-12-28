#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/../.."
ascii=$PWD/app/data/ASCII
ebcdic=$PWD/app/data/EBCDIC
export COB_LIBRARY_PATH=$PWD/bin

if (($# == 0)); then
    set -- CBCUS01C CBACT01C CBACT02C CBACT03C CBTRN01C
fi
for program in "$@"; do
    case $program in
        CBCUS01C|CBACT01C|CBACT02C|CBACT03C|CBTRN01C) ;;
        *) printf 'Unsupported job: %s\n' "$program" >&2; exit 2 ;;
    esac
done

output=${CARDDEMO_OUTPUT:-/tmp}
work=$(mktemp -d "$output/carddemo.XXXXXX")
work=$(realpath "$work")
printf 'Work directory: %s\n' "$work"

load() {
    local name=$1 input=$2 count
    if ! count=$(DD_INPUTFILE="$input" DD_OUTPUTFILE="$work/$name" "bin/load-$name"); then
        printf 'Load failed: %s\n' "$name" >&2
        return 1
    fi
    printf 'Loaded %s: %d records\n' "$name" "$((10#$count))"
    export "DD_$name=$work/$name"
}

load ACCTFILE "$ascii/acctdata.txt"
load CARDFILE "$ascii/carddata.txt"
load CUSTFILE "$ascii/custdata.txt"
load XREFFILE "$ascii/cardxref.txt"
load DISCGRP "$ascii/discgrp.txt"
load TCATBALF "$ascii/tcatbal.txt"
load TRANCATG "$ascii/trancatg.txt"
load TRANTYPE "$ascii/trantype.txt"
load DALYTRAN "$ascii/dailytran.txt"
iconv -f IBM037 -t ASCII "$ebcdic/AWS.M2.CARDDEMO.DALYTRAN.PS.INIT" > "$work/transactions.txt"
printf '\n' >> "$work/transactions.txt"
load TRANFILE "$work/transactions.txt"

export DD_OUTFILE="$work/OUTFILE" DD_ARRYFILE="$work/ARRYFILE" DD_VBRCFILE="$work/VBRCFILE"
for program in "$@"; do
    log="$work/$program.log"
    if cobcrun "$program" > "$log" 2>&1; then
        printf '%s: rc=0\n' "$program"
    else
        rc=$?
        printf '%s: rc=%d (log: %s)\n' "$program" "$rc" "$log" >&2
        exit "$rc"
    fi
done
