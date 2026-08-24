#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
KERNEL=${1:-"$ROOT/kernel"}
OUT=${2:-"$ROOT/.build/bpf-native"}
export PYTHONDONTWRITEBYTECODE=1
CLANG=${CLANG:-clang}
BPFTOOL=${BPFTOOL:-bpftool}
LLVM_READELF=${LLVM_READELF:-llvm-readelf}
LLVM_OBJDUMP=${LLVM_OBJDUMP:-llvm-objdump}
LLVM_MC=${LLVM_MC:-llvm-mc}
VMLINUX=${VMLINUX:-"$ROOT/.build/kernel-x86_64/vmlinux"}
MVP_ROOT_PACKAGE="$OUT/mvp-root-package"
EXECUTOR_ROOT_PACKAGE="$OUT/executor-root-package"
EXECUTOR_ROOT_WORK="$OUT/executor-root-work"
SOURCE_COMPONENT_PACKAGE=${EBPFOS_SOURCE_COMPONENT_PACKAGE:-}
SOURCE_GRAPH_PACKAGE=${EBPFOS_SOURCE_GRAPH_PACKAGE:-}
SOURCE_STATE_PACKAGE=${EBPFOS_SOURCE_STATE_PACKAGE:-}
ADMISSION_PROFILE=${EBPFOS_ADMISSION_PROFILE:-}

executor_root_gen()
{
	action=$1
	shift
	set -- "$ROOT/tools/component-gen/executor_root_gen.py" "$action" "$@"
	if [ -n "$SOURCE_COMPONENT_PACKAGE" ]; then
		set -- "$@" --source-component-package "$SOURCE_COMPONENT_PACKAGE"
	fi
	if [ -n "$SOURCE_GRAPH_PACKAGE" ]; then
		set -- "$@" --source-graph-package "$SOURCE_GRAPH_PACKAGE"
	fi
	if [ -n "$SOURCE_STATE_PACKAGE" ]; then
		set -- "$@" --source-state-package "$SOURCE_STATE_PACKAGE"
	fi
	python3 "$@"
}
command -v "$CLANG" >/dev/null || { echo "missing $CLANG" >&2; exit 2; }
command -v "$LLVM_READELF" >/dev/null || { echo "missing $LLVM_READELF" >&2; exit 2; }
command -v "$LLVM_OBJDUMP" >/dev/null || { echo "missing $LLVM_OBJDUMP" >&2; exit 2; }
command -v "$LLVM_MC" >/dev/null || { echo "missing $LLVM_MC" >&2; exit 2; }
if [ "${BPFTOOL#/}" != "$BPFTOOL" ]; then
	test -x "$BPFTOOL" || { echo "missing executable $BPFTOOL" >&2; exit 2; }
else
	command -v "$BPFTOOL" >/dev/null || { echo "missing $BPFTOOL" >&2; exit 2; }
fi
printf 'int x;' | "$CLANG" -target bpf -x c -c -o /dev/null - 2>/dev/null || { echo "$CLANG does not include the BPF backend" >&2; exit 2; }
mkdir -p "$OUT"
for source in tests/oracles/object/cell_v1.bpf.c tests/oracles/object/cell_v2.bpf.c tests/oracles/object/cell_fault.bpf.c components/file/file_v1.bpf.c components/file/file_v2.bpf.c components/file/file_v2_fault.bpf.c components/file/file_split_v2.bpf.c; do
	name=$(basename "$source" .bpf.c)
	"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 -I"$ROOT/components/include" -Wall -Wextra -Werror -c "$ROOT/$source" -o "$OUT/$name.bpf.o"
done
for variant in 1 2; do
	"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-DEBPFOS_EXECUTOR_PORTAL_PROVIDER_VARIANT="$variant" \
		-I"$ROOT/components/include" -Wall -Wextra -Werror \
		-c "$ROOT/components/mvp/root/executor_portal_test_provider.bpf.c" \
		-o "$OUT/executor_portal_test_provider_v$variant.bpf.o"
	"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-DEBPFOS_COMPONENT_CALL_TEST_VARIANT="$variant" \
		-I"$ROOT/components/include" -Wall -Wextra -Werror \
		-c "$ROOT/components/mvp/root/component_call_test_provider.bpf.c" \
		-o "$OUT/component_call_test_provider_v$variant.bpf.o"
done
"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$ROOT/components/include" -Wall -Wextra -Werror \
	-c "$ROOT/components/mvp/root/mmu_root_state.bpf.c" \
	-o "$OUT/mmu_root_state.bpf.o"
