#!/bin/sh
set -eu
root=$(git -C "$(dirname -- "$0")" rev-parse --show-toplevel)
image=$(realpath "${1:?existing kernel image required}")
result=$(realpath -m "${2:?raw results directory required}")
source=$(realpath "${3:-$root/experiments/lk-component-linker/scope-fixture.bpf.c}")
joins=${4:-2}
before=${5:-}
work=$root/.build/lk-component-linker/scopes
mkdir -p "$work" "$result"
python3 "$root/tools/componentizer/component_link/test-scope-policy.py" \
    --linker "$root/.build/lk-component-linker/link" --build "$work" \
    --out "$result/host" --source "$source" --expected-joins "$joins" \
    > "$result/host.log" 2>&1
# Ordinary Clang globals reproduce independent verification of the opener.
# This control is freshly emitted from the same intact fixture, not patched IR.
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$work/input.bc" -o "$work/baseline.o"
gcc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
    "$root/experiments/lk-component-linker/scope-runner.c" \
    "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd \
    -o "$work/scope-runner" > "$result/runner-build.log" 2>&1
fs=$work/rootfs
python3 - "$fs" <<'PY'
from pathlib import Path
import shutil
import sys
path = Path(sys.argv[1])
if path.exists():
    shutil.rmtree(path)
PY
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys"
cp "$work/scope-runner" "$work/default.o" "$work/baseline.o" "$work/unbalanced.o" "$fs/"
if [ -n "$before" ]; then cp "$(realpath "$before")" "$fs/before.o"; fi
printf '%s\n' "$joins" > "$fs/join-count"
cp /bin/busybox "$fs/bin/busybox"
ldd "$work/scope-runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
    mkdir -p "$fs$(dirname "$lib")"
    cp -L "$lib" "$fs$lib"
done
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox uname -a
/scope-runner "$(/bin/busybox cat /join-count)"
status=$?
echo "LK_SCOPE_GUEST_EXIT=$status"
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
# Keep this diagnostic independent of S's concurrently reused image path.
cp "$image" "$work/bzImage"
sha256sum "$work/bzImage" > "$result/image.sha256"
clang --version > "$result/compiler.txt"
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$work/bzImage" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0' -nographic -no-reboot \
    > "$result/console.log" 2>&1
rg -q '^LK_SCOPE_CPUS 4' "$result/console.log"
rg -q '^LK_SCOPE_PASS' "$result/console.log"
rg -q '^LK_SCOPE_GUEST_EXIT=0' "$result/console.log"
# Reports are retained; completed guest staging is not another image variant.
python3 - "$work" <<'PY'
from pathlib import Path
import shutil
import sys
work = Path(sys.argv[1])
shutil.rmtree(work / 'rootfs')
(work / 'initramfs.gz').unlink()
(work / 'bzImage').unlink()
PY
echo "LK_SCOPE_POLICY_KVM_PASS $result"
