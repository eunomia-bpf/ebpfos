#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
work=${M3_VERSION_WORK:-"$root/.build/m3-g-migrate"}
run=${M3_VERSION_RUN:-"$root/results/m3-component-version-gate-20261004"}
build=${M3_VERSION_BUILD:-"$root/.build/kernel-x86_64"}
bpftool=${M3_BPFTOOL:-"$root/.build/tools/s-bpftool/bpftool"}
mkdir -p "$work" "$run"

if [ ! -f "$work/eventfd.o" ]; then
  tar -xOzf "$root/results/z-eventfd-arch-final-20261001.tar.gz" \
    z-eventfd-arch-final-20261001/eventfd.o > "$work/eventfd.o"
fi
if [ ! -f "$work/pipe.o" ]; then
  tar -xOzf "$root/results/z-arch-20261001.tar.gz" \
    z-arch-20261001/pipe.o > "$work/pipe.o"
fi
baseline="$work/arena-baseline"
if [ ! -f "$baseline/guest.log" ]; then
  G_RUN="$baseline" G_BUILD="$build" \
    G_EVENTFD_ARCH_OBJ="$work/eventfd.o" G_PIPE_ARCH_OBJ="$work/pipe.o" \
    G_QUIESCE=1 G_ARENA=1 sh "$root/experiments/g-migrate/run-kvm.sh"
fi
cp "$baseline/guest.log" "$run/g-baseline-guest.log"
cc -O2 -Wall -Wextra -Werror -I"$root/kernel/tools/lib" \
  "$root/tools/componentizer/migrate/add_btf_field.c" \
  -o "$work/add-btf-field" -l:libbpf.so.1 -lelf -lz
"$work/add-btf-field" "$baseline/eventfd-arena.btf" eventfd_ctx \
  eventfd_ctx_v2 component_epoch 8 "$work/eventfd-arena-v2.btf" \
  > "$run/add-field.log"
sh "$root/tools/componentizer/migrate/build-version-pass.sh" "$work/version-pass"
"$work/version-pass" --elf "$baseline/vmlinux" --old-btf "$baseline/eventfd-arena.btf" \
  --new-btf "$work/eventfd-arena-v2.btf" --old-type eventfd_ctx \
  --new-type eventfd_ctx_v2 --observe-field count \
  --out "$work/eventfd-upgrade.h" \
  --bpf-out "$work/eventfd-upgrade-bpf.h" \
  --llvm-out "$work/eventfd-migration.bc" > "$run/versions.json"
llc -filetype=obj "$work/eventfd-migration.bc" -o "$work/eventfd-migration.o"

variant="$work/version-run"
mkdir -p "$variant/root"
cp -a "$baseline/root/." "$variant/root/"
cc -O2 -static -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ \
  -I"$baseline/headers/include" -I"$root/kernel/tools/lib" \
  -I"$build/tools/bpf/resolve_btfids/libbpf/include" \
  -I"$root/experiments/g-migrate" \
  -I"$root/tools/componentizer/migrate" -I"$work" \
  "$root/experiments/m3-components/version-workload.c" \
  "$root/tools/componentizer/migrate/live_arena.c" \
  "$work/eventfd-migration.o" \
  "$root/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
  -lelf -lz -lzstd -o "$variant/root/bin/g-version"
clang -target bpf -O2 -g -DG_VERSION_PROBE -I"$work" -c \
  "$root/experiments/g-migrate/arena-probe.bpf.c" \
  -o "$variant/root/version-probe.bpf.o"
python3 - "$variant/root/init" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
source = path.read_text()
needle = '/bin/g-exit "$rc"\n'
assert source.count(needle) == 1
source = source.replace(needle, '''if [ "$rc" -eq 0 ]; then
  /bin/g-version
  rc=$?
  echo "G_VERSION_RC $rc"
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
python3 "$root/tools/componentizer/migrate/version_report.py" \
  --run "$run" --out "$work/version-check.md"
printf 'G_VERSION_RUN=%s QEMU_RC=%s\n' "$run" "$rc"
