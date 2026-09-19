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
for name in provider provider-noop caller publisher; do
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -Wall -Wextra -Werror \
		-c "$root/tests/component-call-execution/$name.bpf.c" -o "$work/$name.bpf.o"
done
if [ "$mode" = nontail ]; then
	clang -target bpf -O2 -g -D__TARGET_ARCH_x86 -DEBPFOS_NONTAIL_CONTINUATION \
		-Wall -Wextra -Werror -c "$root/tests/component-call-execution/provider.bpf.c" \
		-o "$work/provider.bpf.o"
	PYTHONPATH="$root/tools/component-gen" python3 \
		"$root/tests/component-call-execution/emit-nontail-caller.py" \
		--root "$root" --output "$work/caller.bpf.o"
	PYTHONPATH="$root/tools/component-gen" python3 \
		"$root/tests/component-call-execution/emit-nontail-caller.py" \
		--root "$root" --role 0x43414c4c524f4c44 \
		--output "$work/caller-invalid.bpf.o"
fi
if [ "$mode" != nontail ]; then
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
	$(test "$mode" != nontail || printf '%s' '-DEBPFOS_NONTAIL_CONTINUATION') \
	-I"$root/cmd" -I"$root/kernel/include/uapi" \
	"$root/tests/component-call-execution/runner.c" "$root/cmd/ebpfos-elf.c" \
	"$root/cmd/ebpfos-sha256.c" -o "$work/runner"
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt/component-call"
cp /bin/busybox "$work/root/bin/"; cp "$work/runner" "$work/root/bin/runner"
cp "$root/tests/component-call-execution/init.sh" "$work/root/init"; chmod +x "$work/root/init"
cp "$work"/*.bpf.o "$work/root/opt/component-call/"; cp "$work/package"/* "$work/root/opt/component-call/"
printf '%s' "$mode" >"$work/root/opt/component-call/mode"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc) | gzip -9 >"$work/initramfs.gz"
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-kernel "$kernel_out/arch/x86/boot/bzImage" -initrd "$work/initramfs.gz" \
	-append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot
