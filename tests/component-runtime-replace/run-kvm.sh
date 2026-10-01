#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
kernel_out=${1:?kernel output directory required}
result=${2:?result directory required}
mkdir -p "$result"
work=$(mktemp -d "$result/work.XXXXXX")
bpftool="$root/kernel/tools/bpf/bpftool/bpftool"
mkdir -p "$work/a" "$work/b" "$work/root/bin" "$work/root/dev" \
	"$work/root/opt/component-replace/a" "$work/root/opt/component-replace/b"
for handle in a b; do
	case "$handle" in
		a) object=0x43414c4c54455354 ;;
		b) object=0x43414c4c54455355 ;;
	esac
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-DCOMPONENT_OBJECT="$object" -DCOMPONENT_CALL_EDGES=1 \
		-Wall -Wextra -Werror \
		-c "$root/tests/component-call-execution/caller.bpf.c" \
		-o "$work/$handle/caller.bpf.o"
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-DCOMPONENT_OBJECT="$object" \
		-DCOMPONENT_ROLE=0x43414c4c524f4c44ULL \
		-Wall -Wextra -Werror \
		-c "$root/tests/component-call-execution/caller.bpf.c" \
		-o "$work/$handle/caller-invalid.bpf.o"
	for name in provider provider-noop publisher; do
		clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
			-Wall -Wextra -Werror \
			-c "$root/tests/component-call-execution/$name.bpf.c" \
			-o "$work/$handle/$name.bpf.o"
	done
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 \
		-Wall -Wextra -Werror \
		-c "$root/tests/component-runtime-replace/import-state.bpf.c" \
		-o "$work/$handle/import-state.bpf.o"
done
btf=$($bpftool btf dump file "$kernel_out/vmlinux" format raw)
call_id=$(printf '%s\n' "$btf" | awk '$2=="FUNC"&&$3=="\047bpf_ebpfos_executor_root_call\047"{gsub(/[][]/,"",$1);print $1}')
publish_id=$(printf '%s\n' "$btf" | awk '$2=="FUNC"&&$3=="\047bpf_ebpfos_executor_root_publish\047"{gsub(/[][]/,"",$1);print $1}')
test -n "$call_id" && test -n "$publish_id"
python3 "$root/tests/component-call-execution/package.py" \
	--objects "$work/a" --output "$work/package-a" \
	--object-id 0x43414c4c54455354 \
	--call-btf-id "$call_id" --publish-btf-id "$publish_id"
python3 "$root/tests/component-call-execution/package.py" \
	--objects "$work/b" --output "$work/package-b" \
	--object-id 0x43414c4c54455355 \
	--call-btf-id "$call_id" --publish-btf-id "$publish_id"
cc -std=gnu11 -O2 -static -Wall -Wextra -Werror -pthread \
	-D__EXPORTED_HEADERS__ -DCALL_BTF_ID="$call_id" \
	-DPUBLISH_BTF_ID="$publish_id" -I"$root/cmd" \
	-I"$root/kernel/include/uapi" \
	"$root/tests/component-runtime-replace/runner.c" \
	"$root/cmd/ebpfos-elf.c" "$root/cmd/ebpfos-sha256.c" \
	-o "$work/root/bin/runner"
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cp /bin/busybox "$work/root/bin/busybox"
cp "$work/a"/*.bpf.o "$work/package-a"/* \
	"$work/root/opt/component-replace/a/"
cp "$work/b"/*.bpf.o "$work/package-b"/* \
	"$work/root/opt/component-replace/b/"
cat >"$work/root/init" <<'EOF'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/runner
status=$?
sync
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
EOF
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) \
	| gzip -9 >"$work/initramfs.gz"
set +e
timeout 120 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
	>"$result/console.log" 2>&1
qemu_status=$?
set -e
if ! grep -Fq 'COMPONENT_REPLACE_PASS handles=2' "$result/console.log" ||
	[ "$qemu_status" -ne 1 ]; then
	tail -60 "$result/console.log"
	printf 'COMPONENT_REPLACE_KVM_FAIL qemu_status=%s\n' "$qemu_status"
	exit 1
fi
printf 'COMPONENT_REPLACE_KVM_PASS console=%s\n' "$result/console.log"
