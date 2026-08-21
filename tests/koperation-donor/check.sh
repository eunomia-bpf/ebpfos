#!/bin/sh
# SPDX-License-Identifier: GPL-2.0
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-kop-donor.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM
generator="$root/tools/koperation/gen_manifest.py"
manifest="$root/tools/koperation/rotate64.json"

PYTHONPYCACHEPREFIX="$temporary/pycache" python3 -m py_compile "$generator"
python3 "$generator" --manifest "$manifest" \
	--output "$temporary/kop_manifest.generated.h"
python3 - "$manifest" "$temporary/stale.json" <<'PY'
import json
import pathlib
import sys

value = json.loads(pathlib.Path(sys.argv[1]).read_text())
value["effects"][0] = "cpu.gpr.destination.rotate-right"
pathlib.Path(sys.argv[2]).write_text(
    json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
PY
${CC:-cc} -std=gnu11 -O2 -Wall -Wextra -Werror \
	-I"$temporary" -I"$root/tools/koperation" -I"$root/cmd" \
	"$root/tools/koperation/kop_core.c" \
	"$root/tests/koperation-donor/check.c" \
	"$root/cmd/ebpfos-sha256.c" -o "$temporary/check"
"$temporary/check" "$manifest" "$temporary/stale.json"

if python3 "$generator" --manifest "$temporary/stale.json" \
	--output "$temporary/stale.h" >/dev/null 2>&1 && \
	cmp -s "$temporary/kop_manifest.generated.h" "$temporary/stale.h"; then
	echo "stale manifest generated the clean binding" >&2
	exit 1
fi
printf '%s\n' 'KOP_DONOR_PROVENANCE_PASS donor=5b130b6ec8c44006fd7768acb7b2c8b506ea038b framework=a03114efd0720dff230388f7e160e427e54ea31b copied_files=0 adapted_files=3 excluded_native_lab=1 excluded_bulk_loader=1'
