#!/bin/sh
set -eu
image=$(realpath "${1:?kernel bzImage}")
run=$(realpath -m "${2:?raw result directory}")
mkdir -p "$run/rootfs/dev"
cp /bin/busybox "$run/rootfs/busybox"
cat > "$run/rootfs/init" <<'EOF'
#!/busybox sh
echo W_GUEST_END
/busybox poweroff -f
EOF
chmod +x "$run/rootfs/init"
mknod "$run/rootfs/dev/console" c 5 1
(cd "$run/rootfs" && find . -print | cpio -o -H newc 2> "$run/cpio.log" | gzip -1 > "$run/initramfs.cpio.gz")
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3072 \
  -kernel "$image" -initrd "$run/initramfs.cpio.gz" \
  -append 'console=ttyS0 init=/init panic=-1 kunit.filter_glob=ebpfos-effect-services.*' \
  -nographic -no-reboot > "$run/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit-code.txt"
grep -q 'ebpfos-effect-services: pass:4 fail:0' "$run/guest.log"
grep -q '^W_GUEST_END' "$run/guest.log"
