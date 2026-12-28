#!/usr/bin/env bash
set -euo pipefail
image=${1:-carddemo-gnucobol:local}
tmux_server=(tmux -L "carddemo-test-$$" -f /dev/null)
trap '"${tmux_server[@]}" kill-server 2>/dev/null || true' EXIT
"${tmux_server[@]}" new-session -d -x 80 -y 24 docker run -it --rm "$image" \; \
    set-option status off \; set-option -w remain-on-exit on

screen_contains() {
    local expected=$1 label=${2:-$1} screen i
    for ((i=0; i<150; i++)); do
        screen=$("${tmux_server[@]}" capture-pane -p)
        if [[ $screen == *"$expected"* ]]; then
            printf 'Verified: %s\n' "$label"
            return
        fi
        sleep 0.1
    done
    printf 'Expected screen text: %s\n%s\n' "$expected" "$screen" >&2
    return 1
}

send() {
    "${tmux_server[@]}" send-keys "$@"
}

screen_contains 'CardDemo Sign-on (COSGN00)'
screen_contains 'Tran: CC00'
screen_contains 'Prog: COSGN00C'
[[ $("${tmux_server[@]}" display-message -p '#{pane_width}x#{pane_height}') == 80x24 ]]
send ADMIN001 Tab WRONGPWD Enter
screen_contains 'Invalid User ID or Password.'
send PASSWORD Enter
screen_contains 'Admin Menu (COADM01)'
send 1 Enter
screen_contains 'List Users (COUSR00)'
screen_contains 'Records: 10'
send F3
screen_contains 'Admin Menu (COADM01)'
send 91 Enter
screen_contains 'Main Menu (COMEN01)' 'Admin switch to Main Menu'
send F3
screen_contains 'Admin Menu (COADM01)'
send F3
screen_contains 'CardDemo Sign-on (COSGN00)'
send USER0001 Tab PASSWORD Enter
screen_contains 'Main Menu (COMEN01)' 'User sign-on to Main Menu'
send 1 Enter
screen_contains 'View Account (COACTVW)'
send 99999999999 Enter
screen_contains 'Account Number not found.'
send DC 00000000001 Enter
screen_contains 'Customer Details'
screen_contains 'Customer ID:' 'Account lookup joins the customer'
send F3
screen_contains 'Main Menu (COMEN01)'
send 3 Enter
screen_contains 'List Credit Cards (COCRDLI)'
screen_contains 'Page: 1/5    Records: 50'
send F7
screen_contains 'First page.'
send F8
screen_contains 'Page: 2/5'
send F3
screen_contains 'Main Menu (COMEN01)'
send 6 Enter
screen_contains 'List Transactions (COTRN00)'
screen_contains 'Page: 1/25    Records: 300'
send PageDown
screen_contains 'Page: 2/25'
send F3
screen_contains 'Main Menu (COMEN01)'
send 90 Enter
screen_contains 'Batch completed (rc=0).'
screen_contains 'CBTRN01C: rc=0'
send F3
screen_contains 'Main Menu (COMEN01)'
send F3
screen_contains 'CardDemo Sign-on (COSGN00)'
send F3
for ((i=0; i<50; i++)); do
    if [[ $("${tmux_server[@]}" display-message -p '#{pane_dead}:#{pane_dead_status}') == 1:0 ]]; then
        printf 'Verified: 80x24 Docker terminal exited with rc=0\n'
        exit 0
    fi
    sleep 0.1
done
echo 'Terminal did not exit cleanly' >&2
exit 1
