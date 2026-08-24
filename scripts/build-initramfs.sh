#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
ROOT=$(CDPATH='' cd -- "$(dirname -- "$0")/.." && pwd)
OUT=${1:-"$ROOT/.build/initramfs.cpio.gz"}
STAGE="$ROOT/.build/initramfs-root"
BPF_DIR=${EBPFOS_BPF_DIR:-"$ROOT/.build/bpf-native"}
LIBBPF=${EBPFOS_LIBBPF:-}
ADMISSION_PROFILE=${EBPFOS_ADMISSION_PROFILE:-}
TEST_SCOPE=${EBPFOS_TEST_SCOPE:-full}
case "$ADMISSION_PROFILE" in
	production|fault-test) ;;
	*)
		echo "EBPFOS_ADMISSION_PROFILE=production|fault-test is required" >&2
		exit 2
		;;
esac
case "$TEST_SCOPE" in
	full|bulk-proof-kunit|component-call-kunit|hardware-root-kunit|object-state-kunit|source-component-kunit|source-state-kunit) ;;
	*)
		echo "EBPFOS_TEST_SCOPE must name a supported focused or full scope" >&2
		exit 2
		;;
esac
ADMISSION_DIR="$ROOT/.build/admission/$ADMISSION_PROFILE"
ADMISSION_PACKAGE="$ADMISSION_DIR/package"
KOPERATION_OUT="$ROOT/.build/koperation-userspace"
VMLINUX=${EBPFOS_VMLINUX:-}
BPFTOOL=${EBPFOS_BPFTOOL:-"$ROOT/kernel/tools/bpf/bpftool/bpftool"}
KOP_DONOR_FLAGS=
BULK_PROOF_HEADER=${EBPFOS_BULK_PROOF_HEADER:-}
BULK_PROOF_FLAGS=
SOURCE_COMPONENT_PACKAGE=${EBPFOS_SOURCE_COMPONENT_PACKAGE:-}
SOURCE_COMPONENT_FLAGS=
FOCUSED_INIT_FLAGS=
SIGNED_STREAMING_FLAGS=
SIGNED_STREAMING_INCLUDES=
SIGNED_STREAMING_SOURCES=
BUSYBOX=${BUSYBOX:-}
if [ -z "$BUSYBOX" ]; then
	BUSYBOX=$(command -v busybox || true)
fi
if [ -z "$BUSYBOX" ] || [ ! -x "$BUSYBOX" ]; then
	echo "static BusyBox unavailable: set BUSYBOX to an executable static binary" >&2
	exit 2
fi
command -v readelf >/dev/null || {
	echo "readelf unavailable: cannot prove BusyBox is static" >&2
	exit 2
}
if readelf -l "$BUSYBOX" | grep -q 'Requesting program interpreter'; then
	echo "BusyBox must be static for the initramfs: $BUSYBOX" >&2
	exit 2
fi
BUSYBOX_SHA256=$(sha256sum "$BUSYBOX" | cut -d ' ' -f 1)
BUSYBOX_EXPECTED_SHA256=${BUSYBOX_EXPECTED_SHA256:-dbac288c29ba568459550a2da9e7ae0ded6b1fc728ee9fad3044c44e62d6ac14}
if [ "$BUSYBOX_SHA256" != "$BUSYBOX_EXPECTED_SHA256" ]; then
	echo "BusyBox provenance mismatch: got $BUSYBOX_SHA256 expected $BUSYBOX_EXPECTED_SHA256" >&2
	exit 2
fi
rm -rf "$STAGE"
rm -f -- "$OUT.admission-inventory" "$OUT.admission-inventory-ok"
mkdir -p "$STAGE/bin" "$STAGE/dev" "$STAGE/proc" "$STAGE/sys" "$STAGE/tmp" \
	"$STAGE/opt/components" "$STAGE/opt/components/mvp-root" "$(dirname "$OUT")"
