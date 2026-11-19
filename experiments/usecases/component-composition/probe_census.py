"""Measure, on every census batch, how many verified bodies use the address_word branch.

The branch (`kernel/bpf/verifier.c:10257`) prints nothing on a successful
load; its only trace is `fixups.c:970` rewriting the access it admitted from
`BPF_LDX | BPF_MEM` to `BPF_LDX | BPF_PROBE_MEM`. So the count comes from each
body's rewritten stream, which `tools.aot.export --dump-jited` keeps, read by
`probe_loads.py`.

Why a sample per batch and not everything. The census itself loads ~1,993
objects per guest, but with `--dump-jited` a guest in this tree dies around
object 235 (worker `signal 9`, or stalls on one object), so a subset per
guest is what completes. Each subset is taken by **stride** over the batch's
`image.tsv`, not by taking the first N names: a name-ordering prefix is one
region of the symbol table, and the first sample taken that way read 0 probe
loads for a reason that would have looked like a result (constant-address
bodies). Same guest options as the census itself: `native.bzImage`, 6,144 MiB,
4 load jobs, 60 load CPU-seconds.

The tree's rung does not matter here: the census loads against
`inputs/native.bzImage`, so a rung switch cannot change what this measures.

usage: python3 experiments/usecases/component-composition/probe_census.py \
    --tree TREE --census CENSUS_DIR --out RAW_DIR [--per-batch 60] [--batches 0-17]
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from probe_loads import survey  # noqa: E402


def plan_range(text):
    """'0-17' or '3,7,9' -> the batch indices to run."""
    chosen = []
    for part in text.split(','):
        if '-' in part:
            first, last = map(int, part.split('-'))
            chosen.extend(range(first, last + 1))
        else:
            chosen.append(int(part))
    return chosen


def subset(census, batch, count):
    """A stride sample of one batch: (files.json, pools.json, plan length)."""
    files = json.loads((census/batch/'files.json').read_text())
    plan = [line.split('\t') for line in (census/batch/'image.tsv').read_text().splitlines()]
    step = max(1, len(plan)//count)
    chosen = list(range(0, len(plan), step))[:count]
    keep = [plan[index] for index in chosen]
    names = {row[0] for row in keep} | {row[4] for row in keep}
    out = census/'probe-sample'/batch
    out.mkdir(parents=True, exist_ok=True)
    (out/'image.tsv').write_text(''.join('\t'.join(row)+'\n' for row in keep))
    # files.json names every guest input; image.tsv is one of them, and the
    # loader resolves the plan's relative names beside the plan.
    subset_files = {name: path for name, path in files.items()
                    if name in names or name == 'field-authority.tsv'}
    subset_files['image.tsv'] = str((out/'image.tsv').resolve())
    (out/'files.json').write_text(json.dumps(subset_files, indent=1)+'\n')
    # Constant pools are keyed by the plan line's index in the ORIGINAL batch
    # ('entry-<original index>', tools/aot/export.py's plan loop), so a subset
    # must name each kept object by where it sat in the batch it came from --
    # not by its position in the subset.
    pools = json.loads((census/batch/'pools.json').read_text())
    subset_pools = {'entry-%d' % index: pools['entry-%d' % index]
                    for index in chosen if 'entry-%d' % index in pools}
    (out/'pools.json').write_text(json.dumps(subset_pools, indent=1)+'\n')
    return out/'files.json', out/'pools.json', len(keep)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--census', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--per-batch', type=int, default=60)
    parser.add_argument('--batches', default='0-17')
    parser.add_argument('--memory-mib', type=int, default=6144)
    parser.add_argument('--load-cpu-seconds', type=int, default=60)
    args = parser.parse_args()

    tree = args.tree.resolve()
    census = args.census.resolve()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows, failures = [], []
    for index in plan_range(args.batches):
        batch = 'batch-%03d' % index
        if not (census/batch/'image.tsv').is_file():
            failures.append(dict(batch=batch, why='no image.tsv'))
            continue
        files, pools, planned = subset(census, batch, args.per_batch)
        target = out/batch
        argv = [sys.executable, '-m', 'tools.aot.export',
                '--files', str(files), '--driver', str(tree/'inputs/exporter/image_export'),
                '--kernel-image', str(tree/'inputs/native.bzImage'),
                '--run', str(target/'guest'), '--output', str(target/'objects'),
                '--native', str(tree/'inputs/native.o'),
                '--objtool', str(tree/'build/tools/objtool/objtool'),
                '--config', str(tree/'kernel.config'),
                '--source-config', str(tree/'kernel.config'),
                '--memory-mib', str(args.memory_mib),
                '--timeout-seconds', '900', '--load-jobs', '4',
                '--constant-pools', str(pools),
                '--dump-jited', '--load-cpu-seconds', str(args.load_cpu_seconds)]
        result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True)
        (target/'export.log').write_text(result.stdout + result.stderr)
        dumps = sorted(target.glob('guest/completed-load-*/run/objects'))
        if not dumps:
            failures.append(dict(batch=batch, planned=planned, rc=result.returncode,
                                 dumps=len(dumps)))
            print(json.dumps(failures[-1]), flush=True)
            continue
        found = survey([dumps[-1]])
        # The verdicts are the guest's own; the sample's denominators come
        # from them, never from the dump count alone.
        verdicts = json.loads((target/'objects'/"verifications.json").read_text()) \
            if (target/'objects'/'verifications.json').is_file() else []
        # The dumps are named by the guest's own entry label; the verdicts
        # name the function. The plan row carries both, so the join goes
        # through it, one index for both sides.
        planned_rows = [line.split('\t') for line in
                        (census/'probe-sample'/batch/'image.tsv').read_text().splitlines()]
        # (object, function) is unique per plan row; a function name alone is
        # not, since one name can be compiled into more than one object.
        label_of = {(row[0], row[1]): 'entry-%d' % index
                    for index, row in enumerate(planned_rows)}
        status = {}
        for entry in verdicts:
            key = (entry['object'], entry['program'])
            status[label_of.get(key, entry['program'])] = entry['status']
        with_probe = sorted(name for name, value in found.items() if value[1])
        rows.append(dict(batch=batch, planned=planned, dumps=len(found),
                         verified=sum(1 for name in found if status.get(name) == 'verified'),
                         rejected=sum(1 for name in found if status.get(name) == 'rejected'),
                         with_probe=len(with_probe),
                         probe_reads=sum(value[1] for value in found.values()),
                         probe_bodies=with_probe))
        print(json.dumps({k: v for k, v in rows[-1].items() if k != 'probe_bodies'}),
              flush=True)
    (out/'probe-census.json').write_text(json.dumps(dict(rows=rows, failures=failures), indent=1)+'\n')
    print(json.dumps(dict(batches=len(rows), failures=len(failures),
                          dumps=sum(row['dumps'] for row in rows),
                          verified=sum(row['verified'] for row in rows),
                          with_probe=sum(row['with_probe'] for row in rows))))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())