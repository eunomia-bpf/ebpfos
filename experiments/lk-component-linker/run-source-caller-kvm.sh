#!/bin/sh
# Execute a linked entry-only object using P's unchanged native caller oracle.
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?existing P caller-oracle image required}")
object=$(realpath "${2:?linked entry-only object required}")
runner=$(realpath "${3:?native oracle runner required}")
role=${4:?role from recorded C++ binding required}
result=$(realpath -m "${5:?raw result directory required}")
work=$root/.build/lk-component-linker/entry-only/guest
fs=$work/root
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys" "$result"
cp "$object" "$fs/provider.o"
cp "$runner" "$fs/runner"
if [ -n "${LK_TYPED_EXPORT_CONTROLS:-}" ]; then
    cp "$LK_TYPED_EXPORT_CONTROLS/refusal-run" "$fs/refusal-run"
    for name in ambiguous width parameter static root; do
        cp "$LK_TYPED_EXPORT_CONTROLS/$name.o" "$fs/$name.o"
    done
fi
cp /bin/busybox "$fs/bin/busybox"
ldd "$runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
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
INIT
if [ -n "${LK_TYPED_EXPORT_CONTROLS:-}" ]; then
    printf '/refusal-run %s /ambiguous.o /width.o /parameter.o /static.o /root.o || exit 1\n' "$role" >> "$fs/init"
fi
printf '/runner /provider.o %s\n' "$role" >> "$fs/init"
cat >> "$fs/init" <<'INIT'
status=$?
echo "LK_SOURCE_CALLER_GUEST_EXIT status=$status"
/bin/busybox sleep 1
/bin/busybox reboot -f
INIT
chmod +x "$fs/init"
(cd "$fs" && find . -print0 | cpio --null -o --format=newc 2> "$result/cpio.log") |
    gzip -1 > "$work/initramfs.gz"
sha256sum "$image" "$object" "$runner" > "$result/inputs.sha256"
clang --version > "$result/compiler.txt"
timeout 90 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 3G \
    -kernel "$image" -initrd "$work/initramfs.gz" \
    -append 'console=ttyS0 panic=-1 kunit.enable=0 nokaslr' -nographic -no-reboot \
    > "$result/console.log" 2>&1
rg -q '^P_SOURCE_CALLER_KVM_PASS calls=10000 cpus=4 caller=original loops=complete fallbacks=0 leases=once' "$result/console.log"
rg -q '^LK_SOURCE_CALLER_GUEST_EXIT status=0' "$result/console.log"
if [ -n "${LK_TYPED_EXPORT_CONTROLS:-}" ]; then
    rg -q '^LK_TYPED_EXPORT_REFUSALS_PASS controls=5' "$result/console.log"
fi
rm -r "$fs"
rm "$work/initramfs.gz"
loaded=1
if [ -n "${LK_TYPED_EXPORT_CONTROLS:-}" ]; then loaded=6; fi
echo "LK_SOURCE_CALLER_DONE programs_loaded=$loaded fixture_sources=1 per_call_cost=unmeasured busybox_composed=0"