mkdir -p "$KOPERATION_OUT"
python3 "$ROOT/kernel/scripts/ebpfos-koperation-gen.py" \
	--spec "$ROOT/kernel/kernel/ebpfos/koperation-operations.json" \
	--header "$KOPERATION_OUT/kernel-generated.h" \
	--assembly "$KOPERATION_OUT/kernel-generated.S" \
	--certificate "$KOPERATION_OUT/certificate.json" \
	--userspace-header "$KOPERATION_OUT/koperation-commitments.h"
if [ -n "$VMLINUX" ] && [ -f "$(dirname "$VMLINUX")/.config" ] &&
   grep -q '^CONFIG_EBPFOS_KUNIT_TEST=y$' "$(dirname "$VMLINUX")/.config"; then
	test -s "$VMLINUX"
	test -x "$BPFTOOL"
	KOP_DONOR_BTF=$("$BPFTOOL" btf dump file "$VMLINUX" format raw)
	KOP_DONOR_IDS=$(printf '%s\n' "$KOP_DONOR_BTF" |
		sed -n "s/^\[\([0-9][0-9]*\)\] FUNC 'bpf_ebpfos_kop_test_rol64'.*/\1/p")
	KOP_DONOR_COUNTER_IDS=$(printf '%s\n' "$KOP_DONOR_BTF" |
		sed -n "s/^\[\([0-9][0-9]*\)\] FUNC 'bpf_ebpfos_kop_test_emit_attempts'.*/\1/p")
	if [ "$(printf '%s\n' "$KOP_DONOR_IDS" | sed '/^$/d' | wc -l)" -ne 1 ]; then
		echo "cannot resolve unique test KOperation BTF id" >&2
		exit 2
	fi
	if [ "$(printf '%s\n' "$KOP_DONOR_COUNTER_IDS" | sed '/^$/d' | wc -l)" -ne 1 ]; then
		echo "cannot resolve unique test KOperation counter BTF id" >&2
		exit 2
	fi
	printf '%s\n' \
		'#ifndef EBPFOS_KOP_DONOR_TEST_GENERATED_H' \
		'#define EBPFOS_KOP_DONOR_TEST_GENERATED_H' \
		"#define EBPFOS_KOP_DONOR_ROL64_BTF_ID ${KOP_DONOR_IDS}U" \
		"#define EBPFOS_KOP_DONOR_EMIT_ATTEMPTS_BTF_ID ${KOP_DONOR_COUNTER_IDS}U" \
		'#endif' >"$KOPERATION_OUT/koperation-donor-test.generated.h"
	KOP_DONOR_FLAGS=-DEBPFOS_KOP_DONOR_TEST
