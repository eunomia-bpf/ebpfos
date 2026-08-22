#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
vmlinux=${EXECUTOR_ROOT_VMLINUX:?EXECUTOR_ROOT_VMLINUX is required}
bpftool=${BPFTOOL:-"$root/kernel/tools/bpf/bpftool/bpftool"}
package=${EXECUTOR_ROOT_ADMISSION_PACKAGE:-"$root/.build/admission/fault-test/package"}
runtime_sha=sha256:85c3f13340f152551fc7ad10eee7c2f3393e35bddfb39606a25798ee8e96633f
contract="$root/contracts/platform/executor-root-regression.json"
matrix="$root/contracts/platform/x86_64-kvm-virtio.mvp.json"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-executor-root.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM
export PYTHONPYCACHEPREFIX="$temporary/pycache"

python3 -m py_compile "$root/tools/component-gen/executor_root_gen.py"
python3 "$root/tools/component-gen/executor_root_gen.py" header \
	--contract "$contract" --matrix "$matrix" \
	--output "$temporary/executor-root.generated.h"
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$root/components/include" -I"$temporary" -Wall -Wextra -Werror \
	-c "$root/components/mvp/root/executor_root.bpf.c" \
	-o "$temporary/executor-root.bpf.o"
for variant in 1 2; do
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-DEBPFOS_EXECUTOR_PORTAL_PROVIDER_VARIANT="$variant" \
		-I"$root/components/include" -Wall -Wextra -Werror \
		-c "$root/components/mvp/root/executor_portal_test_provider.bpf.c" \
		-o "$temporary/executor-portal-test-provider-v$variant.bpf.o"
done
if cmp -s "$temporary/executor-portal-test-provider-v1.bpf.o" \
	"$temporary/executor-portal-test-provider-v2.bpf.o"; then
	echo "distinct portal provider source variants produced one ELF" >&2
	exit 1
fi
llvm-readelf -r "$temporary/executor-root.bpf.o" |
	grep -q 'bpf_ebpfos_executor_root_publish'
llvm-readelf -r "$temporary/executor-root.bpf.o" |
	grep -q 'bpf_ebpfos_executor_root_read'
llvm-readelf -r "$temporary/executor-root.bpf.o" |
	grep -q 'bpf_ebpfos_executor_root_call'
python3 "$root/tools/component-gen/executor_root_gen.py" bundle \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--portal-provider-v1-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--portal-provider-v2-object "$temporary/executor-portal-test-provider-v2.bpf.o" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/bundle"
python3 "$root/tools/component-gen/executor_root_gen.py" verify \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--portal-provider-v1-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--portal-provider-v2-object "$temporary/executor-portal-test-provider-v2.bpf.o" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/bundle"

cp -a "$temporary/bundle" "$temporary/stale-bundle"
printf '\001' >>"$temporary/stale-bundle/maps/target.manifest.bin"
if python3 "$root/tools/component-gen/executor_root_gen.py" verify \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--portal-provider-v1-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--portal-provider-v2-object "$temporary/executor-portal-test-provider-v2.bpf.o" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/stale-bundle"; then
	echo "stale executor-root map mutant passed" >&2
	exit 1
fi

cp -a "$temporary/bundle" "$temporary/stale-policy-bundle"
printf '\001' >>"$temporary/stale-policy-bundle/policies/g3.record.bin"
if python3 "$root/tools/component-gen/executor_root_gen.py" verify \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--portal-provider-v1-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--portal-provider-v2-object "$temporary/executor-portal-test-provider-v2.bpf.o" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/stale-policy-bundle"; then
	echo "stale executor-root rotation policy mutant passed" >&2
	exit 1
fi

if python3 "$root/tools/component-gen/executor_root_gen.py" bundle \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--portal-provider-v1-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--portal-provider-v2-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/same-image-bundle"; then
	echo "same provider load-image mutant passed" >&2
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
cc -O2 -Wall -Wextra -Werror -std=gnu11 -I"$root/cmd" \
	"$root/tests/executor-root/test-verifier-log.c" \
	"$root/cmd/ebpfos-elf.c" -o "$temporary/test-verifier-log"
"$temporary/test-verifier-log"
"$root/tests/mvp-closure/check-native-boundary.sh"
printf 'EXECUTOR_ROOT_FOCUSED_PASS roles=2 import_manifest=CACHED caller_policy_bound=1216 provider_images=DISTINCT same_image=REJECT policy_rotation=2-to-3 stale_previous=REJECT signed_bundle=RUNTIME_REQUIRED relabel=REJECT stale_map=REJECT hardware_root_claim=NOT_MADE roles_closed=0\n'
