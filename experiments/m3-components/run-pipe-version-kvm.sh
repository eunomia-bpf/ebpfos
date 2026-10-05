#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
work=${M3_VERSION_WORK:-"$root/.build/m3-g-migrate"}
run=${M3_PIPE_VERSION_RUN:-"$root/results/m3-pipe-version-canonical-20261004"}
build=${M3_VERSION_BUILD:-"$root/.build/kernel-x86_64"}
bpftool=${M3_BPFTOOL:-"$root/.build/tools/s-bpftool/bpftool"}
baseline="$work/arena-baseline"
mkdir -p "$work" "$run"
clang --version > "$run/bpf-compiler.txt"
cc --version > "$run/fixture-compiler.txt"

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
cc -O2 -Wall -Wextra -Werror -I"$root/kernel/tools/lib" \
  "$root/tools/componentizer/migrate/add_btf_field.c" \
  -o "$work/add-btf-field" -l:libbpf.so.1 -lelf -lz
"$work/add-btf-field" "$baseline/pipe-arena.btf" pipe_buffer \
  pipe_buffer component_epoch 8 "$work/pipe-buffer-v2.btf" \
  > "$run/add-field.log"
sh "$root/tools/componentizer/migrate/build-version-pass.sh" "$work/version-pass"
"$work/version-pass" --elf "$baseline/vmlinux" --old-btf "$baseline/pipe-arena.btf" \
  --new-btf "$work/pipe-buffer-v2.btf" --old-type pipe_buffer \
  --new-type pipe_buffer --observe-field len \
  --owner-type pipe_inode_info \
  --component-manifest "$root/experiments/m3-components/manifest.json.gz" \
  --out "$work/pipe-buffer-upgrade.h" \
  --bpf-out "$work/gm-version-layout.h" \
  --llvm-out "$work/pipe-buffer-migration.bc" > "$run/versions.json"
llc -filetype=obj "$work/pipe-buffer-migration.bc" -o "$work/pipe-buffer-migration.o"

variant="$work/pipe-version-run"
mkdir -p "$variant/root"
cp -a "$baseline/root/." "$variant/root/"
cc -O2 -static -Wall -Wextra -Werror -pthread -D__EXPORTED_HEADERS__ \
  -I"$baseline/headers/include" -I"$root/kernel/tools/lib" \
  -I"$build/tools/bpf/resolve_btfids/libbpf/include" \
  -I"$root/experiments/g-migrate" \
  -I"$root/tools/componentizer/migrate" -I"$baseline/module" -I"$work" \
  "$root/experiments/m3-components/pipe-version-workload.c" \
  "$root/experiments/m3-components/version-publication.c" \
  "$root/tools/componentizer/migrate/relayout.c" \
  "$root/tools/componentizer/migrate/live_arena.c" \
  "$work/pipe-buffer-migration.o" \
  "$root/kernel/tools/bpf/bpftool/libbpf/libbpf.a" \
  -lelf -lz -lzstd -o "$variant/root/bin/g-pipe-version"
clang -target bpf -O2 -g -I"$work" -c "$root/tools/componentizer/migrate/version_provider.bpf.c" \
  -o "$variant/root/version-new.bpf.o"
clang -target bpf -O2 -g -DGM_PROVIDER_OLD -I"$work" -c "$root/tools/componentizer/migrate/version_provider.bpf.c" \
  -o "$variant/root/version-old.bpf.o"
"$bpftool" btf dump file "$baseline/vmlinux" format c > "$work/gm-vmlinux.h"
clang -target bpf -O2 -g -include "$work/gm-vmlinux.h" \
  -c "$root/tools/componentizer/migrate/root_call.bpf.c" \
  -o "$variant/root/version-caller.bpf.o"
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
python3 "$root/tools/componentizer/migrate/pipe_version_report.py" \
  --run "$run" --out "$work/pipe-version-check.md"
printf 'G_PIPE_VERSION_RUN=%s QEMU_RC=%s\n' "$run" "$rc"
