#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output with BTF required}
cert=${2:?admission certificate required}
key=${3:?admission key required}
mode=${4:-}
work=$(mktemp -d "${TMPDIR:-/tmp}/ebpfos-real-call.XXXXXX")
trap '[ ! -e "$work" ] || find "$work" -depth -delete' EXIT HUP INT TERM
bpftool="$root/kernel/tools/bpf/bpftool/bpftool"
# The guest returns through the isa-debug-exit port, whose userspace claim
# needs both the port device and I/O-port privilege in the booted kernel.
# Without them the run can only stall to its timeout and then fail on the
# absent channel, so refuse it before spending a boot.
for required in CONFIG_X86_IOPL_IOPERM=y CONFIG_DEVPORT=y; do
	grep -qx "$required" "$kernel_out/.config" || {
		echo "component call kernel lost $required" >&2
		exit 2
	}
done
for name in provider provider-noop caller publisher; do
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -Wall -Wextra -Werror \
		-c "$root/tests/component-call-execution/$name.bpf.c" -o "$work/$name.bpf.o"
done
if [ "$mode" = nontail ] || [ "$mode" = canonical-nsecs ]; then
	if [ "$mode" = canonical-nsecs ]; then
		canonical_ir=${5:?resolved canonical successor LLVM required}
		test -s "$canonical_ir"
		canonical_manifest=$(dirname -- "$canonical_ir")/successor-load-image.manifest.json
		expected_ir_sha=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["artifacts"]["successor.resolved.ll"]["sha256"])' "$canonical_manifest")
		test "$expected_ir_sha" = "sha256:$(sha256sum "$canonical_ir" | cut -d' ' -f1)"
		printf 'COMPONENT_CANONICAL_NSECS_SOURCE_PASS resolved_llvm=%s\n' "$expected_ir_sha"
		llvm-extract-18 --func=nsecs_to_jiffies64 -S "$canonical_ir" \
			-o "$work/canonical-nsecs.ll"
		opt-18 --strip-debug --strip-named-metadata -S "$work/canonical-nsecs.ll" \
			-o "$work/canonical-nsecs-stripped.ll"
		clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
			-DEBPFOS_NONTAIL_CONTINUATION -DEBPFOS_CANONICAL_NSECS \
			-S -emit-llvm "$root/tests/component-call-execution/provider.bpf.c" \
			-o "$work/provider-wrapper.ll"
		llvm-link-18 -S "$work/provider-wrapper.ll" \
			"$work/canonical-nsecs-stripped.ll" -o "$work/provider-linked.ll"
		opt-18 --force-attribute=nsecs_to_jiffies64:alwaysinline \
			-passes='forceattrs,always-inline' -S "$work/provider-linked.ll" \
			-o "$work/provider-inlined.ll"
		clang -target bpf -O2 -g -c "$work/provider-inlined.ll" \
			-o "$work/provider.bpf.o"
	else
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -DEBPFOS_NONTAIL_CONTINUATION \
		-Wall -Wextra -Werror -c "$root/tests/component-call-execution/provider.bpf.c" \
		-o "$work/provider.bpf.o"
	fi
	PYTHONPATH="$root/tools/component-gen" python3 \
		"$root/tests/component-call-execution/emit-nontail-caller.py" \
		--root "$root" --output "$work/caller.bpf.o"
	PYTHONPATH="$root/tools/component-gen" python3 \
		"$root/tests/component-call-execution/emit-nontail-caller.py" \
		--root "$root" --role 0x43414c4c524f4c44 \
		--output "$work/caller-invalid.bpf.o"
fi
if [ "$mode" != nontail ] && [ "$mode" != canonical-nsecs ]; then
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-DCOMPONENT_ROLE=0x43414c4c524f4c44ULL -Wall -Wextra -Werror \
		-c "$root/tests/component-call-execution/caller.bpf.c" \
		-o "$work/caller-invalid.bpf.o"
fi
btf=$($bpftool btf dump file "$kernel_out/vmlinux" format raw)
call_id=$(printf '%s\n' "$btf" | awk '$2=="FUNC"&&$3=="\047bpf_ebpfos_executor_root_call\047"{gsub(/[][]/,"",$1);print $1}')
publish_id=$(printf '%s\n' "$btf" | awk '$2=="FUNC"&&$3=="\047bpf_ebpfos_executor_root_publish\047"{gsub(/[][]/,"",$1);print $1}')
python3 "$root/tests/component-call-execution/package.py" --objects "$work" \
	--output "$work/package" --cert "$cert" --key "$key" \
	--call-btf-id "$call_id" --publish-btf-id "$publish_id"
cc -O2 -static -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-DCOMPONENT_CALL_BTF_ID="$call_id" -DCOMPONENT_PUBLISH_BTF_ID="$publish_id" \
	$(test "$mode" != nontail && test "$mode" != canonical-nsecs || printf '%s' '-DEBPFOS_NONTAIL_CONTINUATION') \
	$(test "$mode" != canonical-nsecs || printf '%s' '-DEBPFOS_CANONICAL_NSECS') \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-call-execution/runner.c" "$root/cmd/ebpfos-elf.c" \
	"$root/cmd/ebpfos-sha256.c" -o "$work/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/guest-debug-exit"
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/component-call"
cp /bin/busybox "$work/root/bin/"; cp "$work/runner" "$work/root/bin/runner"
cp "$work/guest-debug-exit" "$work/root/bin/guest-debug-exit"
cp "$root/tests/component-call-execution/init.sh" "$work/root/init"; chmod +x "$work/root/init"
cp "$work"/*.bpf.o "$work/root/opt/component-call/"; cp "$work/package"/* "$work/root/opt/component-call/"
printf '%s' "$mode" >"$work/root/opt/component-call/mode"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -9 >"$work/initramfs.gz"
set +e
exit_device='-device isa-debug-exit,iobase=0xf4,iosize=0x01'
qemu_timeout=90
if [ "$mode" = no-exit-channel ]; then
	exit_device=
	qemu_timeout=10
fi
# exit_device is either the fixed isa-debug-exit tuple or empty for the
# fail-closed real-KVM negative test.
# shellcheck disable=SC2086
timeout "$qemu_timeout" qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	$exit_device \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$work/console.log" 2>&1
qemu_status=$?
set -e
cat "$work/console.log"
case "$mode" in
	noop) workload_token=COMPONENT_CALL_NOOP_REJECTED_PASS ;;
	nontail) workload_token=COMPONENT_NONTAIL_CONTINUATION_PASS ;;
	canonical-nsecs) workload_token=COMPONENT_CANONICAL_NSECS_CALL_PASS ;;
	*) workload_token=COMPONENT_CALL_EXECUTION_PASS ;;
esac
if ! grep -Fq "$workload_token" "$work/console.log"; then
	echo "COMPONENT_CALL_EXECUTION_EXIT_FAIL workload_token=absent" >&2
	exit 1
fi
if [ $((qemu_status & 1)) -ne 1 ]; then
	echo "COMPONENT_CALL_EXECUTION_EXIT_FAIL channel=absent qemu_status=$qemu_status" >&2
	exit 1
fi
guest_status=$(((qemu_status - 1) / 2))
if [ "$guest_status" -ne 0 ]; then
	echo "COMPONENT_CALL_EXECUTION_EXIT_FAIL guest_status=$guest_status qemu_status=$qemu_status" >&2
	exit 1
fi
printf 'COMPONENT_CALL_EXECUTION_EXIT_PASS guest_status=0 qemu_status=%s\n' \
	"$qemu_status"
