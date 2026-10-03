#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?kernel image required}")
object=$(realpath "${2:?compiled object required}")
out=$(realpath -m "${3:?result directory required}")
mode=${4:-full}
mkdir -p "$out"
work=$(mktemp -d /tmp/r-function-route.XXXXXX)
trap 'rm -rf "$work"' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt"
cc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	-I"$root/kernel/tools/lib" -I"$root/kernel/include/uapi" \
	-o "$work/root/bin/runner" "$root/tests/component-function-route/runner.c" \
	-l:libbpf.so.1 -lelf -lz
cc -O2 -static -Wall -Wextra -Werror \
	"$root/tests/component-call-execution/guest-debug-exit.c" \
	-o "$work/root/bin/guest-debug-exit"
cp /usr/bin/busybox "$work/root/bin/busybox"
ln -s busybox "$work/root/bin/sh"
cp "$object" "$work/root/opt/function.o"
printf 'hello from the initramfs\n' > "$work/root/hello"
ldd "$work/root/bin/runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
	mkdir -p "$work/root$(dirname "$lib")"
	cp -L "$lib" "$work/root$lib"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/runner "$1"
status=$?
/bin/guest-debug-exit "$status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
mknod "$work/root/dev/console" c 5 1
mknod "$work/root/dev/null" c 1 3
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc 2>/dev/null) |
	gzip -1 > "$work/initramfs.gz"
sha256sum "$image" > "$out/kernel-image.sha256"
qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 3072M \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$image" -initrd "$work/initramfs.gz" \
	-append "console=ttyS0 panic=-1 init=/init $mode" \
	-nographic -no-reboot > "$out/console.log" 2>&1 &
guest=$!
if [ "$mode" = admit-only ]; then
	marker='EBPFOS_ISA_DEBUG_EXIT status=0'
else
	marker=FUNCTION_ROUTE_PASS
fi
for second in $(seq 1 180); do
	if grep -Fq "$marker" "$out/console.log"; then
		printf 'marker=%s second=%s\n' "$marker" "$second" > "$out/guest-result.txt"
		kill "$guest" 2>/dev/null || true
		wait "$guest" 2>/dev/null || true
		printf 'host stopped halted guest after result marker\n' > "$out/qemu-exit-code.txt"
		printf 'FUNCTION_ROUTE_KVM_PASS image=%s console=%s\n' "$image" "$out/console.log"
		exit 0
	fi
	if grep -Fq 'FUNCTION_ROUTE_FAIL' "$out/console.log" || ! kill -0 "$guest" 2>/dev/null; then
		break
	fi
	sleep 1
done
kill "$guest" 2>/dev/null || true
wait "$guest" 2>/dev/null || true
tail -80 "$out/console.log"
exit 1
