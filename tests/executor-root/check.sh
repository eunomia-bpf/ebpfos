#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu

root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
vmlinux=${EXECUTOR_ROOT_VMLINUX:?EXECUTOR_ROOT_VMLINUX is required}
bpftool=${BPFTOOL:-"$root/kernel/tools/bpf/bpftool/bpftool"}
package=${EXECUTOR_ROOT_ADMISSION_PACKAGE:-"$root/.build/admission/fault-test/package"}
source_component=${EXECUTOR_ROOT_SOURCE_COMPONENT_PACKAGE:-}
source_graph=${EXECUTOR_ROOT_SOURCE_GRAPH_PACKAGE:-}
source_state=${EXECUTOR_ROOT_SOURCE_STATE_PACKAGE:-}
runtime_sha=sha256:8ad3dd1373afd1aa6cae19713e66b80c5bd77c1f65c5cd5f9c13b12016ab5df9
contract="$root/contracts/platform/executor-root-regression.json"
matrix="$root/contracts/platform/x86_64-kvm-virtio.mvp.json"
temporary=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-executor-root.XXXXXX")
trap 'rm -rf -- "$temporary"' EXIT HUP INT TERM
export PYTHONPYCACHEPREFIX="$temporary/pycache"

executor_root_gen()
{
	action=$1
	shift
	set -- "$root/tools/component-gen/executor_root_gen.py" "$action" "$@"
	if [ -n "$source_component" ]; then
		set -- "$@" --source-component-package "$source_component"
	fi
	if [ -n "$source_graph" ]; then
		set -- "$@" --source-graph-package "$source_graph"
	fi
	if [ -n "$source_state" ]; then
		set -- "$@" --source-state-package "$source_state"
	fi
	python3 "$@"
}

