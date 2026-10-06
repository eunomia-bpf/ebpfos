#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?route kernel image required}")
objects=$(realpath "${2:?real-argument object directory required}")
out=$(realpath -m "${3:?raw result directory required}")
mkdir -p "$out"
libbpf=${COMPOSED_LIBBPF_STATIC:-"$root/.build/libbpf-syscall-probe/build/libbpf.a"}
if [ ! -f "$libbpf" ]; then
	[ -z "${COMPOSED_LIBBPF_STATIC:-}" ] || {
		echo "missing composed libbpf archive: $libbpf" >&2
		exit 1
	}
	sh "$root/tools/componentizer/whole_kernel/build-libbpf-syscall-probe.sh" \
		"$root/.build/libbpf-syscall-probe" > "$out/libbpf-build.log" 2>&1
fi
libbpf=$(realpath "$libbpf")
work=$(mktemp -d /tmp/m2-composed.XXXXXX)
trap 'python3 -c "import shutil,sys; shutil.rmtree(sys.argv[1], ignore_errors=True)" "$work"' EXIT HUP INT TERM
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/opt" "$work/root/proc" "$work/root/sys/kernel/tracing"
command_define=''
if [ -n "${COMPOSED_COMMAND:-}" ]; then
	command_define="-DCOMPOSED_COMMAND=\"$COMPOSED_COMMAND\""
fi
cc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
	${command_define:+"$command_define"} \
	-I"$root/kernel/tools/lib" -I"$root/kernel/include/uapi" \
	-o "$work/root/bin/runner" "$root/experiments/m2-busybox-set/composed-runner.c" \
	"$libbpf" -lelf -lz -lzstd
cp /usr/bin/busybox "$work/root/bin/busybox"
ln -s busybox "$work/root/bin/sh"
for object in "$objects"/*.o; do
	[ -f "$object" ] || { echo 'no provider objects' >&2; exit 1; }
	name=$(basename "$object" .o)
	cp "$object" "$work/root/opt/$name.o"
	printf '%s\n' "$name" >> "$work/root/opt/providers.txt"
done
printf 'hello from the initramfs\n' > "$work/root/hello"
ldd "$work/root/bin/runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
	mkdir -p "$work/root$(dirname "$lib")"
	cp -L "$lib" "$work/root$lib"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing
/bin/runner
status=$?
echo "COMPOSED_GUEST_EXIT $status"
/bin/busybox poweroff -f
INIT
chmod +x "$work/root/init"
mknod "$work/root/dev/console" c 5 1
mknod "$work/root/dev/null" c 1 3
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc 2>/dev/null) |
	gzip -1 > "$work/initramfs.gz"
sha256sum "$image" > "$out/kernel-image.sha256"
sha256sum "$libbpf" > "$out/libbpf.sha256"
mkdir -p /workspaces/.agent-state/locks
exec 9>/workspaces/.agent-state/locks/kvm.lock
flock 9
qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2G \
	-device isa-debug-exit,iobase=0xf4,iosize=0x01 \
	-kernel "$image" -initrd "$work/initramfs.gz" \
	-append "console=ttyS0 panic=-1 init=/init ${COMPOSED_KERNEL_ARGS:-}" \
	-nographic -no-reboot > "$out/console.log" 2>&1 &
guest=$!
for second in $(seq 1 300); do
	# Kernel printk can split the runner's DONE line on the serial console.
	# Its zero exit status also means every composed/output check passed.
	if grep -Eq 'COMPOSED_DONE|COMPOSED_GUEST_EXIT 0[[:space:]]*$' "$out/console.log"; then
		printf 'done_second=%s\n' "$second" > "$out/guest-result.txt"
		kill "$guest" 2>/dev/null || true
		wait "$guest" 2>/dev/null || true
		exit 0
	fi
	if grep -Eq 'COMPOSED_FAIL|COMPOSED_GUEST_EXIT [1-9]|Kernel panic|BUG: unable to handle page fault' "$out/console.log" ||
	   ! kill -0 "$guest" 2>/dev/null; then
		break
	fi
	sleep 1
done
kill "$guest" 2>/dev/null || true
wait "$guest" 2>/dev/null || true
tail -80 "$out/console.log"
exit 1
