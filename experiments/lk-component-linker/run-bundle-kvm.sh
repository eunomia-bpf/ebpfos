#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=$(realpath "${1:?image required}")
component=$(realpath "${2:?component result directory required}")
run=$(realpath -m "${3:?raw result directory required}")
mode=${4:-composed}
build=$root/.build/lk-component-linker/bundle
fs=$build/rootfs
mkdir -p "$run" "$build"
exec 9> "$build/build.lock"
flock 9
# The shared route image can be replaced by another lane during preparation.
# Freeze the bytes we hash and boot under this runner's reusable-build lock.
if [ "$image" != "$build/image.bzImage" ]; then cp "$image" "$build/image.bzImage"; fi
image=$build/image.bzImage
mkdir -p "$fs/bin" "$fs/dev" "$fs/proc" "$fs/sys/kernel/tracing"
runner_source=$root/experiments/lk-component-linker/bundle-runner.c
if [ -n "${LK_PACKAGE_LIST:-}" ]; then
  runner_source=$root/experiments/lk-component-linker/collection-runner.c
fi
cc -O2 -Wall -Wextra -Werror -D__EXPORTED_HEADERS__ \
  -I "$root/kernel/tools/lib" -I "$root/kernel/include/uapi" \
  "$runner_source" \
  "${LK_LIBBPF_STATIC:-$root/.build/libbpf-syscall-probe/build/libbpf.a}" \
  -lelf -lz -lzstd -o "$fs/bin/runner"
cp /usr/bin/busybox "$fs/bin/busybox"
ln -sf busybox "$fs/bin/sh"
cp "$component/component.o" "$fs/component.o"
cp "$component/entries.tsv" "$fs/entries.tsv"
if [ -f "$component/members.tsv" ]; then
  cp "$component/members.tsv" "$fs/members.tsv"
else
  awk 'BEGIN {print "symbol\tpolicy"} NR>1 {print $1 "\t" $3}' "$component/entries.tsv" > "$fs/members.tsv"
fi
if [ -n "${LK_PACKAGE_LIST:-}" ]; then
  python3 - "$LK_PACKAGE_LIST" "$fs" "$run" "$root" <<'PY'
from pathlib import Path
import csv, hashlib, importlib.util, json, os, shutil, sys
source, fs, run, root = map(Path, sys.argv[1:])
packages = [Path(line) for line in source.read_text().splitlines() if line]
spec = importlib.util.spec_from_file_location('lk_packages', root / 'experiments/lk-component-linker/package-plan.py')
planner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(planner)
plan = planner.plan(packages)
image_btf = os.environ.get('LK_IMPORT_BTF')
if plan['bindings'] and not image_btf:
    raise ValueError('LK_IMPORT_BTF is required to match actual typed component imports')
if image_btf:
    planner.verify_image(packages, Path(image_btf), root / '.build/tools/s-bpftool/bpftool')
(run / 'bindings.json').write_text(json.dumps(plan, indent=2) + '\n')
packages = [packages[i] for i in plan['load_order']]
all_entries, all_members, paths, hashes = [], [], ['object\tentries\ttimings\tmembers\n'], []
for i, package in enumerate(packages):
    obj, entries = fs / f'package-{i}.o', fs / f'package-{i}.tsv'
    shutil.copyfile(package / 'component.o', obj)
    shutil.copyfile(package / 'entries.tsv', entries)
    all_entries += list(csv.DictReader(entries.open(), delimiter='\t'))
    members = fs / f'package-{i}-members.tsv'
    if (package / 'members.tsv').exists():
        shutil.copyfile(package / 'members.tsv', members)
        all_members += list(csv.DictReader(members.open(), delimiter='\t'))
    else:
        rows = list(csv.DictReader(entries.open(), delimiter='\t'))
        with members.open('w') as table:
            writer = csv.DictWriter(table, fieldnames=('symbol','policy'), delimiter='\t')
            writer.writeheader(); writer.writerows({k: r[k] for k in ('symbol','policy')} for r in rows)
        all_members += [{k: r[k] for k in ('symbol','policy')} for r in rows]
    timings_path = '-'
    if (package / 'timings.tsv').exists():
        timings = fs / f'package-{i}-timings.tsv'
        shutil.copyfile(package / 'timings.tsv', timings)
        timings_path = f'/{timings.name}'
    paths.append(f'/{obj.name}\t/{entries.name}\t{timings_path}\t/{members.name}\n')
    hashes.append(f'{hashlib.sha256(obj.read_bytes()).hexdigest()}  {package}/component.o\n')
