#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
work=${M3_VERSION_WORK:-"$root/.build/m3-g-migrate"}
run=${M3_PIPE_VERSION_RUN:-"$root/results/m3-pipe-version-canonical-20261004"}
build=${M3_VERSION_BUILD:-"$root/.build/kernel-x86_64"}
bpftool=${M3_BPFTOOL:-"$root/.build/tools/s-bpftool/bpftool"}
canon=${M3_CANONICAL:-/workspaces/canonical/20261004-f696333e3}
baseline="$work/arena-baseline"
mkdir -p "$work" "$run"

if [ ! -f "$work/eventfd.o" ]; then
  tar -xOzf "$root/results/z-eventfd-arch-final-20261001.tar.gz" \
    z-eventfd-arch-final-20261001/eventfd.o > "$work/eventfd.o"
fi
if [ ! -f "$work/pipe.o" ]; then
  tar -xOzf "$root/results/z-arch-20261001.tar.gz" \
    z-arch-20261001/pipe.o > "$work/pipe.o"
fi
if [ ! -f "$baseline/guest.log" ]; then
  G_RUN="$baseline" G_BUILD="$build" \
    G_EVENTFD_ARCH_OBJ="$work/eventfd.o" G_PIPE_ARCH_OBJ="$work/pipe.o" \
    G_QUIESCE=1 G_ARENA=1 sh "$root/experiments/g-migrate/run-kvm.sh"
fi
if [ ! -x "$work/add-btf-field" ]; then
  cc -O2 -Wall -Wextra -Werror -I"$root/kernel/tools/lib" \
    "$root/tools/componentizer/migrate/add_btf_field.c" \
    -o "$work/add-btf-field" -l:libbpf.so.1 -lelf -lz
fi
"$work/add-btf-field" "$baseline/pipe-arena.btf" pipe_buffer \
  pipe_buffer_v2 component_epoch 8 "$work/pipe-buffer-v2.btf" \
  > "$run/add-field.log"
python3 "$root/tools/componentizer/migrate/version_gen.py" \
  --bpftool "$bpftool" --old-btf "$baseline/pipe-arena.btf" \
  --new-btf "$work/pipe-buffer-v2.btf" --old-type pipe_buffer \
  --new-type pipe_buffer_v2 --observe-field len \
  --owner-type pipe_inode_info \
  --out "$work/pipe-buffer-upgrade.h" \
  --bpf-out "$work/pipe-buffer-upgrade-bpf.h" > "$run/versions.json"
python3 - "$root" "$bpftool" "$canon/vmlinux.btf" "$run/versions.json" \
  "$run/canonical-match.json" <<'PY'
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(sys.argv[1]) / "tools/componentizer/discovery"))
from generate import load_btf
versions = load_btf(sys.argv[2], sys.argv[3])[0]
expected = json.loads(Path(sys.argv[4]).read_text())["from"]
actual = {entry["version"] for entry in versions.get("pipe_buffer", [])}
if actual != {expected}:
    raise SystemExit(f"canonical pipe_buffer layout differs: {actual} != {expected}")
Path(sys.argv[5]).write_text(json.dumps({"type": "pipe_buffer",
                                        "canonical_version": expected,
                                        "arena_version": expected,
                                        "equal": True}, sort_keys=True) + "\n")
PY

variant="$work/pipe-version-run"
mkdir -p "$variant/root"
cp -a "$baseline/root/." "$variant/root/"
cc -O2 -static -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ \
  -I"$baseline/headers/include" -I"$root/kernel/tools/lib" \
  -I"$build/tools/bpf/resolve_btfids/libbpf/include" \
  -I"$root/experiments/g-migrate" \
  -I"$root/tools/componentizer/migrate" -I"$baseline/module" -I"$work" \
  "$root/experiments/m3-components/pipe-version-workload.c" \
  "$root/tools/componentizer/migrate/live_arena.c" \
  "$root/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
  -lelf -lz -lzstd -o "$variant/root/bin/g-pipe-version"
clang -target bpf -O2 -g -DG_VERSION_PROBE \
  -DG_VERSION_HEADER='"pipe-buffer-upgrade-bpf.h"' -I"$work" -c \
  "$root/experiments/g-migrate/arena-probe.bpf.c" \
  -o "$variant/root/pipe-version-probe.bpf.o"
python3 - "$variant/root/init" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
source = path.read_text()
needle = '/bin/g-exit "$rc"\n'
assert source.count(needle) == 1
source = source.replace(needle, '''if [ "$rc" -eq 0 ]; then
  /bin/g-pipe-version
  rc=$?
  echo "G_PIPE_VERSION_RC $rc"
fi
if [ "$rc" -eq 0 ]; then
  /bin/g-pipe-version --fault
  rc=$?
  echo "G_PIPE_VERSION_FAULT_RC $rc"
fi
/bin/g-exit "$rc"
''')
path.write_text(source)
PY
(cd "$variant/root" && find . -print | cpio -o -H newc) \
  2>"$variant/cpio.log" | gzip -1 > "$variant/initramfs.gz"
set +e
timeout 180 qemu-system-x86_64 -enable-kvm -machine q35 -cpu host -smp 4 -m 2048 \
  -device isa-debug-exit,iobase=0xf4,iosize=0x04 \
  -kernel "$baseline/kernel.bzImage" -initrd "$variant/initramfs.gz" \
  -append 'console=ttyS0 init=/init panic=-1' -nographic -no-reboot \
  > "$run/guest.log" 2>&1
rc=$?
set -e
printf '%s\n' "$rc" > "$run/qemu-exit-code.txt"
test "$rc" -eq 1
grep -q '^G_PIPE_VERSION_RC 0' "$run/guest.log"
grep -q '^G_PIPE_VERSION_ROLLBACK' "$run/guest.log"
grep -q '^G_PIPE_VERSION_FAULT migrated=' "$run/guest.log"
grep -q '^G_PIPE_VERSION_FAULT_ROLLBACK' "$run/guest.log"
grep -q '^G_PIPE_VERSION_FAULT_RC 0' "$run/guest.log"
grep -q '^G_GUEST_EXIT status=0' "$run/guest.log"
printf 'G_PIPE_VERSION_RUN=%s QEMU_RC=%s\n' "$run" "$rc"
