#!/bin/sh
# usage: run-mini.sh BUNDLE PLAN OUT MEMORY_MIB
# One guest boots Native and publishes every shard of PLAN (a plan cut by mini-plan.py); the console and the result are in OUT/vm.log.
mkdir -p "$3/cwd"
cd "$3/cwd" || exit 1
PYTHONPATH=/workspaces/repository python3 -c 'from runtime.cli import main; raise SystemExit(main())' --bundle "$1" vm --image native --memory "$4" --idle-timeout 3600 --out "$3/out" --publish-image "$2" > "$3/vm.log" 2>&1
echo rc=$? >> "$3/vm.log"
