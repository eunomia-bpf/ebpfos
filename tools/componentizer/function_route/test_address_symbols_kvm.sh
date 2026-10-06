#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../../.." && pwd)
image=$(realpath "${1:?matching image}")
positive=$(realpath "${2:?value object}")
negative=$(realpath "${3:?memory object}")
expected=${4:?matching ELF address in hexadecimal}
libbpf=$(realpath "${5:?libbpf static archive}")
work=${6:?guest work directory}
result=${7:?raw result directory}
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/proc" "$work/root/sys" "$result"
work=$(realpath "$work"); result=$(realpath "$result")
gcc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
    "$root/tools/componentizer/function_route/test_address_symbols_run.c" "$libbpf" \
    -lelf -lz -lzstd -o "$work/root/address-run" > "$result/build.log" 2>&1
cp /bin/busybox "$work/root/bin/busybox"
cp "$positive" "$work/root/value.o"; cp "$negative" "$work/root/memory.o"
ldd "$work/root/address-run" | awk '{for(i=1;i<=NF;i++) if($i ~ /^\//) print $i}' |
while read -r library; do
    mkdir -p "$work/root$(dirname "$library")"; cp -L "$library" "$work/root$library"
done
printf '%s\n' "$expected" > "$work/root/expected"
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs dev /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
echo ADDRESS_GUEST_BEGIN
expected=$(/bin/busybox cat /expected)
/address-run /value.o /memory.o "$expected" > /result.log 2>&1
status=$?
/bin/busybox cat /result.log
echo "ADDRESS_GUEST_END status=$status"
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
sha256sum "$image" "$positive" "$negative" > "$result/identities.sha256"
set +e
flock /workspaces/.agent-state/locks/kvm.lock timeout 150 \
    qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2G \
    -kernel "$image" -initrd "$work/initramfs.gz" -append 'console=ttyS0 panic=-1 nokaslr' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
test "$status" -eq 0
rg '^ADDRESS_(LOAD|EXECUTE|GUEST)' "$result/console.log"
rg -q '^ADDRESS_GUEST_END status=0' "$result/console.log"
