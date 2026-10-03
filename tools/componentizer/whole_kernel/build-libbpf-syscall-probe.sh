#!/bin/sh
set -eu

root=$(CDPATH= cd -- "$(dirname -- "$0")/../../.." && pwd)
out=${1:-"$root/.build/libbpf-syscall-probe"}
mkdir -p "$out"
exec 9>"$out/.build.lock"
flock -x 9
mkdir -p "$out/source" "$out/build"
cp -R "$root/kernel/tools/lib/bpf/." "$out/source/"

# libbpf probes global-data support with SOCKET_FILTER, which is unavailable
# in the CONFIG_NET=n BusyBox guest even though SYSCALL components support it.
python3 - "$out/source/features.c" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text()
start = source.index("static int probe_kern_global_data(")
end = source.index("static int probe_kern_btf(", start)
probe = source[start:end]
old_type = "BPF_PROG_TYPE_SOCKET_FILTER, NULL, \"GPL\", insns, insn_cnt, &prog_opts"
old_flags = ".prog_flags = token_fd ? BPF_F_TOKEN_FD : 0,"
if probe.count(old_type) != 1 or probe.count(old_flags) != 1:
    raise SystemExit("unsupported libbpf global-data probe")
probe = probe.replace(old_type,
                      "BPF_PROG_TYPE_SYSCALL, NULL, \"GPL\", insns, insn_cnt, &prog_opts")
probe = probe.replace(old_flags,
                      ".prog_flags = (token_fd ? BPF_F_TOKEN_FD : 0) | "
                      "BPF_F_SLEEPABLE | (1U << 10),")
path.write_text(source[:start] + probe + source[end:])
PY

srctree="$root/kernel" make -C "$out/source" building_out_of_srctree=1 \
  OUTPUT="$out/build/" -j2
test -f "$out/build/libbpf.a"
printf '%s\n' "$out/build/libbpf.a"
