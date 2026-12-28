#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
test_dir=$(mktemp -d)
trap 'rm -rf "$test_dir"' EXIT
export CARDDEMO_OUTPUT=$test_dir

bash docker/gnucobol/run-batch.sh | tee "$test_dir/run.log"
dirs=("$test_dir"/carddemo.*)
[[ ${#dirs[@]} == 1 ]]
work=${dirs[0]}
summary=$test_dir/run.log

while read -r dataset count; do
    grep -Fx "Loaded $dataset: $count records" "$summary" >/dev/null
done <<'COUNTS'
ACCTFILE 50
CARDFILE 50
CUSTFILE 50
XREFFILE 50
DISCGRP 51
TCATBALF 50
TRANCATG 18
TRANTYPE 7
DALYTRAN 300
TRANFILE 1
COUNTS

check_records() {
    local program=$1 width=$2 key_width=$3 count=$4 unique=$5
    awk -v width="$width" -v key_width="$key_width" -v count="$count" -v unique="$unique" '
        length($0) == width {
            rows++
            if (!seen[substr($0, 1, key_width)]++) keys++
        }
        END {
            printf "%s: %d record lines, %d distinct keys\n", FILENAME, rows, keys
            exit (rows != count || keys != unique)
        }' "$work/$program.log"
    grep -Fx "END OF EXECUTION OF PROGRAM $program" "$work/$program.log" >/dev/null
}

check_records CBCUS01C 500 9 100 50
check_records CBACT01C 300 11 50 50
check_records CBACT02C 150 16 50 50
check_records CBACT03C 50 16 100 50
check_records CBTRN01C 350 16 300 300
grep -q '^SUCCESSFUL READ OF ACCOUNT FILE$' "$work/CBTRN01C.log"
[[ $(wc -c < "$work/DALYTRAN") == $((300 * 350)) ]]
[[ $(wc -c < "$work/OUTFILE") == $((50 * 107)) ]]
[[ $(wc -c < "$work/ARRYFILE") == $((50 * 110)) ]]
[[ -s $work/VBRCFILE ]]
printf 'Fixed outputs: 300 transaction records and 50 records in each account output\n'

export DD_OUTPUTFILE="$test_dir/customer-index"
: > "$test_dir/empty"
[[ $(DD_INPUTFILE="$test_dir/empty" bin/load-CUSTFILE) == 000000000 ]]
printf 'Empty input: 0 loaded records\n'

printf 'short\n' > "$test_dir/invalid"
if DD_INPUTFILE="$test_dir/invalid" bin/load-CUSTFILE > "$test_dir/invalid.log" 2>&1; then
    echo 'Malformed record was accepted' >&2
    exit 1
fi
grep '^invalid record length:' "$test_dir/invalid.log"

head -n 1 app/data/ASCII/custdata.txt > "$test_dir/duplicate"
head -n 1 app/data/ASCII/custdata.txt >> "$test_dir/duplicate"
if DD_INPUTFILE="$test_dir/duplicate" bin/load-CUSTFILE > "$test_dir/duplicate.log" 2>&1; then
    echo 'Duplicate primary key was accepted' >&2
    exit 1
fi
grep -Fx 'output file status: 22' "$test_dir/duplicate.log"

if DD_CUSTFILE="$test_dir/absent" cobcrun CBCUS01C > "$test_dir/abend.log" 2>&1; then
    echo 'Missing indexed file did not fail' >&2
    exit 1
else
    [[ $? == 12 ]]
fi
grep -Fx 'CEE3ABD: CardDemo requested an abnormal exit' "$test_dir/abend.log"
printf 'Batch smoke checks passed\n'
