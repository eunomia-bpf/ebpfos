#!/bin/sh
# SPDX-License-Identifier: MIT
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
image=$(realpath "${1:?kernel image}")
btf=$(realpath "${2:?BTF data}")
result=${3:?raw result directory}
mkdir -p "$result"
result=$(realpath "$result")
work=$root/.build/i-native-btf/btf-guest
mkdir -p "$work/root/bin" "$work/root/dev" "$work/root/proc" "$work/root/sys"
gcc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
    "$root/experiments/i-indirect/global-var-btf.c" \
    "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd \
    -o "$work/root/btf-load" > "$result/probe-build.log" 2>&1
cp /bin/busybox "$work/root/bin/busybox"
cp "$btf" "$work/root/input.btf"
ldd "$work/root/btf-load" | awk '{for (i=1; i<=NF; i++) if ($i ~ /^\//) print $i}' |
while read -r library; do
    mkdir -p "$work/root$(dirname "$library")"
    cp -L "$library" "$work/root$library"
done
cat > "$work/root/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs dev /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
echo BTF_GUEST_BEGIN
/btf-load /input.btf > /probe.log 2>&1
status=$?
/bin/busybox tail -n 20 /probe.log
echo BTF_LOG_BEGIN
/bin/busybox gzip -c /probe.log | /bin/busybox base64
echo BTF_LOG_END
echo "BTF_GUEST_END status=$status"
/bin/busybox reboot -f
INIT
chmod +x "$work/root/init"
(cd "$work/root" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
sha256sum "$image" "$btf" > "$result/identities.sha256"
set +e
timeout 150 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2G \
    -kernel "$image" -initrd "$work/initramfs.gz" -append 'console=ttyS0 panic=-1 nokaslr' \
    -nographic -no-reboot > "$result/console.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$result/qemu-exit.txt"
python3 - "$result" <<'PY'
import base64, gzip, sys
from pathlib import Path
result = Path(sys.argv[1])
log = (result / 'console.log').read_text(errors='replace')
if 'BTF_LOG_BEGIN' in log and 'BTF_LOG_END' in log:
    payload = log.split('BTF_LOG_BEGIN', 1)[1].split('BTF_LOG_END', 1)[0]
    (result / 'stock-btf.log').write_bytes(gzip.decompress(base64.b64decode(payload)))
PY
test "$status" -eq 0
rg '^BTF_(INVENTORY|STOCK_LOAD|GUEST_END)' "$result/console.log"
rg -q '^BTF_GUEST_END status=0' "$result/console.log"
