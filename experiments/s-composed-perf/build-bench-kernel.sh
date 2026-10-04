#!/bin/sh
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd)
source=$(realpath "${1:?kernel source snapshot required}")
build=$(realpath "${2:?existing minimal kernel output required}")
bpftool=$(realpath "${3:?bpftool executable required}")
shift 3
test "$#" -gt 0
bench=$root/.build/tools/s-kernel-bench
mkdir -p "$bench"
if [ -n "${S_ROUTE_KERNEL_REVISION:-}" ]; then
  # Update the L1 route and its gate without recopying Linux/builds.
  python3 - "$root" "$source" <<'PY'
import os, subprocess, sys
from pathlib import Path
root, source = map(Path, sys.argv[1:])
paths = ['kernel/ebpfos/function_route.c', 'include/linux/ebpfos_function_route.h',
         'kernel/ebpfos/component_graph.c', 'kernel/ebpfos/component_graph.h',
         'kernel/ebpfos/fops_route.c', 'kernel/ebpfos/bops_route.c',
         'kernel/ebpfos/mqops_route.c']
files = {path: subprocess.check_output(['git', '-C', str(root/'kernel'), 'show',
          os.environ['S_ROUTE_KERNEL_REVISION'] + ':' + path]) for path in paths}
for path, contents in files.items():
    (source/path).write_bytes(contents)
PY
fi
if [ "${S_ROUTE_DIRECT_FTRACE:-0}" = 1 ]; then
  # Regenerate every saved BTF route, including typed pointer/output contracts.
  # The caller supplies an owned source snapshot, as for the native timer.
  python3 - "$root" "$source" "$bench" <<'PY'
import json, os, subprocess, sys
from pathlib import Path
root, source, bench = map(Path, sys.argv[1:])
manifest = Path(os.environ['S_ROUTE_MANIFEST']).resolve()
generator = os.environ.get('S_ROUTE_GENERATOR', str(root/'tools/componentizer/function_route/generate.py'))
command = [sys.executable, generator,
           '--from-manifest', str(manifest), '--direct-ftrace',
           '--output', str(source/'kernel/ebpfos/function_stubs_generated.c')]
for variable, option in [('S_ROUTE_OUTPUT_CONTRACTS', '--output-contracts'),
                         ('S_ROUTE_IDENTITY_CONTRACTS', '--identity-contracts'),
                         ('S_ROUTE_POINTER_REFINEMENTS', '--pointer-refinements'),
                         ('S_ROUTE_FIELD_CONTRACTS', '--field-contracts')]:
    if os.environ.get(variable):
        command += [option, str(Path(os.environ[variable]).resolve())]
command += list(json.loads(manifest.read_text()))
with (bench/'direct-stubs.log').open('w') as log:
    subprocess.run(command, check=True, stdout=log, stderr=subprocess.STDOUT)
PY
fi
# Restored snapshots can carry timestamps older than the previous variant's
# objects. Refresh the small L1 directory so Kbuild cannot reuse that variant.
python3 - "$source" <<'PY'
from pathlib import Path
import sys
for path in (Path(sys.argv[1])/'kernel/ebpfos').iterdir():
    if path.suffix in ('.c', '.h', '.S'):
        path.touch()
PY
python3 "$root/experiments/s-composed-perf/generate-bench.py" --vmlinux "$build/vmlinux" \
  --bpftool "$bpftool" --out "$bench/s-bench.c" "$@"
printf '%s\n' 'obj-y := s-bench.o' "ccflags-y := -I$root/experiments/s-composed-perf" > "$bench/Makefile"
make -C "$source" O="$build" LLVM=1 M="$bench" s-bench.o > "$bench/build.log" 2>&1
# The existing minimal x86 variant's archive list; override for other builds.
objects=${S_KERNEL_LINK_OBJECTS:-'built-in.a lib/lib.a arch/x86/lib/lib.a'}
make -C "$source" O="$build" LLVM=1 -j4 \
  KBUILD_VMLINUX_OBJS="$objects $bench/s-bench.o" bzImage > "$bench/image-build.log" 2>&1
