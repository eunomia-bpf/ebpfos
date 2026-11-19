"""Count the probe loads a verified body carries, from its own instruction stream.

A compiled definition dereferences an address it read out of kernel memory. The
verifier admits that dereference on one branch only -- a `SCALAR_VALUE` marked
`address_word` in a component load (`kernel/bpf/verifier.c:10257`) -- and marks
the access `probe_load`, which `fixups.c:970` rewrites from `BPF_LDX | BPF_MEM`
to `BPF_LDX | BPF_PROBE_MEM`. That rewrite is the branch's only visible trace
in a successful load: the verifier prints nothing for it, and the census's
`verification` text for a verified body is three lines of stats.

So the count comes from the rewritten stream itself, which
`tools.aot.export --dump-jited` keeps as `<output>/objects/<entry>.xlated`
(a raw array of `struct bpf_insn`, taken from `bpf_prog_info.xlated_prog_insns`
by `runtime/aot/export.h`). One `BPF_PROBE_MEM` load is one use of the branch.

What the count does and does not say. It counts *probe* loads, and every other
place that sets `probe_load` or increments `num_exentries` is a different
branch: the ordinary non-component path at `fixups.c:1018` rewrites every read
of a pointer-typed register, so a dump of a non-component load would count
those too. The census loads are component loads (`image_link.c:658` sets
`BPF_F_EBPFOS_COMPONENT` on every load), so in these dumps the only writer of
`probe_load` is the `address_word` branch.

A dump is only readable this way if its load carried the component flag. The
old `raw/verification-kvm` dumps (job 891) came from a `--dump-jited` image
path load, where `fixups.c:1018` rewrites *every* read of a pointer-typed
register, so `probe_reads` there counts that branch's output too; all eleven of
them reading 0 says those bodies read no pointer register, which is not a
statement about `address_word` at all. A census batch (`image_link.c:658` sets
`BPF_F_EBPFOS_COMPONENT`) is the only kind that answers the question.

One difference from a census run to keep in mind when comparing: the driver's
`--dump-jited` sets `verification_only` but not `rejection_log_level = 5`, as
`--verify-only` does (`runtime/aot/image_export.c:533-540`). A log level does
not decide a verdict, so a `status` compares between the two; the *text* of a
rejection need not, because it is collected at a different level.

usage: python3 experiments/usecases/component-composition/probe_loads.py \
    --objects DIR [DIR...] [--csv PATH]
"""
import argparse
import collections
import csv
import gzip
from pathlib import Path

# `struct bpf_insn.code` is class|size|mode.  BPF_LDX is 0x01; the sizes are
# B 0x10, H 0x08, W 0x00, DW 0x18; the modes are BPF_MEM 0x60,
# BPF_PROBE_MEM 0x20 (include/linux/filter.h:84) and BPF_PROBE_MEMSX 0x40
# (:87).  A plain load is 0x71/0x69/0x61/0x79, which is *not* a probe read --
# the first version of this file used exactly those and counted every
# ordinary load, 58 of them in a body that has few.
PROBE_READS = {0x31, 0x29, 0x21, 0x39,           # LDX | PROBE_MEM | B/H/W/DW
               0x51, 0x49, 0x41, 0x59}           # LDX | PROBE_MEMSX | B/H/W/DW
PLAIN_READS = {0x71, 0x69, 0x61, 0x79}           # LDX | MEM | B/H/W/DW


def stream(path):
    """The raw instruction bytes of one dump, gzipped or not."""
    raw = Path(path).read_bytes()
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)
    return raw


def count(body):
    """(instructions, probe reads) for one xlated stream."""
    if len(body) % 8:
        raise ValueError('a bpf_insn is 8 bytes; got %d' % len(body))
    codes = body[0::8]
    return len(codes), sum(1 for code in codes if code in PROBE_READS)


def survey(directories):
    """{entry: (instructions, probe reads)} for every dump in the directories."""
    found = {}
    for directory in directories:
        for path in sorted(Path(directory).glob('*.xlated*')):
            entry = path.name.split('.xlated')[0]
            found[entry] = count(stream(path))
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--objects', type=Path, nargs='+', required=True,
                        help='directories holding <entry>.xlated dumps')
    parser.add_argument('--csv', type=Path, help='write one row per body here')
    args = parser.parse_args()

    found = survey(args.objects)
    if not found:
        raise SystemExit('no *.xlated dumps under %s'
                         % ', '.join(map(str, args.objects)))
    with_probe = {entry: value for entry, value in found.items() if value[1]}
    total_probe = sum(value[1] for value in found.values())
    print(json_line(entries=len(found),
                    with_probe=len(with_probe),
                    probe_reads=total_probe,
                    instructions=sum(value[0] for value in found.values()),
                    histogram=dict(collections.Counter(
                        '0' if not value[1] else
                        '1' if value[1] == 1 else
                        '2-4' if value[1] <= 4 else '5+' for value in found.values()))))
    if args.csv:
        with args.csv.open('w', newline='') as stream_out:
            writer = csv.writer(stream_out)
            writer.writerow(['entry', 'instructions', 'probe_reads'])
            for entry in sorted(found):
                writer.writerow([entry, *found[entry]])
    return 0


def json_line(**fields):
    import json
    return json.dumps(fields, sort_keys=True)


if __name__ == '__main__':
    raise SystemExit(main())