(fs / 'packages.tsv').write_text(''.join(paths))
with (fs / 'entries.tsv').open('w') as table:
    writer = csv.DictWriter(table, fieldnames=('symbol','entry','policy'), delimiter='\t')
    writer.writeheader(); writer.writerows(all_entries)
with (fs / 'members.tsv').open('w') as table:
    writer = csv.DictWriter(table, fieldnames=('symbol','policy'), delimiter='\t')
    writer.writeheader(); writer.writerows(all_members)
(run / 'package-objects.sha256').write_text(''.join(hashes))
PY
fi
rm -rf "$fs/opt"
if [ -n "${LK_LEGACY_OBJECTS:-}" ]; then
  python3 - "$LK_LEGACY_OBJECTS" "$fs/members.tsv" "$fs/opt" <<'PY'
from pathlib import Path
import csv, shutil, sys
source, entries, out = map(Path, sys.argv[1:])
selected = {r['symbol'] for r in csv.DictReader(entries.open(), delimiter='\t')}
out.mkdir()
names = []
for path in sorted(source.glob('*.o')):
    if path.stem not in selected:
        shutil.copyfile(path, out / path.name)
        names.append(path.stem)
(out / 'providers.txt').write_text('\n'.join(names) + '\n')
PY
fi
printf 'hello from the initramfs\n' > "$fs/hello"
ldd "$fs/bin/runner" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r lib; do
  mkdir -p "$fs$(dirname "$lib")"
  cp -L "$lib" "$fs$lib"
done
if [ "$mode" = load-only ]; then
  runner_args='--load-only'
elif [ "$mode" = admit-only ]; then
  runner_args='--admit-only'
elif [ "$mode" = epochs ]; then
  runner_args='--epochs'
else
  runner_args=''
fi
cat > "$fs/init" <<INIT
#!/bin/busybox sh
/bin/busybox mount -t devtmpfs devtmpfs /dev
/bin/busybox mount -t proc proc /proc
/bin/busybox mount -t sysfs sysfs /sys
/bin/busybox mount -t tracefs tracefs /sys/kernel/tracing
/bin/busybox uname -a
LK_MEMBERS=/members.tsv LK_TRACE_MEMBERS=${LK_TRACE_MEMBERS:-0} LK_TIMING_REPEATS=${LK_TIMING_REPEATS:-0} /bin/runner /component.o /entries.tsv $runner_args
echo "LK_GUEST_RC=\$?"
/bin/busybox dmesg | /bin/busybox grep -iE 'clocksource|tsc.*(unstable|calibrat|reliable)'
while true; do /bin/busybox sleep 1; done
INIT
chmod +x "$fs/init"
test -e "$fs/dev/console" || mknod "$fs/dev/console" c 5 1
test -e "$fs/dev/null" || mknod "$fs/dev/null" c 1 3
(cd "$fs" && find . -print0 | cpio --null -o -H newc 2> "$run/cpio.log") |
  gzip -1 > "$build/initramfs.gz"
sha256sum "$image" > "$run/image.sha256"
sha256sum "$component/component.o" > "$run/object.sha256"
git -C "$root" rev-parse HEAD > "$run/revision.txt"
qemu-system-x86_64 -enable-kvm -cpu host -smp 4 -m 3G \
  -kernel "$image" -initrd "$build/initramfs.gz" -nographic -no-reboot \
  -append 'console=ttyS0 panic=-1 quiet init=/init' > "$run/console.log" 2>&1 &
guest=$!
trap 'kill "$guest" 2>/dev/null || true' EXIT HUP INT TERM
for second in $(seq 1 90); do
  if grep -q '^LK_GUEST_RC=' "$run/console.log"; then break; fi
  if ! kill -0 "$guest" 2>/dev/null; then break; fi
  sleep 1
done
kill "$guest" 2>/dev/null || true
wait "$guest" 2>/dev/null || true
trap - EXIT HUP INT TERM
grep -q '^LK_CPUS 4' "$run/console.log"
grep -q '^LK_GUEST_RC=0' "$run/console.log"
rm -rf "$fs"
rm -f "$build/initramfs.gz"
echo "LK_BUNDLE_KVM_PASS $run"