if [ -n "$source_component" ]; then
	case "$source_component" in /*) ;; *) source_component="$root/$source_component" ;; esac
	if [ ! -d "$source_component" ] || [ -L "$source_component" ]; then
		echo "unsafe source component package" >&2
		exit 2
	fi
fi
if [ -n "$source_graph" ]; then
	case "$source_graph" in /*) ;; *) source_graph="$root/$source_graph" ;; esac
	if [ ! -d "$source_graph" ] || [ -L "$source_graph" ]; then
		echo "unsafe source graph package" >&2
		exit 2
	fi
fi
if [ -n "$source_state" ]; then
	case "$source_state" in /*) ;; *) source_state="$root/$source_state" ;; esac
	if [ ! -d "$source_state" ] || [ -L "$source_state" ]; then
		echo "unsafe source state package" >&2
		exit 2
	fi
fi

python3 -m py_compile "$root/tools/component-gen/executor_root_gen.py" \
	"$root/tests/executor-root/test_source_binding.py"
if [ -n "$source_component" ]; then
	python3 "$root/tests/executor-root/test_source_binding.py" \
		--root "$root" --package "$source_component" --vmlinux "$vmlinux"
fi
python3 "$root/tools/component-gen/executor_root_gen.py" header \
	--contract "$contract" --matrix "$matrix" \
	--output "$temporary/executor-root.generated.h"
grep -q '^#define EBPFOS_EXECUTOR_ROOT_ROLE_CAPACITY 8U$' \
	"$temporary/executor-root.generated.h"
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
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-DEBPFOS_COMPONENT_CALL_TEST_VARIANT="$variant" \
		-I"$root/components/include" -Wall -Wextra -Werror \
		-c "$root/components/mvp/root/component_call_test_provider.bpf.c" \
		-o "$temporary/component-call-test-provider-v$variant.bpf.o"
done
clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$root/components/include" -Wall -Wextra -Werror \
	-c "$root/components/mvp/root/mmu_root_state.bpf.c" \
	-o "$temporary/mmu-root-state.bpf.o"
python3 "$root/tools/component-gen/hardware_root_gen.py" \
	--table "$root/contracts/platform/x86_64-kvm-virtio.hardware-roots.json" \
	--koperation-spec "$root/kernel/kernel/ebpfos/koperation-operations.json" \
	--output "$temporary/hardware-root.bpf.s"
python3 - "$root" "$temporary/hardware-root.bpf.s" <<'PY'
import json
import pathlib
import sys

root = pathlib.Path(sys.argv[1])
assembly = pathlib.Path(sys.argv[2]).read_text()
table = json.loads((root / "contracts/platform/x86_64-kvm-virtio.hardware-roots.json").read_bytes())
roles = [item for item in table["roles"]
         if item["status"] == "transaction-mechanism-executable"]
for index, role in enumerate(roles):
    source = role["operation"]["input_register"]
    context = next(register for register in (6, 7, 9) if register != source)
    section = assembly.split(f"ebpfos_hardware_root_component_{index}:\n", 1)[1]
    if f"\tr{context} = r1\n\tr{source} = *(u64 *)(r{context} + 40)\n" not in section:
        raise SystemExit("hardware-root context/input register allocation drift")
    if f"\t*(u64 *)(r{context} + 176) = r8\n" not in section:
        raise SystemExit("hardware-root context register was not preserved")
print("HARDWARE_ROOT_REGISTER_ALLOCATION_PASS roles=%u" % len(roles))
PY
llvm-mc -triple=bpfel -filetype=obj \
	-o "$temporary/hardware-root.bpf.o" "$temporary/hardware-root.bpf.s"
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
executor_root_gen bundle \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--portal-provider-v1-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--portal-provider-v2-object "$temporary/executor-portal-test-provider-v2.bpf.o" \
	--component-provider-object "$temporary/component-call-test-provider-v1.bpf.o" \
	--component-provider-object "$temporary/component-call-test-provider-v2.bpf.o" \
	--root-state-provider-object "$temporary/mmu-root-state.bpf.o" \
	--hardware-provider-object "$temporary/hardware-root.bpf.o" \
	--hardware-roots "$root/contracts/platform/x86_64-kvm-virtio.hardware-roots.json" \
	--koperation-spec "$root/kernel/kernel/ebpfos/koperation-operations.json" \
	--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
	--output "$temporary/bundle"

verify_bundle()
{
	executor_root_gen verify \
		--contract "$contract" --matrix "$matrix" --package "$package" \
		--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
		--portal-provider-v1-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
		--portal-provider-v2-object "$temporary/executor-portal-test-provider-v2.bpf.o" \
		--component-provider-object "$temporary/component-call-test-provider-v1.bpf.o" \
		--component-provider-object "$temporary/component-call-test-provider-v2.bpf.o" \
		--root-state-provider-object "$temporary/mmu-root-state.bpf.o" \
		--hardware-provider-object "$temporary/hardware-root.bpf.o" \
		--hardware-roots "$root/contracts/platform/x86_64-kvm-virtio.hardware-roots.json" \
		--koperation-spec "$root/kernel/kernel/ebpfos/koperation-operations.json" \
		--bpftool "$bpftool" --runtime-policy-sha256 "$runtime_sha" \
		--output "$1"
}

verify_bundle "$temporary/bundle"

python3 - "$root" "$temporary/bundle" <<'PY'
import pathlib
import struct
import sys

root = pathlib.Path(sys.argv[1])
bundle = pathlib.Path(sys.argv[2])
sys.path.insert(0, str(root / "tools/component-gen"))
import admission_wire

stable = ("provider_type_id", "runtime_schema_u64", "capability_mask",
          "effect_mask", "abi_id", "context_size", "contract_sha256",
          "interface_sha256")
for variant in (1, 2):
    source = (bundle / f"descriptors/component-provider-v{variant}.descriptor.bin").read_bytes()
    target = (bundle / f"descriptors/component-successor-v{variant}.descriptor.bin").read_bytes()
    predecessor = bytes.fromhex(admission_wire.content_digest(source)[7:])
    offset = admission_wire.DESCRIPTOR_OFFSETS["predecessor_content_digest"]
    if target[offset:offset + 32] != predecessor:
        raise SystemExit("component successor predecessor identity mismatch")
    for name in stable:
        offset = admission_wire.DESCRIPTOR_OFFSETS[name]
        size = 32 if name.endswith("sha256") else (4 if name == "context_size" else 8)
        if source[offset:offset + size] != target[offset:offset + size]:
            raise SystemExit(f"component successor contract drift: {name}")
    version_offset = admission_wire.DESCRIPTOR_OFFSETS["component_version"]
    if struct.unpack_from("<Q", target, version_offset)[0] != \
            struct.unpack_from("<Q", source, version_offset)[0] + 1:
        raise SystemExit("component successor version is not monotonic")
hardware = sorted((bundle / "descriptors").glob(
    "hardware-root-provider-*.descriptor.bin"))
table = __import__("json").loads(
    (root / "contracts/platform/x86_64-kvm-virtio.hardware-roots.json").read_bytes())
expected_hardware = sum(
    role["status"] == "transaction-mechanism-executable"
    for role in table["roles"])
if len(hardware) != expected_hardware:
    raise SystemExit("hardware-root generated role cardinality mismatch")
for source_path in hardware:
    index = source_path.stem.removeprefix("hardware-root-provider-").removesuffix(".descriptor")
    target_path = bundle / "descriptors" / f"hardware-root-successor-provider-{index}.descriptor.bin"
    source = source_path.read_bytes()
    target = target_path.read_bytes()
    predecessor = bytes.fromhex(admission_wire.content_digest(source)[7:])
    offset = admission_wire.DESCRIPTOR_OFFSETS["predecessor_content_digest"]
    if target[offset:offset + 32] != predecessor:
        raise SystemExit("hardware-root successor predecessor identity mismatch")
    for name in stable:
        offset = admission_wire.DESCRIPTOR_OFFSETS[name]
        size = 32 if name.endswith("sha256") else (4 if name == "context_size" else 8)
        if source[offset:offset + size] != target[offset:offset + size]:
            raise SystemExit(f"hardware-root successor contract drift: {name}")
for name in ("component-publisher", "component-successor-publisher"):
    manifest = (bundle / f"maps/{name}.manifest.bin").read_bytes()
    if struct.unpack_from("<Q", manifest, 16)[0] != 1 << 4:
        raise SystemExit("typed state-read component authority is not exact")
if (bundle / "source-state.package.json").exists():
    source_provider = (bundle / "descriptors/source-state-provider.descriptor.bin").read_bytes()
    source_successor = (bundle / "descriptors/source-state-successor.descriptor.bin").read_bytes()
    source_image = (bundle / "maps/source-state-arena.bin").read_bytes()
    if len(source_image) == 0:
        raise SystemExit("source-state arena is empty")
    predecessor = bytes.fromhex(admission_wire.content_digest(source_provider)[7:])
    predecessor_offset = admission_wire.DESCRIPTOR_OFFSETS["predecessor_content_digest"]
    if source_successor[predecessor_offset:predecessor_offset + 32] != predecessor:
        raise SystemExit("source-state successor predecessor identity mismatch")
    initial_offset = admission_wire.DESCRIPTOR_OFFSETS["initial_map_sha256"]
    expected_state = __import__("hashlib").sha256(source_image).digest()
    for descriptor in (source_provider, source_successor):
        if descriptor[initial_offset:initial_offset + 32] != expected_state:
            raise SystemExit("source-state descriptor/arena Alpha mismatch")
    resource_offset = admission_wire.DESCRIPTOR_OFFSETS["resource"]
    if not any(source_provider[resource_offset:resource_offset + 64]):
        raise SystemExit("source-state descriptor lacks a typed resource")
source_state = (bundle / "descriptors/mmu-root-state-source.descriptor.bin").read_bytes()
target_state = (bundle / "descriptors/mmu-root-state-target.descriptor.bin").read_bytes()
offset = admission_wire.DESCRIPTOR_OFFSETS["predecessor_content_digest"]
if target_state[offset:offset + 32] != bytes.fromhex(
        admission_wire.content_digest(source_state)[7:]):
    raise SystemExit("MMU root-state successor did not bind its predecessor")
print("EXECUTOR_COMPONENT_SUCCESSOR_PASS predecessor=EXACT contract=STABLE authority=STATE_READ_EXACT state_resource=FROZEN_READONLY_ARRAY hardware_root=EXACT")
PY

cp -a "$temporary/bundle" "$temporary/stale-bundle"
printf '\001' >>"$temporary/stale-bundle/maps/target.manifest.bin"
if verify_bundle "$temporary/stale-bundle"; then
	echo "stale executor-root map mutant passed" >&2
	exit 1
fi

cp -a "$temporary/bundle" "$temporary/stale-root-state-bundle"
python3 - "$temporary/stale-root-state-bundle/maps/mmu-root-state-target.bin" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
value = bytearray(path.read_bytes())
value[-1] ^= 1
path.write_bytes(value)
PY
if verify_bundle "$temporary/stale-root-state-bundle"; then
	echo "stale MMU root-state image mutant passed" >&2
	exit 1
fi

if [ -n "$source_state" ]; then
	cp -a "$temporary/bundle" "$temporary/stale-source-state-bundle"
	python3 - "$temporary/stale-source-state-bundle/maps/source-state-arena.bin" <<'PY'
import pathlib
import sys

path = pathlib.Path(sys.argv[1])
value = bytearray(path.read_bytes())
value[len(value) // 2] ^= 1
path.write_bytes(value)
PY
	if verify_bundle "$temporary/stale-source-state-bundle"; then
		echo "stale source-state arena mutant passed" >&2
		exit 1
	fi
fi

cp -a "$temporary/bundle" "$temporary/stale-policy-bundle"
printf '\001' >>"$temporary/stale-policy-bundle/policies/g3.record.bin"
if verify_bundle "$temporary/stale-policy-bundle"; then
	echo "stale executor-root rotation policy mutant passed" >&2
	exit 1
fi

if executor_root_gen bundle \
	--contract "$contract" --matrix "$matrix" --package "$package" \
	--object "$temporary/executor-root.bpf.o" --vmlinux "$vmlinux" \
	--portal-provider-v1-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--portal-provider-v2-object "$temporary/executor-portal-test-provider-v1.bpf.o" \
	--component-provider-object "$temporary/component-call-test-provider-v1.bpf.o" \
	--component-provider-object "$temporary/component-call-test-provider-v2.bpf.o" \
	--root-state-provider-object "$temporary/mmu-root-state.bpf.o" \
	--hardware-provider-object "$temporary/hardware-root.bpf.o" \
	--hardware-roots "$root/contracts/platform/x86_64-kvm-virtio.hardware-roots.json" \
	--koperation-spec "$root/kernel/kernel/ebpfos/koperation-operations.json" \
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
printf 'EXECUTOR_ROOT_FOCUSED_PASS roles=3 import_manifest=CACHED caller_policy_bound=1216 provider_images=DISTINCT same_image=REJECT policy_rotation=2-to-3 stale_previous=REJECT signed_bundle=RUNTIME_REQUIRED relabel=REJECT stale_map=REJECT hardware_root_claim=NOT_MADE roles_closed=0\n'
