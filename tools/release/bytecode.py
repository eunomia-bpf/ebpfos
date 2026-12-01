"""Cut the whole image of a build tree into the plan that `ebpfos vm --publish-image` loads.

The plan is the eBPF form of the image: one object per definition (gzip level 1, read by the
loader through zlib), one load plan per shard, and plan.json with the counts. It reuses the
export batches and exclusions of tools.eval.live_transaction; a plan line names `verified`
for a definition the verification census accepted and `trusted` for every other one.
"""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import gzip
import json
from pathlib import Path
import shutil

KERNEL = 'c6426300d83284b1a41d6fc039ca20944912e017'


def accepted(census):
    names = set()
    for path in sorted(Path(census).glob('batch-*/objects/verifications.json')):
        names.update(row['function'] for row in json.loads(path.read_text()) if row['status'] == 'verified')
    return names


def pack(item):
    source, target = item
    with open(source, 'rb') as stream, open(target, 'wb') as output:
        with gzip.GzipFile(filename='', mode='wb', fileobj=output, compresslevel=1, mtime=0) as packed:
            shutil.copyfileobj(stream, packed)


def build(tree, census, out, hangs=()):
    from tools.aot.prepare import plan_inputs
    from tools.eval.live_transaction import EXCLUDED, batches
    out = Path(out)
    out.mkdir(parents=True)
    verified = accepted(census)
    work, shards, tiers = {}, [], Counter()
    for label, lines, files in batches(Path(tree)):
        rows = []
        for line in lines:
            fields = line.split('\t')
            if fields[2] in hangs:
                continue
            fields[3] = 'verified' if fields[2] in verified else 'trusted'
            tiers[fields[3]] += 1
            rows.append('\t'.join(fields))
        (out/('shard-'+label.removeprefix('batch-')+'.tsv')).write_text('\n'.join(rows)+'\n')
        shards.append(dict(plan='shard-'+label.removeprefix('batch-')+'.tsv', definitions=len(rows)))
        work.update({name: files[name] for name in plan_inputs(rows)})
    jobs = [(path, out/name) for name, path in work.items()]
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(lambda job: pack(job) if job[1].name.startswith('object-') else shutil.copyfile(*job), jobs))
    summary = dict(kernel_source=KERNEL, shards=shards, definitions=sum(s['definitions'] for s in shards),
                   tiers=dict(tiers), objects=sum(1 for _, t in jobs if t.name.startswith('object-')),
                   left_out={key: len(value) for key, value in EXCLUDED.items()}, hangs_left_out=len(hangs))
    (out/'plan.json').write_text(json.dumps(summary, indent=1)+'\n')
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--tree', type=Path, required=True)
    parser.add_argument('--census', type=Path, required=True, help='verification census whose accepted definitions load at the verified tier')
    parser.add_argument('--hangs', type=Path, help='file of definitions that hang the Native kernel when published')
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.tree, args.census, args.out,
                           set(args.hangs.read_text().split()) if args.hangs else ()), indent=1))


if __name__ == '__main__':
    main()