"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-DEBPFOS_FILE_V1_TEST_LOSSY_EXPORT=1 \
	-I"$ROOT/components/include" -Wall -Wextra -Werror \
	-c "$ROOT/components/file/file_v1.bpf.c" \
	-o "$OUT/file_lossy.bpf.o"

rm -rf "$MVP_ROOT_PACKAGE"
python3 "$ROOT/tools/component-gen/typed_root_gen.py" generate \
	--matrix "$ROOT/contracts/platform/x86_64-kvm-virtio.mvp.json" \
	--output "$MVP_ROOT_PACKAGE"
python3 "$ROOT/tools/component-gen/typed_root_gen.py" verify \
	--matrix "$ROOT/contracts/platform/x86_64-kvm-virtio.mvp.json" \
	--output "$MVP_ROOT_PACKAGE"
"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-I"$ROOT/components/include" -I"$MVP_ROOT_PACKAGE" \
	-Wall -Wextra -Werror \
	-c "$ROOT/components/mvp/root/root_transaction.bpf.c" \
	-o "$OUT/mvp-root-transaction.bpf.o"
"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
	-DEBPFOS_MVP_ROOT_UNSAFE_MUTANT=1 \
	-I"$ROOT/components/include" -I"$MVP_ROOT_PACKAGE" \
	-Wall -Wextra -Werror \
	-c "$ROOT/components/mvp/root/root_transaction.bpf.c" \
	-o "$OUT/mvp-root-unlocked-mutant.bpf.o"

