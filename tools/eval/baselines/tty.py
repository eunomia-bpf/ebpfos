"""Report retained native/livepatch/ftrace TTY samples."""
import csv
import gzip
import io
import json
from pathlib import Path
import statistics
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from tools.common import write_csv_stream


def report(args):
    raw, out = args.out.resolve(), args.report.resolve()
    out.mkdir(parents=True, exist_ok=True)
    rows, jobs = [], {}
    for path in sorted((raw / 'tty').glob('*.csv.gz')):
        name = path.name.removesuffix('.csv.gz')
        records = list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
        for record in records:
            if 'mismatches' in record:
                if int(record['mismatches']) or int(record['syscall_errors']):
                    raise RuntimeError('TTY behaviour mismatch: ' + str(path))
                rows.append(dict(kind='correctness', cycle=name[:3], arm=name.split('-')[1],
                    metric='mismatches', value=record['mismatches'], source=str(path.relative_to(ROOT))))
            elif 'child_pid' in record:
                if int(record['wait_status']):
                    raise RuntimeError('TTY child failed: ' + str(path))
                if '-measure-' in name:
                    key = (name[:3], name.split('-')[1])
                    jobs[key] = jobs.get(key, 0) + int(record['cpu_ns'])
                for metric in ['cpu_ns', 'wall_ns']:
                    rows.append(dict(kind='job', cycle=name[:3], arm=name.split('-')[1],
                        metric=metric, value=record[metric], source=str(path.relative_to(ROOT))))
            else:
                if int(record['errno']):
                    raise RuntimeError('TTY module operation failed: ' + str(path))
                for metric in ['syscall_ns', 'completion_ns']:
                    if metric in record:
                        rows.append(dict(kind='switch', cycle=name[:3], arm=name.split('-')[1],
                            metric=record['operation'] + '_' + metric, value=record[metric], source=str(path.relative_to(ROOT))))
    ratios = {}
    for arm in ['livepatch', 'trampoline']:
        values = []
        for cycle in range(args.cycles):
            key = f'c{cycle:02d}'
            value = jobs[key, arm] / jobs[key, 'native']
            values.append(value)
            rows.append(dict(kind='paired_cycle', cycle=key, arm=arm,
                metric='worker_CPU_ratio', value=value, source=str(raw.relative_to(ROOT))))
        ratios[arm] = statistics.median(values)
        rows.append(dict(kind='summary', cycle='', arm=arm,
            metric='worker_CPU_ratio_median', value=ratios[arm], source=str(raw.relative_to(ROOT))))
    with (out / 'results.csv').open('w') as stream:
        write_csv_stream(stream, rows, ['kind', 'cycle', 'arm', 'metric', 'value', 'source'])
    (out / 'config.json').write_text(json.dumps(dict(image_build=str(args.image_build),
        cycles=args.cycles, repeats=args.repeats, raw=str(raw.relative_to(ROOT))), indent=2) + '\n')
    (out / 'analysis.md').write_text(f'One real KVM guest compares native Linux, upstream livepatch and an ftrace IP-redirection trampoline using the same unchanged TTY source and the same nine ioctl cases. Across {args.cycles} rotating cycles, median paired whole-worker CPU ratios are {ratios["livepatch"]:.4f} for livepatch and {ratios["trampoline"]:.4f} for the trampoline; these include startup and validation, and do not measure individual-call overhead. All recorded TTY cases and module operations pass, with restoration between arms. Livepatch transition completion and both module syscall durations remain separate in the table. This is a global baseline; no per-process result, matched eBPF comparison or confidence interval is claimed. Raw `{raw.relative_to(ROOT)}/`; [CSV](results.csv).\n')
