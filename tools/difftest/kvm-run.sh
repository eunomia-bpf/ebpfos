#!/bin/sh
# SPDX-License-Identifier: MIT
# kvm-run.sh [kind] [seed] [nops]
#
# Run the same differential test inside a real KVM guest. This is the
# backend for lanes Z (eventfd) and M1 (brd): the guest replays the trace
# through the in-guest adapters and the host log is diffed against the guest
# log. Execution claims require these real KVM runs.
#
# kind is pipe (default), eventfd, block, char, net or veth (net with a
# private veth pair).
#
# Env:
#   DIFTTEST_KIND           trace kind when the positional kind is omitted
#   DIFTTEST_KERNEL         bzImage (default: .build/kernel-K-substrate)
#   DIFTTEST_BRD_KO         brd.ko to load for kind=block
#                           (default: .build/kernel-x86_64/drivers/block/brd.ko)
#   DIFTTEST_COMPONENT_OBJ  guest-side object providing
#                           difftest_component_<kind>_adapter()
#   DIFTTEST_GUEST_ADAPTER  adapter the guest replays (default linux); any
#                           non-linux value makes this a component diff
#   DIFTTEST_COMPONENT_SRC  extra source(s) linked into the guest replay
#   DIFTTEST_COMPONENT_CFLAGS / DIFTTEST_COMPONENT_LDFLAGS
#   DIFTTEST_GUEST_FILES    space-separated "host:root" files copied into
#                           the guest image
#   DIFTTEST_INIT_PRE       shell lines run before the guest replay
#   DIFTTEST_GUEST_STATIC   set 1 to build guest binaries with -static
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
root=$(CDPATH='' cd -- "$here/../.." && pwd)
kind=${1:-${DIFTTEST_KIND:-pipe}}
seed=${2:-7}
nops=${3:-400}
adapter=${DIFTTEST_GUEST_ADAPTER:-linux}
out=${DIFTTEST_OUT:-$(mktemp -d "${TMPDIR:-/tmp}/difftest-kvm.XXXXXX")}
kernel=${DIFTTEST_KERNEL:-$root/.build/kernel-K-substrate/arch/x86/boot/bzImage}
brdko=${DIFTTEST_BRD_KO:-$root/.build/kernel-x86_64/drivers/block/brd.ko}
cc=${CC:-cc}
mkdir -p "$out"
rkind=$kind
[ "$kind" = veth ] && rkind=net

test -s "$kernel" || { echo "missing kernel image: $kernel" >&2; exit 2; }
test -x /bin/busybox || { echo "missing /bin/busybox" >&2; exit 2; }
if [ "$kind" = block ]; then
	test -s "$brdko" || { echo "missing brd.ko: $brdko" >&2; exit 2; }
fi

build() {
	# shellcheck disable=SC2086
	$cc -std=c11 -O2 -Wall -Wextra -Werror ${DIFTTEST_GUEST_STATIC:+-static} \
		-o "$1" $2
}
build "$out/difftest-trace" "$here/trace.c"
# shellcheck disable=SC2086
$cc ${DIFTTEST_COMPONENT_STD:--std=c11} -O2 -Wall -Wextra -Werror \
	${DIFTTEST_GUEST_STATIC:+-static} \
	${DIFTTEST_COMPONENT_CFLAGS:-} \
	-o "$out/difftest-replay" "$here/replay.c" "$here/common.c" \
	"$here/linux_adapter.c" "$here/buggy_adapter.c" \
	"$here/linux_eventfd_adapter.c" "$here/buggy_eventfd_adapter.c" \
	"$here/linux_block_adapter.c" "$here/buggy_block_adapter.c" \
	"$here/linux_char_adapter.c" "$here/buggy_char_adapter.c" \
	"$here/linux_net_adapter.c" "$here/buggy_net_adapter.c" \
	${DIFTTEST_COMPONENT_SRC:-} ${DIFTTEST_COMPONENT_LDFLAGS:-} \
	${DIFTTEST_COMPONENT_OBJ:-}

# Host reference log (identical semantics + same libc family as the guest).
if [ -n "${DIFTTEST_TRACE_FILE:-}" ]; then
	cp "$DIFTTEST_TRACE_FILE" "$out/trace.txt"
