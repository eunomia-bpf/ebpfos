# SPDX-License-Identifier: GPL-2.0-only
set -eu
exec 2>/output/launch.err
export PYTHONHOME=/usr PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/
b=/bin/busybox
py=/usr/bin/python3.12
$b cat /sys/kernel/notes > /output/kernel.notes
$b cat /sys/kernel/btf/vmlinux > /output/kernel.btf
"$py" -c 'from pathlib import Path
assert Path("/output/kernel.notes").read_bytes() == Path("/expected.notes").read_bytes()'
$b mount -t bpf bpf /sys/fs/bpf
echo 1 > /proc/sys/net/core/bpf_jit_kallsyms
ebpfos() { "$py" -c 'from runtime.cli import main; raise SystemExit(main())' "$@"; }

# Keep one thread alive for the three intervals, including both transitions.
"$py" -c '
import os
from pathlib import Path
import time
for phase in ("before", "active", "after"):
    prefix = Path("/output", phase)
    while not prefix.with_suffix(".go").exists():
        time.sleep(.01)
    value = 0
    for i in range(48):
        time.sleep(.003)
        value += sum(range(200000))
    prefix.with_suffix(".done").write_text(f"{os.getpid()} {i+1} {value}")
while not Path("/finish").exists():
    time.sleep(.01)' &
target=$!
echo "$target" > /output/target
native=$($b awk '$3=="__accumulate_pelt_segments" {print $1}' /proc/kallsyms)
test -n "$native"
body=$($b printf '%x' "$((0x$native + 7))")
se=$($b awk '$3=="__update_load_avg_se" {print $1}' /proc/kallsyms)
rq=$($b awk '$3=="__update_load_avg_cfs_rq" {print $1}' /proc/kallsyms)
test -n "$se" && test -n "$rq"
se=$($b printf '%x' "$((0x$se + 0x180))")
rq=$($b printf '%x' "$((0x$rq + 0x18b))")
echo "$body $se $rq" > /output/sites

exercise() {
    prefix=/output/$1
    ebpfos list > "$prefix.list"
    set -- -e "mem:0x$body:x" -e "mem:0x$se:x" -e "mem:0x$rq:x"
    if [ "$prefix" = /output/active ]; then
        jit=$("$py" -c '
import json
from pathlib import Path
from runtime.measure.host_contention import guest_program_snapshot
active, = json.loads(Path("/output/active.list").read_text())
# The rule ID names the selector. Resolve the function independently.
import re
pattern = r"([0-9a-f]+) [tT] (bpf_prog_[0-9a-f]{16}___accumulate_pelt_segments)\b"
(address, symbol), = re.findall(pattern, Path("/proc/kallsyms").read_text())
entry = int(address, 16)
snapshot = guest_program_snapshot(jit_details=True)
assert not snapshot["errors"]
program, = (p for p in snapshot["programs"] if p.get("jited_ksyms") == [entry])
assert program["id"] != active["kernel"]["program_id"]
Path("/output/program.json").write_text(json.dumps(dict(id=program["id"], entry=entry, symbol=symbol)))
print(format(entry, "x"))')
        set -- "$@" -e "mem:0x$jit:x"
    fi
    /perf record -q -p "$target" -g -c 1 -o "$prefix.data" "$@" -- $b sh -ec '
        echo 1 > "$1.go"
        for i in $(/bin/busybox seq 1 200); do
            if test -s "$1.done"; then exit 0; fi
            /bin/busybox sleep .05
        done
        exit 1' sh "$prefix"
    test -s "$prefix.done"
    /perf script -i "$prefix.data" > "$prefix.samples"
}
exercise before
ebpfos publish /pelt --policy safe --library /libcomponent.so --scope pid --pid "$target" > /output/publish
exercise active
ebpfos rollback > /output/rollback
exercise after
echo 1 > /finish
wait "$target"
