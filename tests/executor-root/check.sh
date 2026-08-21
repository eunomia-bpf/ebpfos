#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
vmlinux=${EXECUTOR_ROOT_VMLINUX:?EXECUTOR_ROOT_VMLINUX is required}
bpftool=${BPFTOOL:-"$root/kernel/tools/bpf/bpftool/bpftool"}
package=${EXECUTOR_ROOT_ADMISSION_PACKAGE:-"$root/.build/admission/fault-test/package"}
runtime_sha=sha256:40f6ac8b59bd88041a6cb945cfd2fccf47c33c14462bc14793be00e9e3f7a494
contract="$root/contracts/platform/executor-root-regression.json"
matrix="$root/contracts/platform/x86_64-kvm-virtio.mvp.json"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-executor-root.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM

python3 -m py_compile "$root/tools/component-gen/executor_root_gen.py"
python3 "$root/tools/component-gen/executor_root_gen.py" header \
	--contract "$contract" --matrix "$matrix" \
	--output "$temporary/executor-root.generated.h"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$root/components/include" -I"$temporary" -Wall -Wextra -Werror \
	-c "$root/components/mvp/root/executor_root.bpf.c" \
	-o "$temporary/executor-root.bpf.o"
llvm-readelf -r "$temporary/executor-root.bpf.o" |
	grep -q 'bpf_ebpfos_executor_root_publish'
llvm-readelf -r "$temporary/executor-root.bpf.o" |
	grep -q 'bpf_ebpfos_executor_root_read'
python3 "$root/tools/component-gen/executor_root_gen.py" bundle \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/bundle"
python3 "$root/tools/component-gen/executor_root_gen.py" verify \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/bundle"

cp -a "$temporary/bundle" "$temporary/stale-bundle"
printf '\001' >>"$temporary/stale-bundle/maps/target.manifest.bin"
if python3 "$root/tools/component-gen/executor_root_gen.py" verify \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/stale-bundle"; then
	echo "stale executor-root map mutant passed" >&2
	exit 1
fi

python3 - "$contract" "$temporary/relabel.json" <<'PY'
import json, pathlib, sys
value = json.loads(pathlib.Path(sys.argv[1]).read_bytes())
value["roles"][1]["role_type"] = value["roles"][0]["role_type"]
pathlib.Path(sys.argv[2]).write_text(
    json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n")
PY
if python3 "$root/tools/component-gen/executor_root_gen.py" header \
	--contract "$temporary/relabel.json" --matrix "$matrix" \
	--output "$temporary/relabel.h"; then
	echo "duplicate/relabel role mutant passed" >&2
	exit 1
fi

cc -fsyntax-only -O2 -Wall -Wextra -Werror -std=gnu11 \
	-D__EXPORTED_HEADERS__ -I"$root/cmd" -I"$temporary/bundle" \
	-I"$root/kernel/include/uapi" -I"$root/kernel/tools/lib" \
	-I"$root/kernel/tools/include" -I"$root/kernel/tools/include/uapi" \
	"$root/cmd/ebpfos-executor-root-test.c" "$root/cmd/ebpfos-elf.c" \
	"$root/cmd/ebpfos-package.c" "$root/cmd/ebpfos-json.c" \
	"$root/cmd/ebpfos-sha256.c"
"$root/tests/mvp-closure/check-native-boundary.sh"
printf 'EXECUTOR_ROOT_FOCUSED_PASS roles=2 signed_bundle=RUNTIME_REQUIRED relabel=REJECT stale_map=REJECT hardware_root_claim=NOT_MADE roles_closed=0\n'