else
	"$out/difftest-trace" "$kind" "$seed" "$nops" > "$out/trace.txt"
fi
"$out/difftest-replay" --kind "$rkind" --adapter linux \
	< "$out/trace.txt" > "$out/linux-host.log"

mkdir -p "$out/root/bin" "$out/root/dev" "$out/root/proc" "$out/root/tmp"
cp "$out/difftest-trace" "$out/difftest-replay" "$out/root/bin/"
cp /bin/busybox "$out/root/bin/busybox"
for f in ${DIFTTEST_GUEST_FILES:-}; do
	mkdir -p "$out/root/$(dirname -- "${f#*:}")"
	cp "${f%%:*}" "$out/root/${f#*:}"
done
cp "$out/trace.txt" "$out/root/bin/trace.txt"
cp "$out/linux-host.log" "$out/root/bin/linux-host.log"
if [ "$kind" = block ]; then cp "$brdko" "$out/root/brd.ko"; fi
cat > "$out/root/init" <<'EOF'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t proc proc /proc
/bin/busybox dmesg -n 1 2>/dev/null || true
if [ -f /brd.ko ]; then
	/bin/busybox insmod /brd.ko || echo BRD_INSMOD_FAIL
	[ -b /dev/ram0 ] || /bin/busybox mknod /dev/ram0 b 1 0
fi
. /bin/init-pre 2>/dev/null || true
# One replay serves both: --log tees the full log for diagnosis, the exit
# status carries the divergence result. Replaying twice would double the
# component attach/detach work and can fault during teardown.
/bin/difftest-replay --kind KIND --adapter ADAPTER \
	--compare-other /bin/linux-host.log --log /bin/guest.log \
	< /bin/trace.txt > /bin/divergence.txt 2>&1
guest_rc=$?
echo GUEST_LOG_BEGIN
cat /bin/guest.log
echo GUEST_LOG_END
cat /bin/divergence.txt
echo "GUEST_LINUX_RC=$guest_rc"
sync
# The serial console is asynchronously drained; poweroff can be observed by
# qemu (which runs with -no-reboot) while the tty buffer still holds the tail
# of the log above, truncating GUEST_LINUX_RC and turning a real pass into a
# false DIFTTEST_KVM_FAIL.  Drain the console before powering down.
/bin/busybox sleep 1
/bin/busybox poweroff -f
EOF
printf '%s\n' "${DIFTTEST_INIT_PRE:-}" > "$out/root/bin/init-pre"
sed -i "s/--kind KIND/--kind $rkind/; s/--adapter ADAPTER/--adapter $adapter/" \
	"$out/root/init"
chmod +x "$out/root/init"
(cd "$out/root" && find . -print0 | cpio --null -o --format=newc 2>/dev/null) \
	| gzip -9 > "$out/initramfs.gz"

set +e
timeout ${DIFTTEST_TIMEOUT:-90} qemu-system-x86_64 -enable-kvm -cpu host -smp 4 \
	-m 1024M \
	-kernel "$kernel" -initrd "$out/initramfs.gz" \
	-append 'console=ttyS0 panic=-1' -nographic -no-reboot \
	>"$out/console.log" 2>&1
qemu_status=$?
set -e
grep -o 'GUEST_LINUX_RC=[0-9]*' "$out/console.log" || true
if grep -q 'GUEST_LINUX_RC=0' "$out/console.log"; then
	# Persist the host verdict too: the guest log alone does not record which
	# adapter ran, so a native-vs-native replay could satisfy a naive check.
	printf 'DIFTTEST_KVM_PASS %s %s(host) vs %s(guest): 0 divergences seed=%s qemu=%s out=%s\n' \
		"$kind" linux "$adapter" "$seed" "$qemu_status" "$out" \
		| tee "$out/verdict.txt"
	exit 0
fi
printf 'DIFTTEST_KVM_FAIL %s adapter=%s seed=%s qemu=%s out=%s\n' \
	"$kind" "$adapter" "$seed" "$qemu_status" "$out" | tee "$out/verdict.txt"
tail -25 "$out/console.log"
exit 1
