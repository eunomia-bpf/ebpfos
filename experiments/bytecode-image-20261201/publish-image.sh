#!/bin/sh
# usage: publish-image.sh BUNDLE PLAN WORK
# Whole-image publication of PLAN in one Native guest: the guest loads every shard, keeps all of them published
# side by side, runs check/image-check.sh of this folder (copied to WORK/check with run.py, catalog.json, syscall.c and the
# built syscall.component), then restores every shard. Output in WORK/pub-out, console and result in WORK/pub.log.
# The guest needs 8,400 MiB of host MemAvailable to start.
cd "$3/check" || exit 1
until [ "$(awk '/^MemAvailable/{print int($2/1024)}' /proc/meminfo)" -ge 8400 ]; do sleep 20; done
rm -rf "$3/pub-out"
PYTHONPATH=/workspaces/repository python3 -c 'from runtime.cli import main; raise SystemExit(main())' --bundle "$1" vm --image native --memory 7168 --idle-timeout 3600 --out "$3/pub-out" --publish-image "$2" --command 'sh image-check.sh' > "$3/pub.log" 2>&1
echo rc=$? >> "$3/pub.log"