fi
if [ -n "$BULK_PROOF_HEADER" ]; then
	case "$BULK_PROOF_HEADER" in /*) ;; *) BULK_PROOF_HEADER="$ROOT/$BULK_PROOF_HEADER" ;; esac
	if [ ! -f "$BULK_PROOF_HEADER" ] || [ -L "$BULK_PROOF_HEADER" ]; then
		echo "missing or unsafe generated bulk proof header: $BULK_PROOF_HEADER" >&2
		exit 2
	fi
	BULK_PROOF_FLAGS=-DEBPFOS_BULK_PROOF_TEST
fi
if [ "$TEST_SCOPE" = bulk-proof-kunit ]; then
	if [ -z "$BULK_PROOF_HEADER" ]; then
		echo "bulk-proof-kunit scope requires EBPFOS_BULK_PROOF_HEADER" >&2
		exit 2
	fi
	BULK_PROOF_FLAGS="$BULK_PROOF_FLAGS -DEBPFOS_BULK_PROOF_FOCUSED"
fi
if [ "$TEST_SCOPE" = source-component-kunit ]; then
	case "$SOURCE_COMPONENT_PACKAGE" in
		/*) ;;
		*) SOURCE_COMPONENT_PACKAGE="$ROOT/$SOURCE_COMPONENT_PACKAGE" ;;
	esac
	if [ ! -d "$SOURCE_COMPONENT_PACKAGE" ] || [ -L "$SOURCE_COMPONENT_PACKAGE" ] ||
	   [ ! -f "$SOURCE_COMPONENT_PACKAGE/source-component.bpf.o" ] ||
	   [ ! -f "$SOURCE_COMPONENT_PACKAGE/source-component.generated.h" ] ||
	   [ ! -f "$SOURCE_COMPONENT_PACKAGE/source-component.manifest.json" ] ||
	   [ ! -f "$SOURCE_COMPONENT_PACKAGE/contract.json" ]; then
		echo "source-component-kunit scope requires an exact generated package" >&2
		exit 2
	fi
	if find "$SOURCE_COMPONENT_PACKAGE" -type l -print -quit | grep -q .; then
		echo "source component package must not contain symlinks" >&2
		exit 2
	fi
	SOURCE_COMPONENT_FLAGS=-DEBPFOS_SOURCE_COMPONENT_FOCUSED
	if [ -f "$BPF_DIR/executor-root-package/executor-root.generated.h" ] &&
	   grep -q '^#define EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH 1$' \
	   "$BPF_DIR/executor-root-package/executor-root.generated.h"; then
		SOURCE_COMPONENT_FLAGS="$SOURCE_COMPONENT_FLAGS -DEBPFOS_SOURCE_GRAPH_FOCUSED"
	fi
fi
if [ "$TEST_SCOPE" = source-state-kunit ]; then
	if [ ! -f "$BPF_DIR/executor-root-package/executor-root.generated.h" ] ||
	   ! grep -q '^#define EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_STATE 1$' \
	   "$BPF_DIR/executor-root-package/executor-root.generated.h"; then
		echo "source-state-kunit scope requires an exact executor-root state bundle" >&2
		exit 2
	fi
	SOURCE_COMPONENT_FLAGS=-DEBPFOS_SOURCE_STATE_FOCUSED
fi
if [ "$TEST_SCOPE" = component-call-kunit ]; then
	FOCUSED_INIT_FLAGS=-DEBPFOS_COMPONENT_CALL_FOCUSED
fi
if [ "$TEST_SCOPE" = hardware-root-kunit ]; then
	FOCUSED_INIT_FLAGS=-DEBPFOS_HARDWARE_ROOT_FOCUSED
fi
if [ "$TEST_SCOPE" = object-state-kunit ]; then
	FOCUSED_INIT_FLAGS=-DEBPFOS_OBJECT_STATE_FOCUSED
fi
if [ "$ADMISSION_PROFILE" = fault-test ]; then
	if [ ! -d "$ADMISSION_PACKAGE" ] || [ -L "$ADMISSION_PACKAGE" ]; then
		echo "missing or unsafe fault-test admission package: $ADMISSION_PACKAGE" >&2
		exit 2
	fi
	if find "$ADMISSION_PACKAGE" -type l -print -quit | grep -q .; then
		echo "admission package must not contain symlinks" >&2
		exit 2
	fi
	if find "$ADMISSION_PACKAGE" \( -type d -name private -o -type f \( -iname '*.pem' -o -iname '*private*' -o -iname '*root-key*' \) \) -print -quit | grep -q .; then
		echo "private-key-shaped path refused in admission package" >&2
		exit 2
	fi
	if grep -R -a -l -- 'PRIVATE KEY' "$ADMISSION_PACKAGE" 2>/dev/null | grep -q .; then
		echo "private key material refused in admission package" >&2
		exit 2
	fi
	mkdir -p "$STAGE/opt/admission"
	cp -a "$ADMISSION_PACKAGE/." "$STAGE/opt/admission/"
	SIGNED_STREAMING_FLAGS="-DEBPFOS_SIGNED_FAULT_TEST -D__EXPORTED_HEADERS__"
	SIGNED_STREAMING_INCLUDES="-I$ROOT/kernel/include/uapi"
	SIGNED_STREAMING_SOURCES="$ROOT/cmd/ebpfos-package.c $ROOT/cmd/ebpfos-json.c $ROOT/cmd/ebpfos-sha256.c"
fi
${CC:-cc} -static -Os -s $SIGNED_STREAMING_FLAGS $BULK_PROOF_FLAGS \
	$SOURCE_COMPONENT_FLAGS $FOCUSED_INIT_FLAGS \
	"$ROOT/initramfs/init.c" -o "$STAGE/init"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L -I"$ROOT/kernel-module" "$ROOT/cmd/ebpfosctl.c" -o "$STAGE/bin/ebpfosctl"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L -I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-stateful-test.c" "$ROOT/cmd/ebpfos-elf.c" \
	-o "$STAGE/bin/ebpfos-stateful-test"
${CC:-cc} -static -Os -s "$ROOT/cmd/posix-cell-workload.c" \
	-o "$STAGE/bin/posix-cell-workload"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-file-smoke.c" -o "$STAGE/bin/ebpfos-file-smoke"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-provider-verifier-test.c" \
	-o "$STAGE/bin/ebpfos-provider-verifier-test"
${CC:-cc} -static -Os -s -Wall -Wextra -Werror $KOP_DONOR_FLAGS \
	-D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/cmd" -I"$KOPERATION_OUT" \
	-I"$ROOT/kernel/tools/include/uapi" -I"$ROOT/kernel/tools/include" \
	"$ROOT/cmd/ebpfos-koperation-test.c" "$ROOT/cmd/ebpfos-sha256.c" \
	-o "$STAGE/bin/ebpfos-koperation-test"
test -f "$BPF_DIR/mvp-root-transaction.bpf.o" || {
	echo "missing generated MVP root BPF object" >&2
	exit 2
}
test -f "$BPF_DIR/mvp-root-unlocked-mutant.bpf.o" || {
	echo "missing generated MVP root negative image" >&2
	exit 2
}
test -f "$BPF_DIR/mvp-root-package/mvp-root.generated.h" || {
	echo "missing generated MVP root package" >&2
	exit 2
}
if test -z "$LIBBPF" || test ! -f "$LIBBPF"; then
	echo "EBPFOS_LIBBPF must name the static libbpf archive" >&2
	exit 2
fi
${CC:-cc} -static -Os -s -pthread -Wall -Wextra -Werror \
	-I"$BPF_DIR/mvp-root-package" -I"$ROOT/kernel/tools/lib" \
	-I"$ROOT/kernel/tools/include" -I"$ROOT/kernel/tools/include/uapi" \
	"$ROOT/cmd/ebpfos-mvp-root-test.c" "$LIBBPF" \
	-lelf -lz -lzstd -ldl -o "$STAGE/bin/ebpfos-mvp-root-test"
if [ "$ADMISSION_PROFILE" = fault-test ]; then
	EXECUTOR_ROOT_PACKAGE="$BPF_DIR/executor-root-package"
	if [ ! -f "$EXECUTOR_ROOT_PACKAGE/executor-root.bpf.o" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/executor-root.generated.h" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/source.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/target.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/amplification.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/caller.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/caller-wrong-abi.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/caller-wrong-context.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/caller-wrong-schema.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/caller-wrong-contract.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/portal-v1.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/portal-v2.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/portal-v1-file.reader.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/portal-v1-file.writer.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/portal-v2-file.reader.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/portal-v2-file.writer.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/policy-g3.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/policy-g3-stale.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/rotation.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/rotation-file.reader.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/rotation-file.writer.p7s" ] ||
	   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/caller-rotation.p7s" ]; then
		echo "missing signed executor-root bundle" >&2
		exit 2
	fi
	for component_file in \
		component-provider-v1.bpf.o component-provider-v2.bpf.o \
		descriptors/component-provider-v1.descriptor.bin \
		descriptors/component-provider-v2.descriptor.bin \
		descriptors/component-successor-v1.descriptor.bin \
		descriptors/component-successor-v2.descriptor.bin \
		descriptors/component-publisher.descriptor.bin \
		descriptors/component-successor-publisher.descriptor.bin \
		descriptors/component-caller.descriptor.bin \
		signatures/component-provider-v1.p7s \
		signatures/component-provider-v2.p7s \
		signatures/component-successor-v1.p7s \
		signatures/component-successor-v2.p7s \
		signatures/component-publisher.p7s \
		signatures/component-successor-publisher.p7s \
		signatures/component-caller.p7s \
		maps/component-publisher.manifest.bin \
		maps/component-successor-publisher.manifest.bin \
		maps/component-caller.manifest.bin \
		hardware-root-component.bpf.o hardware-roots.json \
		koperation-operations.json \
		descriptors/hardware-root-publisher.descriptor.bin \
		descriptors/hardware-root-successor-publisher.descriptor.bin \
		descriptors/hardware-root-caller.descriptor.bin \
		signatures/hardware-root-publisher.p7s \
		signatures/hardware-root-successor-publisher.p7s \
		signatures/hardware-root-caller.p7s \
		maps/hardware-root-publisher.manifest.bin \
		maps/hardware-root-successor-publisher.manifest.bin \
		maps/hardware-root-caller.manifest.bin; do
		if [ ! -f "$EXECUTOR_ROOT_PACKAGE/$component_file" ]; then
			echo "missing signed component-call artifact: $component_file" >&2
			exit 2
		fi
	done
	if [ "$TEST_SCOPE" = source-component-kunit ]; then
		for source_file in \
			source-component.bpf.o source-component.generated.h \
			source-component.contract.json source-component.package.json \
			descriptors/source-component-provider.descriptor.bin \
			descriptors/source-component-successor.descriptor.bin \
			descriptors/source-component-publisher.descriptor.bin \
			descriptors/source-component-successor-publisher.descriptor.bin \
			descriptors/source-component-caller.descriptor.bin \
			signatures/source-component-provider.p7s \
			signatures/source-component-successor.p7s \
			signatures/source-component-publisher.p7s \
			signatures/source-component-successor-publisher.p7s \
			signatures/source-component-caller.p7s \
			maps/source-component-publisher.manifest.bin \
			maps/source-component-successor-publisher.manifest.bin \
			maps/source-component-caller.manifest.bin; do
			[ -f "$EXECUTOR_ROOT_PACKAGE/$source_file" ] || {
				echo "missing source component portal artifact: $source_file" >&2
				exit 2
			}
		done
		if grep -q '^#define EBPFOS_EXECUTOR_ROOT_HAS_SOURCE_GRAPH 1$' \
		   "$EXECUTOR_ROOT_PACKAGE/executor-root.generated.h"; then
			for source_file in \
				source-graph-provider.bpf.o source-graph-caller.bpf.o \
				source-graph.generated.h source-graph-provider.contract.json \
				source-graph-caller.contract.json source-graph.package.json \
				descriptors/source-graph-provider.descriptor.bin \
				descriptors/source-graph-successor.descriptor.bin \
				descriptors/source-graph-publisher.descriptor.bin \
				descriptors/source-graph-successor-publisher.descriptor.bin \
				descriptors/source-graph-caller.descriptor.bin \
				signatures/source-graph-provider.p7s \
				signatures/source-graph-successor.p7s \
				signatures/source-graph-publisher.p7s \
				signatures/source-graph-successor-publisher.p7s \
				signatures/source-graph-caller.p7s \
				maps/source-graph-publisher.manifest.bin \
				maps/source-graph-successor-publisher.manifest.bin \
				maps/source-graph-caller.manifest.bin; do
				[ -f "$EXECUTOR_ROOT_PACKAGE/$source_file" ] || {
					echo "missing source graph portal artifact: $source_file" >&2
					exit 2
				}
			done
		fi
	fi
	if [ "$TEST_SCOPE" = source-state-kunit ]; then
		for source_file in \
			source-state-provider.bpf.o source-state-caller.bpf.o \
			source-state.generated.h source-state-provider.contract.json \
			source-state-caller.contract.json source-state.package.json \
			descriptors/source-state-provider.descriptor.bin \
			descriptors/source-state-successor.descriptor.bin \
			descriptors/source-state-publisher.descriptor.bin \
			descriptors/source-state-successor-publisher.descriptor.bin \
			descriptors/source-state-caller.descriptor.bin \
			signatures/source-state-provider.p7s \
			signatures/source-state-successor.p7s \
			signatures/source-state-publisher.p7s \
			signatures/source-state-successor-publisher.p7s \
			signatures/source-state-caller.p7s \
			maps/source-state-arena.bin \
			maps/source-state-publisher.manifest.bin \
			maps/source-state-successor-publisher.manifest.bin \
			maps/source-state-caller.manifest.bin; do
			[ -f "$EXECUTOR_ROOT_PACKAGE/$source_file" ] || {
				echo "missing source state portal artifact: $source_file" >&2
				exit 2
			}
		done
	fi
	hardware_descriptors=0
	for descriptor in "$EXECUTOR_ROOT_PACKAGE"/descriptors/hardware-root-provider-*.descriptor.bin; do
		[ -f "$descriptor" ] || continue
		name=$(basename "$descriptor" .descriptor.bin)
		if [ ! -f "$EXECUTOR_ROOT_PACKAGE/descriptors/$name.signing-payload.bin" ] ||
		   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/$name.p7s" ] ||
		   [ ! -f "$EXECUTOR_ROOT_PACKAGE/descriptors/hardware-root-successor-provider-${name##*-}.descriptor.bin" ] ||
		   [ ! -f "$EXECUTOR_ROOT_PACKAGE/descriptors/hardware-root-successor-provider-${name##*-}.signing-payload.bin" ] ||
		   [ ! -f "$EXECUTOR_ROOT_PACKAGE/signatures/hardware-root-successor-provider-${name##*-}.p7s" ]; then
			echo "incomplete signed hardware role: $name" >&2
			exit 2
		fi
		hardware_descriptors=$((hardware_descriptors + 1))
	done
	[ "$hardware_descriptors" -gt 0 ] || {
		echo "signed hardware role set is empty" >&2
		exit 2
	}
	if find "$EXECUTOR_ROOT_PACKAGE" -type l -print -quit | grep -q . ||
	   grep -R -a -l -- 'PRIVATE KEY' "$EXECUTOR_ROOT_PACKAGE" 2>/dev/null |
		grep -q .; then
		echo "unsafe executor-root bundle" >&2
		exit 2
	fi
	${CC:-cc} -static -Os -s -pthread -Wall -Wextra -Werror \
		-D__EXPORTED_HEADERS__ -I"$ROOT/cmd" \
		-I"$EXECUTOR_ROOT_PACKAGE" -I"$ROOT/kernel/include/uapi" \
		-I"$ROOT/kernel/tools/lib" -I"$ROOT/kernel/tools/include" \
		-I"$ROOT/kernel/tools/include/uapi" \
		"$ROOT/cmd/ebpfos-executor-root-test.c" \
		"$ROOT/cmd/ebpfos-elf.c" "$ROOT/cmd/ebpfos-package.c" \
		"$ROOT/cmd/ebpfos-json.c" "$ROOT/cmd/ebpfos-sha256.c" \
		"$LIBBPF" -lelf -lz -lzstd -ldl \
		-o "$STAGE/bin/ebpfos-executor-root-test"
	mkdir -p "$STAGE/opt/executor-root"
	cp -a "$EXECUTOR_ROOT_PACKAGE/." "$STAGE/opt/executor-root/"
fi
if [ -n "$BULK_PROOF_HEADER" ]; then
	${CC:-cc} -static -Os -s -Wall -Wextra -Werror \
		-D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
		-I"$ROOT/cmd" -I"$(dirname "$BULK_PROOF_HEADER")" \
		"$ROOT/cmd/ebpfos-bulk-proof-test.c" "$ROOT/cmd/ebpfos-sha256.c" \
		-o "$STAGE/bin/ebpfos-bulk-proof-test"
fi
if [ "$TEST_SCOPE" = source-component-kunit ]; then
	${CC:-cc} -static -Os -s -Wall -Wextra -Werror \
		-D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
		-I"$ROOT/cmd" -I"$SOURCE_COMPONENT_PACKAGE" \
		-I"$ROOT/kernel/tools/lib" -I"$ROOT/kernel/tools/include" \
		-I"$ROOT/kernel/tools/include/uapi" \
		"$ROOT/cmd/ebpfos-source-component-test.c" \
		"$ROOT/cmd/ebpfos-sha256.c" "$ROOT/cmd/ebpfos-elf.c" "$LIBBPF" \
		-lelf -lz -lzstd -ldl -o "$STAGE/bin/ebpfos-source-component-test"
	mkdir -p "$STAGE/opt/source-components/linux-lib-bcd"
	cp -a "$SOURCE_COMPONENT_PACKAGE/." \
		"$STAGE/opt/source-components/linux-lib-bcd/"
fi
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-file-migration-test.c" "$ROOT/cmd/ebpfos-elf.c" \
	-o "$STAGE/bin/ebpfos-file-migration-test"
${CC:-cc} -static -Os -s -Wall -Wextra -Werror \
	-D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L $SIGNED_STREAMING_FLAGS \
	-I"$ROOT/kernel-module" $SIGNED_STREAMING_INCLUDES \
	"-DEBPFOS_BUSYBOX_SHA256=\"$BUSYBOX_SHA256\"" \
	"$ROOT/cmd/ebpfos-file-streaming-test.c" "$ROOT/cmd/ebpfos-elf.c" \
	$SIGNED_STREAMING_SOURCES \
	-o "$STAGE/bin/ebpfos-file-streaming-test"
${CC:-cc} -static -Os -s -D_GNU_SOURCE -D_POSIX_C_SOURCE=200809L \
	-I"$ROOT/kernel-module" \
	"$ROOT/cmd/ebpfos-file-refinement-test.c" "$ROOT/cmd/ebpfos-elf.c" \
	-o "$STAGE/bin/ebpfos-file-refinement-test"
cp "$BUSYBOX" "$STAGE/bin/busybox"
printf 'stock BusyBox: path=%s sha256=%s\n' "$BUSYBOX" "$BUSYBOX_SHA256"
for name in cell_v1 cell_v2 cell_fault file_v1 file_v2 file_v2_fault file_split_v2 file_lossy mvp-root-transaction mvp-root-unlocked-mutant; do test -f "$BPF_DIR/$name.bpf.o" || { echo "missing native BPF object: $BPF_DIR/$name.bpf.o" >&2; exit 2; }; cp "$BPF_DIR/$name.bpf.o" "$STAGE/opt/components/"; done
cp "$BPF_DIR/mvp-root-package/"* "$STAGE/opt/components/mvp-root/"
( cd "$STAGE"; find . -print0 | sort -z | cpio --null -o --format=newc 2>/dev/null | gzip -9n ) > "$OUT"
if [ "$ADMISSION_PROFILE" = fault-test ]; then
	( cd "$STAGE"; find opt/admission -type f -print | LC_ALL=C sort ) \
		>"$OUT.admission-inventory"
	printf 'profile=fault-test private_paths=0 private_key_markers=0\n' \
		>"$OUT.admission-inventory-ok"
fi
printf '%s\n' "$OUT"
