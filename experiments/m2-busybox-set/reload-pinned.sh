#!/bin/sh
# SPDX-License-Identifier: MIT
# Reload existing objects only; keep rootfs/images outside raw results.
set -eu
repo=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
image=${1:?image required}
build=${2:?compiler table required}
objects=${3:?existing object directory or completed archive required}
libbpf=${4:?libbpf archive required}
work=${5:?private work directory required}
raw=${6:?raw result directory required}
mkdir -p "$work" "$raw"
work=$(CDPATH='' cd -- "$work" && pwd)
raw=$(CDPATH='' cd -- "$raw" && pwd)
root=$work/rootfs
mkdir -p "$root/bin" "$root/dev" "$root/proc" "$root/sys" "$root/tmp" "$root/objects"
gcc -O2 -Wall -Wextra -Werror -I "$repo/kernel/tools/lib" \
  -o "$root/f-load" "$repo/experiments/m2-busybox-set/stock-load.c" \
  "$libbpf" -lelf -lz -lzstd > "$raw/loader-build.log" 2>&1
cp /usr/bin/busybox "$root/bin/busybox"
ln -sf busybox "$root/bin/sh"
ldd "$root/f-load" | awk '{if ($3 ~ /^\//) print $3; else if ($1 ~ /^\//) print $1}' |
while read -r library; do
  mkdir -p "$root$(dirname "$library")"
  cp -L "$library" "$root$library"
done
python3 - "$build" "$objects" "$root" <<'PY'
import csv
import os
from pathlib import Path
import shutil
import sys
import tarfile
build, objects, root = map(Path, sys.argv[1:])
archived = {}
with build.open() as source, (root / 'cases').open('w') as cases:
    for row in csv.DictReader(source, delimiter='\t'):
        if row['stage'] != 'built':
            continue
        key = row['id'] + '__unit__closure'
        target = root / 'objects' / (key + '.o')
        target.unlink(missing_ok=True)
        cases.write(key + '\n')
        if objects.is_file():
            name = Path(row['object']).name if row.get('object') else key + '.o'
            archived[name] = target
            continue
        # Current unified tables name their exact emitted object explicitly.
        # Older frozen tables use the retained ID__unit__closure convention.
        source = objects / (key + '.o')
        if not source.is_file() and row.get('object'):
            source = objects / Path(row['object']).name
        if not source.is_file():
            source = Path(row['object'])
        os.link(source, target)
if archived:
    # Copy unchanged ELF bytes straight into the guest staging directory.
    # Visit gzip once; no second expanded archive is needed for cold replay.
    with tarfile.open(objects, 'r|gz') as saved:
        for member in saved:
            target = archived.pop(Path(member.name).name, None) if member.isfile() else None
            if target is not None:
                with saved.extractfile(member) as source, target.open('wb') as output:
                    shutil.copyfileobj(source, output)
    if archived:
        raise FileNotFoundError(f'{objects}: missing objects {sorted(archived)}')
PY
cat > "$root/init" <<'INIT'
#!/bin/busybox sh
export PATH=/bin E1_COMPONENT=1
busybox mount -t proc proc /proc
busybox mount -t sysfs sysfs /sys
busybox mount -t devtmpfs devtmpfs /dev
echo F_GUEST_BEGIN
busybox uname -a
busybox dmesg | busybox grep 'smp: Brought up'
busybox grep -E ' (bpf_ebpfos_component_fault|ebpfos_component_typed_enter|ebpfos_component_typed_exit)$' /proc/kallsyms
while read -r key; do
    echo "F_CASE_BEGIN $key"
    busybox timeout -s KILL 30 /f-load "/objects/$key.o" > /tmp/case.log 2>&1
    status=$?
    echo F_LOG_GZIP_BEGIN
    busybox gzip -c /tmp/case.log | busybox base64
    echo F_LOG_GZIP_END
    echo "F_CASE_RC $key $status"
    echo "F_CASE_END $key"
done < /cases
echo F_GUEST_END
busybox sleep 5
busybox reboot -f
INIT
chmod +x "$root/init"
test -e "$root/dev/console" || mknod "$root/dev/console" c 5 1
test -e "$root/dev/null" || mknod "$root/dev/null" c 1 3
(cd "$root" && find . -print | cpio -o -H newc 2> "$raw/cpio.log" | gzip -1 > "$work/initramfs.cpio.gz")
cp "$build" "$raw/build.tsv"
sha256sum "$image" > "$raw/kernel-image.sha256"
sha256sum "$root/f-load" > "$raw/loader.sha256"
mkdir -p /workspaces/.agent-state/locks
set -- flock /workspaces/.agent-state/locks/kvm.lock \
  timeout 900 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -kernel "$image" -initrd "$work/initramfs.cpio.gz" \
  -append 'console=ttyS0 init=/init panic=-1 quiet loglevel=0 nokaslr' \
  -nographic -no-reboot
python3 - "$raw/guest-command.json" "$@" <<'PY'
import json
from pathlib import Path
import sys
Path(sys.argv[1]).write_text(json.dumps(sys.argv[2:], indent=2) + '\n')
PY
set +e
"$@" > "$raw/guest-wire.log" 2>&1
status=$?
set -e
printf '%s\n' "$status" > "$raw/qemu-exit.txt"
test "$status" -eq 0
grep -q '^F_GUEST_END' "$raw/guest-wire.log"
rm -rf "$root"
rm -f "$work/initramfs.cpio.gz"