if [ "$ADMISSION_PROFILE" = fault-test ]; then
	if [ -n "$SOURCE_COMPONENT_PACKAGE" ]; then
		case "$SOURCE_COMPONENT_PACKAGE" in
			/*) ;;
			*) SOURCE_COMPONENT_PACKAGE="$ROOT/$SOURCE_COMPONENT_PACKAGE" ;;
		esac
		if [ ! -d "$SOURCE_COMPONENT_PACKAGE" ] ||
		   [ -L "$SOURCE_COMPONENT_PACKAGE" ] ||
		   find "$SOURCE_COMPONENT_PACKAGE" -type l -print -quit | grep -q .; then
			echo "unsafe source component package: $SOURCE_COMPONENT_PACKAGE" >&2
			exit 2
		fi
	fi
	if [ -n "$SOURCE_GRAPH_PACKAGE" ]; then
		case "$SOURCE_GRAPH_PACKAGE" in
			/*) ;;
			*) SOURCE_GRAPH_PACKAGE="$ROOT/$SOURCE_GRAPH_PACKAGE" ;;
		esac
		if [ ! -d "$SOURCE_GRAPH_PACKAGE" ] ||
		   [ -L "$SOURCE_GRAPH_PACKAGE" ] ||
		   find "$SOURCE_GRAPH_PACKAGE" -type l -print -quit | grep -q .; then
			echo "unsafe source graph package: $SOURCE_GRAPH_PACKAGE" >&2
			exit 2
		fi
	fi
	if [ -n "$SOURCE_STATE_PACKAGE" ]; then
		case "$SOURCE_STATE_PACKAGE" in
			/*) ;;
			*) SOURCE_STATE_PACKAGE="$ROOT/$SOURCE_STATE_PACKAGE" ;;
		esac
		if [ ! -d "$SOURCE_STATE_PACKAGE" ] ||
		   [ -L "$SOURCE_STATE_PACKAGE" ] ||
		   find "$SOURCE_STATE_PACKAGE" -type l -print -quit | grep -q .; then
			echo "unsafe source state package: $SOURCE_STATE_PACKAGE" >&2
			exit 2
		fi
	fi
	rm -rf "$EXECUTOR_ROOT_PACKAGE" "$EXECUTOR_ROOT_WORK"
	mkdir -p "$EXECUTOR_ROOT_WORK"
	python3 "$ROOT/tools/component-gen/executor_root_gen.py" header \
		--contract "$ROOT/contracts/platform/executor-root-regression.json" \
		--matrix "$ROOT/contracts/platform/x86_64-kvm-virtio.mvp.json" \
		--output "$EXECUTOR_ROOT_WORK/executor-root.generated.h"
	"$CLANG" -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-I"$ROOT/components/include" -I"$EXECUTOR_ROOT_WORK" \
		-Wall -Wextra -Werror \
		-c "$ROOT/components/mvp/root/executor_root.bpf.c" \
		-o "$EXECUTOR_ROOT_WORK/executor-root.bpf.o"
	python3 "$ROOT/tools/component-gen/hardware_root_gen.py" \
		--table "$ROOT/contracts/platform/x86_64-kvm-virtio.hardware-roots.json" \
		--koperation-spec "$KERNEL/kernel/ebpfos/koperation-operations.json" \
		--output "$EXECUTOR_ROOT_WORK/hardware-root.bpf.s"
	"$LLVM_MC" -triple=bpfel -filetype=obj \
		-o "$EXECUTOR_ROOT_WORK/hardware-root.bpf.o" \
		"$EXECUTOR_ROOT_WORK/hardware-root.bpf.s"
	executor_root_gen bundle \
		--contract "$ROOT/contracts/platform/executor-root-regression.json" \
		--matrix "$ROOT/contracts/platform/x86_64-kvm-virtio.mvp.json" \
		--package "$ROOT/.build/admission/fault-test/package" \
		--object "$EXECUTOR_ROOT_WORK/executor-root.bpf.o" \
		--portal-provider-v1-object "$OUT/executor_portal_test_provider_v1.bpf.o" \
		--portal-provider-v2-object "$OUT/executor_portal_test_provider_v2.bpf.o" \
		--component-provider-object "$OUT/component_call_test_provider_v1.bpf.o" \
		--component-provider-object "$OUT/component_call_test_provider_v2.bpf.o" \
		--root-state-provider-object "$OUT/mmu_root_state.bpf.o" \
		--hardware-provider-object "$EXECUTOR_ROOT_WORK/hardware-root.bpf.o" \
		--hardware-roots "$ROOT/contracts/platform/x86_64-kvm-virtio.hardware-roots.json" \
		--koperation-spec "$KERNEL/kernel/ebpfos/koperation-operations.json" \
		--vmlinux "$VMLINUX" --bpftool "$BPFTOOL" \
		--runtime-policy-sha256 sha256:8ad3dd1373afd1aa6cae19713e66b80c5bd77c1f65c5cd5f9c13b12016ab5df9 \
		--output "$EXECUTOR_ROOT_PACKAGE"
	"$ROOT/scripts/sign-executor-root-bundle.sh" \
		"$ROOT/.build/admission/fault-test" "$EXECUTOR_ROOT_PACKAGE"
	executor_root_gen verify \
		--contract "$ROOT/contracts/platform/executor-root-regression.json" \
		--matrix "$ROOT/contracts/platform/x86_64-kvm-virtio.mvp.json" \
		--package "$ROOT/.build/admission/fault-test/package" \
		--object "$EXECUTOR_ROOT_WORK/executor-root.bpf.o" \
		--portal-provider-v1-object "$OUT/executor_portal_test_provider_v1.bpf.o" \
		--portal-provider-v2-object "$OUT/executor_portal_test_provider_v2.bpf.o" \
		--component-provider-object "$OUT/component_call_test_provider_v1.bpf.o" \
		--component-provider-object "$OUT/component_call_test_provider_v2.bpf.o" \
		--root-state-provider-object "$OUT/mmu_root_state.bpf.o" \
		--hardware-provider-object "$EXECUTOR_ROOT_WORK/hardware-root.bpf.o" \
		--hardware-roots "$ROOT/contracts/platform/x86_64-kvm-virtio.hardware-roots.json" \
		--koperation-spec "$KERNEL/kernel/ebpfos/koperation-operations.json" \
		--vmlinux "$VMLINUX" --bpftool "$BPFTOOL" \
		--runtime-policy-sha256 sha256:8ad3dd1373afd1aa6cae19713e66b80c5bd77c1f65c5cd5f9c13b12016ab5df9 \
		--output "$EXECUTOR_ROOT_PACKAGE"
fi

audit_file_provider()
{
	provider_object=$1
	provider_section=$2
	provider_map=$3

"$LLVM_READELF" --file-header "$provider_object" |
	grep -Eq 'Machine:[[:space:]]*(Linux BPF|EM_BPF)' || {
	echo "$provider_object is not a BPF-target ELF" >&2
	exit 2
}
"$LLVM_READELF" --sections --wide "$provider_object" |
	grep -Fq " $provider_section " || {
	echo "$provider_object lacks $provider_section" >&2
	exit 2
}
"$LLVM_READELF" --sections --wide "$provider_object" |
	grep -Fq ' .maps ' || {
	echo "$provider_object lacks its private ARRAY map definition" >&2
	exit 2
}
	provider_relocs=$("$LLVM_READELF" --relocations "$provider_object" |
		awk -v map="$provider_map" '$0 ~ /R_BPF_64_64/ && $0 ~ map { count++ } END { print count + 0 }')
test "$provider_relocs" -eq 1 || {
	echo "$provider_object must contain exactly one relocation to $provider_map (found $provider_relocs)" >&2
	exit 2
}
	provider_program_relocs=$("$LLVM_READELF" --relocations "$provider_object" |
	awk -v section=".rel$provider_section" '
		/^Relocation section / { active = index($0, "\047" section "\047") != 0; next }
		active && /R_BPF_/ { count++ }
		END { print count + 0 }
	')
test "$provider_program_relocs" -eq 1 || {
	echo "$provider_object has unsupported program relocations (found $provider_program_relocs)" >&2
	exit 2
}
	provider_disasm=$("$LLVM_OBJDUMP" --no-show-raw-insn --section="$provider_section" -d "$provider_object")
	provider_section_size_hex=$("$LLVM_READELF" --sections --wide "$provider_object" |
	awk -v section="$provider_section" '$3 == section { print $7 }')
test -n "$provider_section_size_hex" || {
	echo "$provider_object has no measurable $provider_section section" >&2
	exit 2
}
	provider_section_size=$(printf '%d' "0x$provider_section_size_hex")
test $((provider_section_size % 8)) -eq 0 || {
	echo "$provider_object program section is not a whole number of BPF instructions" >&2
	exit 2
}
	provider_insns=$((provider_section_size / 8))
if test "$provider_insns" -le 0 || test "$provider_insns" -gt 4096; then
	echo "$provider_object has an invalid instruction count ($provider_insns)" >&2
	exit 2
fi
	provider_calls=$(printf '%s\n' "$provider_disasm" |
	awk '/^[[:space:]]*[0-9]+:.*call/ { count++ } END { print count + 0 }')
	provider_lookups=$(printf '%s\n' "$provider_disasm" |
	awk '/^[[:space:]]*[0-9]+:.*call[[:space:]]+0x1([[:space:]]|$)/ { count++ } END { print count + 0 }')
if test "$provider_calls" -ne 1 || test "$provider_lookups" -ne 1; then
	echo "$provider_object must have one map_lookup_elem call and no subprogram, kfunc, or other helper calls" >&2
	exit 2
fi
printf '%s\n' "audited $provider_object: target=bpf section=$provider_section instructions=$provider_insns relocations=$provider_relocs helper_calls=$provider_lookups"
}

audit_bounded_delay()
{
	fault_object=$1
	fault_section=$2
	expected_markers=$3
	fault_iterations=$4
	fault_verifier_reserve=$5
	fault_verifier_limit=1000000
	fault_bound=$(printf '0x%x' "$fault_iterations")
	fault_disasm=$("$LLVM_OBJDUMP" --no-show-raw-insn \
		--section="$fault_section" -d "$fault_object")

	fault_markers=$(printf '%s\n' "$fault_disasm" |
		awk '/xchg_64\(.* \+ 0x68,/ { count++ } END { print count + 0 }')
	test "$fault_markers" -eq "$expected_markers" || {
		echo "$fault_object has the wrong aligned forensic marker count" >&2
		exit 2
	}
	fault_loop_branches=$(printf '%s\n' "$fault_disasm" |
		awk -v bound="$fault_bound" '
			index($0, "!= " bound " goto -0x") { count++ }
			END { print count + 0 }
		')
	test "$fault_loop_branches" -eq 1 || {
		echo "$fault_object must retain one $fault_iterations-iteration delay back edge" >&2
		exit 2
	}
	fault_branch_pc=$(printf '%s\n' "$fault_disasm" |
		awk -v bound="$fault_bound" '
			index($0, "!= " bound " goto -0x") {
				sub(":", "", $1); print $1
			}
		')
	fault_back_offset=$(printf '%s\n' "$fault_disasm" |
		awk -v bound="$fault_bound" '
			index($0, "!= " bound " goto -0x") {
				sub("-", "", $7); print $7
			}
		')
	case "$fault_branch_pc:$fault_back_offset" in
		*[!0-9:xa-f]*|:*|*:) echo "$fault_object has an unparseable delay back edge" >&2; exit 2 ;;
	esac
	fault_loop_first=$((fault_branch_pc + 1 - fault_back_offset))
	fault_loop_slots=$((fault_branch_pc - fault_loop_first + 1))
	if ! test "$fault_loop_first" -gt 0 ||
	   ! test "$fault_loop_slots" -gt 0; then
		echo "$fault_object has an invalid delay-loop span" >&2
		exit 2
	fi
	fault_internal_branches=$(printf '%s\n' "$fault_disasm" |
		awk -v first="$fault_loop_first" -v last="$fault_branch_pc" '
			/^[[:space:]]*[0-9]+:/ {
				pc = $1 + 0
				if (pc >= first && pc <= last && ($0 ~ / goto /))
					count++
			}
			END { print count + 0 }
		')
	test "$fault_internal_branches" -eq 1 || {
		echo "$fault_object delay loop gained an input-dependent verifier branch" >&2
		exit 2
	}
	fault_divides=$(printf '%s\n' "$fault_disasm" |
		awk -v first="$fault_loop_first" -v last="$fault_branch_pc" '
			/^[[:space:]]*[0-9]+:/ {
				pc = $1 + 0
				if (pc >= first && pc <= last && $0 ~ /\/= /)
					count++
			}
			END { print count + 0 }
		')
	test "$fault_divides" -eq 1 || {
		echo "$fault_object delay loop must retain exactly one ALU64 division" >&2
		exit 2
	}
	fault_loop_processed=$((fault_iterations * fault_loop_slots))
	fault_verifier_estimate=$((fault_loop_processed + fault_verifier_reserve))
	test "$fault_verifier_estimate" -lt "$fault_verifier_limit" || {
		echo "$fault_object delay exceeds the conservative verifier budget ($fault_verifier_estimate >= $fault_verifier_limit)" >&2
		exit 2
	}
	printf '%s\n' "audited $fault_object delay: iterations=$fault_iterations loop_slots=$fault_loop_slots div64=$fault_divides verifier_estimate=$fault_verifier_estimate verifier_limit=$fault_verifier_limit reserve=$fault_verifier_reserve"
}

audit_file_provider "$OUT/file_v1.bpf.o" syscall/ebpfos_file_v1 ebpfos_file_v1_state
audit_file_provider "$OUT/file_v2.bpf.o" syscall/ebpfos_file_v2 ebpfos_file_v2_state
audit_file_provider "$OUT/file_v2_fault.bpf.o" syscall/ebpfos_file_v2_fault ebpfos_file_v2_fault_state
audit_file_provider "$OUT/file_split_v2.bpf.o" syscall/ebpfos_file_split_v2 ebpfos_file_split_v2_state
audit_bounded_delay "$OUT/file_v2_fault.bpf.o" \
	syscall/ebpfos_file_v2_fault 1 8192 700000
for variant in 1 2; do
	audit_file_provider "$OUT/executor_portal_test_provider_v$variant.bpf.o" \
		syscall/ebpfos_executor_portal_test_provider \
		ebpfos_executor_portal_test_state
	audit_bounded_delay "$OUT/executor_portal_test_provider_v$variant.bpf.o" \
		syscall/ebpfos_executor_portal_test_provider 0 40960 50000
done
if cmp -s "$OUT/executor_portal_test_provider_v1.bpf.o" \
	"$OUT/executor_portal_test_provider_v2.bpf.o"; then
	echo "portal provider implementations must be distinct BPF ELFs" >&2
	exit 2
fi
audit_file_provider "$OUT/file_lossy.bpf.o" syscall/ebpfos_file_lossy ebpfos_file_lossy_state
if cmp -s "$OUT/file_v1.bpf.o" "$OUT/file_lossy.bpf.o"; then
	echo "$OUT/file_lossy.bpf.o must differ from the faithful V1 provider" >&2
	exit 2
fi
lossy_export_xors=$("$LLVM_OBJDUMP" --no-show-raw-insn \
	--section=syscall/ebpfos_file_lossy -d "$OUT/file_lossy.bpf.o" |
	awk '/\^= 0x1$/ { count++ } END { print count + 0 }')
faithful_export_xors=$("$LLVM_OBJDUMP" --no-show-raw-insn \
	--section=syscall/ebpfos_file_v1 -d "$OUT/file_v1.bpf.o" |
	awk '/\^= 0x1$/ { count++ } END { print count + 0 }')
if test "$lossy_export_xors" -ne 1 || test "$faithful_export_xors" -ne 0; then
	echo "lossy provider must contain exactly one test-only xor-one mutation" >&2
	exit 2
fi
for object in "$OUT"/*.bpf.o; do
	test -s "$object"
	printf '%s\n' "$object"
done
