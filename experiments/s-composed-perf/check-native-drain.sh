#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Run the unchanged native pipe drain/state-rollback oracle on the measured
# image. Use reboot for completion: the pinned config has no iopl/debug exit.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?measured image required}")
result=$(realpath -m "${2:?raw result directory required}")
work=$root/.build/tools/s-native-drain
fs=$work/root
mkdir -p "$fs/bin" "$fs/dev" "$result"
cc -std=gnu11 -O2 -static -pthread -Wall -Wextra -Werror \
    -D__EXPORTED_HEADERS__ -I "$root/kernel/include/uapi" \
    "$root/tests/component-native-drain/runner.c" -o "$fs/bin/runner" \
    > "$result/build.log" 2>&1
cp /bin/busybox "$fs/bin/busybox"
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/runner
status=$?
echo "S_NATIVE_DRAIN_GUEST_EXIT=$status"
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc) \
    | gzip -1 > "$work/initramfs.gz" 2> "$result/cpio.log"
sha256sum "$image" > "$result/image.sha256"
set +e
timeout 30 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1024M \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
grep -q '^NATIVE_DRAIN_PASS first=A second=B entries=2 waited=1' "$result/console.log"
grep -q '^NATIVE_STATE_ROLLBACK_PASS buffered=1 restored=B gates=3' "$result/console.log"
grep -q '^S_NATIVE_DRAIN_GUEST_EXIT=0' "$result/console.log"
printf 'S_NATIVE_DRAIN_KVM_PASS console=%s\n' "$result/console.log"
