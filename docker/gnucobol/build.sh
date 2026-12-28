#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
src=docker/gnucobol
mkdir -p bin

info=$(cobc --info)
[[ $(cobc -V | head -n 1) == 'cobc (GnuCOBOL) 3.'* ]]
grep -E '^indexed file handler[[:space:]]*:[[:space:]]*BDB$' <<< "$info"
opts=(-std=ibm -fsign=ebcdic -I app/cpy)
for name in CEE3ABD COBDATFT; do
    cobc -free "${opts[@]}" -m -o "bin/$name.so" "$src/$name.cob"
done

template=$(mktemp --suffix=.cob)
trap 'rm -f "$template"' EXIT
while read -r name copybook record key alt short; do
    organization=indexed
    keys="access mode is dynamic record key is $key"
    if [[ $key == - ]]; then
        organization=sequential
        keys="access mode is sequential"
    fi
    if [[ $alt != - ]]; then
        keys+=" alternate record key is $alt with duplicates"
    fi
    if [[ $short == - ]]; then
        short="length of $record"
    fi
    sed -e "s/@ORGANIZATION@/$organization/g" -e "s/@KEYS@/$keys/g" \
        -e "s/@COPYBOOK@/$copybook/g" -e "s/@RECORD@/$record/g" \
        -e "s/@SHORT-LENGTH@/$short/g" "$src/load-file.cob.in" > "$template"
    cobc -free "${opts[@]}" -x -o "bin/load-$name" "$template"
done <<'DATASETS'
ACCTFILE CVACT01Y ACCOUNT-RECORD ACCT-ID - -
CARDFILE CVACT02Y CARD-RECORD CARD-NUM CARD-ACCT-ID -
CUSTFILE CVCUS01Y CUSTOMER-RECORD CUST-ID - -
XREFFILE CVACT03Y CARD-XREF-RECORD XREF-CARD-NUM XREF-ACCT-ID 36
DISCGRP CVTRA02Y DIS-GROUP-RECORD DIS-GROUP-KEY - -
TCATBALF CVTRA01Y TRAN-CAT-BAL-RECORD TRAN-CAT-KEY - -
TRANCATG CVTRA04Y TRAN-CAT-RECORD TRAN-CAT-KEY - -
TRANTYPE CVTRA03Y TRAN-TYPE-RECORD TRAN-TYPE - -
DALYTRAN CVTRA06Y DALYTRAN-RECORD - - -
TRANFILE CVTRA05Y TRAN-RECORD TRAN-ID TRAN-PROC-TS -
DATASETS

compiled=0
skipped=0
for source in app/cbl/*.[cC][bB][lL]; do
    if awk 'substr($0,7,1) !~ /[*\/]/ { src = src " " substr($0,8,65) }
        END { exit (toupper(src) !~ /(^|[^[:alnum:]-])EXEC[[:space:]]+CICS([^[:alnum:]-]|$)/) }' "$source"; then
        continue
    fi
    name=${source##*/}
    name=${name%.*}
    if result=$(cobc "${opts[@]}" -m -o "bin/$name.so" "$source" 2>&1); then
        printf 'Compiled %s\n' "$name"
        compiled=$((compiled + 1))
    else
        printf '%s\n' "$result" >&2
        case $name:$result in
            CBEXPORT:*"'EXPORT-SEQUENCE-NUM' is not defined"*|\
            CBIMPORT:*"'EXPORT-SEQUENCE-NUM' is not defined"*|\
            CBSTM03A:*CUSTREC.cpy:*'unbalanced parentheses'*)
                printf 'Known compile failure: %s\n' "$name"
                skipped=$((skipped + 1))
                ;;
            *) exit 1 ;;
        esac
    fi
done
printf 'Batch compile: %d passed, %d known failures\n' "$compiled" "$skipped"
