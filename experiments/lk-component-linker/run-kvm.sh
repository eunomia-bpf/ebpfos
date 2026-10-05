#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?matching image required}")
run=$(realpath -m "${2:?raw output directory required}")
build=$root/.build/lk-component-linker
mkdir -p "$build" "$run"
sh "$root/tools/componentizer/component_link/build.sh" "$build/link" > "$run/build.log" 2>&1
cat > "$build/fixture.c" <<'C'
static __attribute__((noinline)) unsigned long long lk_leaf(unsigned long long x) { return x + 7; }
__attribute__((noinline)) unsigned long long lk_first(unsigned long long x) { return lk_leaf(x) + 1; }
__attribute__((noinline)) unsigned long long lk_second(unsigned long long x) { return lk_leaf(x) + 2; }
C
clang -O2 -g -emit-llvm -c "$build/fixture.c" -o "$build/fixture.bc"
printf '%s\n' lk_leaf lk_first lk_second > "$build/members.txt"
"$build/link" --input "$build/fixture.bc" --members "$build/members.txt" \
  --scalar-diagnostic --out "$build/component.bc" --graph "$run/fixture-calls.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/component.bc" -o "$build/component.o"
llvm-objdump -dr "$build/component.o" > "$run/fixture-disassembly.txt"
clang -O2 -g -emit-llvm -c "$root/experiments/lk-component-linker/target.bpf.c" -o "$build/target-source.bc"
printf '%s\n' lk_import > "$build/entry-members.txt"
"$build/link" --input "$build/target-source.bc" --members "$build/entry-members.txt" \
  --entry lk_target --entry lk_other --out "$build/target.bc" \
  --graph "$run/entry-calls.tsv" --layout "$run/entry-layout.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/target.bc" -o "$build/target.o"
"$build/link" --input "$build/target-source.bc" --members "$build/entry-members.txt" \
  --entry lk_target --entry lk_other --out "$build/stubs.bc" \
  --stub-imports "$build/entry-members.txt" \
  --graph "$run/stub-calls.tsv" --layout "$run/stub-layout.tsv"
llc -mtriple=bpf -mcpu=v3 -filetype=obj "$build/stubs.bc" -o "$build/stubs.o"
clang -target bpf -O2 -g -c "$root/experiments/lk-component-linker/export.bpf.c" -o "$build/export.o"
clang -target bpf -O2 -g -DLK_BAD_ABI -c "$root/experiments/lk-component-linker/export.bpf.c" -o "$build/bad.o"
gcc -O2 -Wall -Wextra -Werror -I "$root/kernel/tools/lib" \
  "$root/experiments/lk-component-linker/probe.c" "$root/tools/componentizer/component_link/loader.c" \
  "$root/.build/libbpf-syscall-probe/build/libbpf.a" -lelf -lz -lzstd -o "$build/probe"
fs=$build/rootfs
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys"
cp "$build/probe" "$build/component.o" "$build/target.o" "$build/stubs.o" "$build/export.o" "$build/bad.o" "$fs/"
if [ -n "${LK_EXTRA_OBJECT:-}" ]; then
  cp "$LK_EXTRA_OBJECT" "$fs/census.o"
else
  rm -f "$fs/census.o"
fi
if [ "${LK_ADMISSION_ONLY:-0}" = 1 ]; then
  : > "$fs/admission-only"
else
  rm -f "$fs/admission-only"
fi
cp /usr/bin/busybox "$fs/bin/busybox"
ln -sf busybox "$fs/bin/sh"
ldd "$build/probe" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$fs$(dirname "$lib")"
  cp -L "$lib" "$fs$lib"
done
cat > "$fs/init" <<'INIT'
#!/bin/busybox sh
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox uname -a
if [ -f /admission-only ]; then export LK_ADMISSION_ONLY=1; fi
/probe
status=$?
if [ "$status" = 0 ] && [ -f /census.o ]; then /probe --load /census.o; status=$?; fi
echo "LK_GUEST_RC=$status"
while true; do /bin/busybox sleep 1; done
INIT
chmod +x "$fs/init"
test -e "$fs/dev/console" || mknod "$fs/dev/console" c 5 1
test -e "$fs/dev/null" || mknod "$fs/dev/null" c 1 3
(cd "$fs" && find . -print0 | cpio --null -o -H newc 2> "$run/cpio.log") |
  gzip -1 > "$build/initramfs.gz"
sha256sum "$image" > "$run/image.sha256"
sha256sum "$root/.build/libbpf-syscall-probe/build/libbpf.a" > "$run/libbpf.sha256"
clang --version > "$run/compiler.txt"
git -C "$root" rev-parse HEAD > "$run/revision.txt"
qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 2G \
  -kernel "$image" -initrd "$build/initramfs.gz" -nographic -no-reboot \
  -append 'console=ttyS0 panic=-1 quiet init=/init' > "$run/console.log" 2>&1 &
guest=$!
trap 'kill "$guest" 2>/dev/null || true' EXIT HUP INT TERM
for second in $(seq 1 120); do
  if grep -q '^LK_GUEST_RC=' "$run/console.log"; then break; fi
  if ! kill -0 "$guest" 2>/dev/null; then break; fi
  sleep 1
done
kill "$guest" 2>/dev/null || true
wait "$guest" 2>/dev/null || true
trap - EXIT HUP INT TERM
grep -q '^LK_DONE' "$run/console.log"
grep -q '^LK_CPUS 4' "$run/console.log"
grep -q '^LK_GUEST_RC=0' "$run/console.log"
echo "LK_KVM_PASS $run"
