#!/usr/bin/env bash
set -euo pipefail
here=$(dirname "$0")

if (($# == 0)); then
    if [[ -t 0 && -t 1 ]]; then
        set -- ui
    else
        set -- batch
    fi
fi

case $1 in
    ui)
        export TERM=${TERM:-xterm}
        exec python3 -B "$here/carddemo_ui.py"
        ;;
    batch)
        shift
        exec bash "$here/run-batch.sh" "$@"
        ;;
    test)
        exec bash "$here/test-batch.sh"
        ;;
    *)
        exec bash "$here/run-batch.sh" "$@"
        ;;
esac
