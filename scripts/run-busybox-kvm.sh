#!/bin/sh
# SPDX-License-Identifier: MIT
# Boot <bzImage> with a static BusyBox initramfs in a 4-vCPU KVM guest and run
# `busybox sh -c 'echo EBPFOS | cat; cat /hello'`. Raw console goes to <result-dir>.
set -eu
IMAGE=${1:?bzImage}; RUN=${2:?result dir}; BUSYBOX=${BUSYBOX:-/usr/bin/busybox}
mkdir -p "$RUN"; W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
mkdir -p "$W/bin" "$W/proc" "$W/sys" "$W/dev" "$W/tmp"
cp "$BUSYBOX" "$W/bin/busybox"; ln -s busybox "$W/bin/sh"
echo "hello from the initramfs" > "$W/hello"
cat > "$W/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox --install -s /bin
mount -t proc proc /proc; mount -t sysfs sys /sys; mount -t devtmpfs dev /dev 2>/dev/null
echo BUSYBOX_BOOT_OK
busybox sh -c 'echo EBPFOS | cat; cat /hello'
echo BUSYBOX_TEST_DONE
reboot -f
INIT
chmod +x "$W/init"
(cd "$W" && find . | cpio -o -H newc 2>/dev/null | gzip -9) > "$RUN/initramfs.cpio.gz"
sha256sum "$IMAGE" > "$RUN/image.sha256"
timeout 180 qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 1G -nographic -no-reboot \
	-kernel "$IMAGE" -initrd "$RUN/initramfs.cpio.gz" \
	-append "console=ttyS0 panic=-1 quiet" > "$RUN/console.log" 2>&1 || true
if grep -q BUSYBOX_BOOT_OK "$RUN/console.log" && grep -q '^EBPFOS' "$RUN/console.log" \
	&& grep -q 'hello from the initramfs' "$RUN/console.log" && grep -q BUSYBOX_TEST_DONE "$RUN/console.log"; then
	echo "BUSYBOX_KVM_PASS $RUN"
else
	echo "BUSYBOX_KVM_FAIL $RUN (see console.log)"; exit 1
fi
