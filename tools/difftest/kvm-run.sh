#!/bin/sh
# SPDX-License-Identifier: MIT
# kvm-run.sh [seed] [nops]
#
# Run the same differential test inside a real KVM guest. This is the p=
# backend for lane C/Z, where the component under test only runs in a
# verifier-loaded BPF context: the guest replays the trace through the
# in-guest adapters and the host log is diffed against the guest log.
#
# Env:
#   DIFTTEST_KERNEL         bzImage (default: .build/kernel-K-substrate)
#   DIFTTEST_COMPONENT_OBJ  guest-side object providing difftest_component_adapter()
#   DIFTTEST_GUEST_STATIC   set 1 to build guest binaries with -static
#   DIFTTEST_OUT            output dir
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "$here/../.." && pwd)
seed=${1:-1}
nops=${2:-400}
out=${DIFTTEST_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/difftest-kvm.XXXXXX")}
kernel=${DIFTTEST_KERNEL:-$root/.build/kernel-K-substrate/arch/x86/boot/bzImage}
cc=${CC:-cc}
mkdir -p "$out"

test -s "$kernel" || { echo "missing kernel image: $kernel" >&2; exit 2; }
test -x /bin/busybox || { echo "missing /bin/busybox" >&2; exit 2; }

build() {
	# shellcheck disable=SC2086
	$cc -std=c11 -O2 -Wall -Wextra -Werror ${DIFTTEST_GUEST_STATIC:+-static} \
		-o "$1" $2
}
build "$out/difftest-trace" "$here/trace.c"
# shellcheck disable=SC2086
$cc -std=c11 -O2 -Wall -Wextra -Werror ${DIFTTEST_GUEST_STATIC:+-static} \
	-o "$out/difftest-replay" "$here/replay.c" "$here/linux_adapter.c" \
	"$here/buggy_adapter.c" ${DIFTTEST_COMPONENT_OBJ:-}

# Host reference log (identical semantics + same libc family as the guest).
"$out/difftest-trace" "$seed" "$nops" > "$out/trace.txt"
"$out/difftest-replay" --adapter linux < "$out/trace.txt" > "$out/linux-host.log"

mkdir -p "$out/root/bin" "$out/root/dev" "$out/root/proc" "$out/root/tmp"
cp "$out/difftest-trace" "$out/difftest-replay" "$out/root/bin/"
cp /bin/busybox "$out/root/bin/busybox"
cp "$out/trace.txt" "$out/root/bin/trace.txt"
cp "$out/linux-host.log" "$out/root/bin/linux-host.log"
cat > "$out/root/init" <<'EOF'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox dmesg -n 1 2>/dev/null || true
/bin/difftest-replay --adapter linux --compare-other /bin/linux-host.log \
	< /bin/trace.txt
echo "GUEST_LINUX_RC=$?"
/bin/difftest-replay --adapter linux < /bin/trace.txt > /bin/guest-linux.log
sync
/bin/busybox poweroff -f
EOF
chmod +x "$out/root/init"
(cd "$out/root" && find . -print0 | cpio --null -o --format=newc 2>/dev/null) \
	| gzip -9 > "$out/initramfs.gz"

set +e
timeout 90 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
	-kernel "$kernel" -initrd "$out/initramfs.gz" \
	-append 'console=ttyS0 panic=-1' -nographic -no-reboot \
	>"$out/console.log" 2>&1
qemu_status=$?
set -e
grep -o 'GUEST_LINUX_RC=[0-9]*' "$out/console.log" || true
if grep -q 'GUEST_LINUX_RC=0' "$out/console.log"; then
	printf 'DIFTTEST_KVM_PASS linux(host) vs linux(guest): 0 divergences seed=%s qemu=%s out=%s\n' \
		"$seed" "$qemu_status" "$out"
	exit 0
fi
printf 'DIFTTEST_KVM_FAIL seed=%s qemu=%s out=%s\n' "$seed" "$qemu_status" "$out"
tail -25 "$out/console.log"
exit 1
