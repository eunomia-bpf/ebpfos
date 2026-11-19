"""Report retained upstream sched_ext workload samples."""
import gzip
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def report(a):
    r=a.out.resolve();out=a.report.resolve();out.mkdir(parents=True,exist_ok=True)
    import csv, io, statistics
    rows = []; costs = {};known_digests=set()
    for path in sorted((r / 'sched-ext').glob('*-job.csv.gz')):
        name = path.name.removesuffix('-job.csv.gz');cycle, arm = name.split('-', 1)
        row = next(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
        if int(row['wait_status']):raise RuntimeError('scheduler workload failed: ' + name)
        expected = 'enabled' if arm == 'sched_ext' else 'disabled'
        state = gzip.decompress((r / 'sched-ext' / (name + '-state.gz')).read_bytes()).decode().strip()
        if state != expected:raise RuntimeError('unexpected scheduler state: ' + state)
        digests = gzip.decompress((r / 'sched-ext' / (name + '-digests.gz')).read_bytes()).splitlines()
        if len(digests) != 32 or len(set(digests)) != 1:raise RuntimeError('incomplete/mismatched digest workload')
        known_digests.update(digests)
        costs[cycle, arm] = int(row['wall_ns'])
        for metric in ['wall_ns', 'cpu_ns']:
            rows.append(dict(cycle=cycle, arm=arm, metric=metric, value=row[metric], source=str(path.relative_to(ROOT))))
    if len(known_digests)!=1:raise RuntimeError('digest differs between workload arms')
    ratios = []
    for cycle in range(6):
        key = f'c{cycle:02d}';ratio = costs[key, 'sched_ext'] / costs[key, 'native'];ratios.append(ratio)
        rows.append(dict(cycle=key, arm='sched_ext', metric='wall_ratio', value=ratio, source=str(r.relative_to(ROOT))))
    with (out / 'results.csv').open('w') as stream:
        writer = csv.DictWriter(stream, fieldnames=['cycle', 'arm', 'metric', 'value', 'source'], lineterminator='\n');writer.writeheader();writer.writerows(rows)
    (out / 'config.json').write_text(json.dumps(dict(raw=str(r.relative_to(ROOT)), cycles=6,
        source=str(a.source), requested_config=['SCHED_CLASS_EXT=y','CGROUPS=y','CGROUP_SCHED=y']), indent=2) + '\n')
    (out / 'analysis.md').write_text(f'One real KVM guest runs the upstream scx_simple weighted-vtime policy and native Linux scheduling in six alternating paired cycles. Each arm runs eight workers hashing a 16 MiB file four times; all 384 digest outputs match and scheduler-state readback confirms every attach and restoration. Median paired workload wall-time ratio is {statistics.median(ratios):.4f}; this is a workload result, with no individual-call overhead, switch-latency or process-isolation claim. This separately configured image enables SCHED_CLASS_EXT and cgroup scheduling required by the upstream loader; it does not change the canonical census image. Raw `{r.relative_to(ROOT)}/`; [CSV](results.csv).\n')
