"""Report retained native/livepatch/ftrace call samples."""
import csv
import gzip
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[3]


def report(a):
    r=a.out.resolve();out=a.report.resolve();out.mkdir(parents=True,exist_ok=True)
    rows=[];medians={};checksums=set()
    for path in sorted((r/'calls').glob('*-elapsed.gz')):
        label=path.name.removesuffix('-elapsed.gz');cycle,arm=label.split('-',1)
        times=list(map(int,gzip.decompress(path.read_bytes()).strip().split(b',')))
        values=list(map(int,gzip.decompress((r/'calls'/(label+'-checksums.gz')).read_bytes()).strip().split(b',')))
        if len(times)!=16 or len(values)!=16:raise RuntimeError('missing call samples')
        checksums.update(values)
        # The first two samples warm the same loaded caller/target pair.
        medians[cycle,arm]=statistics.median(times[2:])/131072
        for sample,elapsed in enumerate(times):rows.append(dict(cycle=cycle,arm=arm,sample=sample,
            calls=131072,elapsed_ns=elapsed,ns_per_call=elapsed/131072,checksum=values[sample],source=str(path.relative_to(ROOT))))
    if len(checksums)!=1:raise RuntimeError('native and replaced int_sqrt checksums differ')
    ratios={arm:statistics.median(medians[f'c{c:02d}',arm]/medians[f'c{c:02d}','native']for c in range(a.cycles))for arm in ['livepatch','trampoline']}
    with(out/'results.csv').open('w')as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    with(out/'summary.csv').open('w')as f:
        writer=csv.writer(f,lineterminator='\n');writer.writerow(['arm','median_ns_per_call','median_paired_ratio'])
        for arm in ['native','livepatch','trampoline']:writer.writerow([arm,statistics.median(medians[f'c{c:02d}',arm]for c in range(a.cycles)),ratios.get(arm,1)])
    (out/'config.json').write_text(json.dumps(dict(raw=str(r.relative_to(ROOT)),cycles=a.cycles,calls_per_sample=131072,samples=16,warm_samples_excluded=2,function='int_sqrt'),indent=2)+'\n')
    (out/'analysis.md').write_text(f'One real KVM guest measures the same exported Linux int_sqrt through native entry, upstream livepatch and an ftrace trampoline across {a.cycles} rotating cycles. Each cell loads a fresh identical caller, records 16 batches of 131,072 direct kernel calls and excludes the first two warm samples; every checksum agrees across arms. Median paired elapsed-per-call ratios are {ratios["livepatch"]:.4f} for livepatch and {ratios["trampoline"]:.4f} for the trampoline. Time includes the identical loop, XOR and two clock reads per batch; preemption is disabled during each batch, interrupts remain enabled, and no empty-loop subtraction or isolated instruction cost is claimed. This supplies a native per-call comparison; it establishes no eBPF cost or process-isolation result. Raw `{r.relative_to(ROOT)}/`; [sample CSV](results.csv), [summary CSV](summary.csv).\n')
