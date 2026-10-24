#!/usr/bin/env python3
"""Keep CPU demand, throughput growth and algorithm gains distinct."""
import argparse
import csv
import gzip
import io
import json
import math
from fractions import Fraction as F
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
ARMS = ['original', 'selected', 'native-original', 'native-candidate']
PAIRS = [('original', 'native-original'), ('selected', 'native-candidate')]
WORKERS = [1, 2, 4, 8, 16]

def record(path):
    return json.loads(gzip.decompress(path.read_bytes()))

def table(path):
    return list(csv.DictReader(gzip.open(path, 'rt')))

def tails(values, prefix):
    ordered = sorted(values)
    n = len(ordered)
    return {prefix + '_median': float((ordered[(n-1)//2] + ordered[n//2])/2),
            prefix + '_p05': float(ordered[math.ceil(.05*n)-1]),
            prefix + '_p95': float(ordered[math.ceil(.95*n)-1])}

def build(raw):
    plan = record(raw / 'plan.json.gz')
    rows = []
    paired = 0
    for copy in [1, 2]:
        batches = table(raw / f'inputs/heldout-{copy}/batches.csv.gz')
        cells = {}
        for arm in ARMS:
            for workers in WORKERS:
                part = sorted((r for r in batches if r['stage']=='timed'
                               and r['arm']==arm and int(r['workers'])==workers),
                              key=lambda r:(int(r['block']),int(r['replay'])))
                assert len(part)==96
                cells[arm, workers] = part
                for clock, field in [('task-clock','task_clock_ns'),('wall','batch_ns')]:
                    total = sum(int(r[field]) for r in part)
                    rows.append(dict(kind='price', copy=copy, workers=workers,
                        arm=arm, clock=clock, batches=len(part), jobs=96*workers,
                        total_ns=total, mean_ns_per_job=float(F(total,96*workers)),
                        scope='wall/job is reciprocal aggregate throughput, not individual latency'))
        for workers in WORKERS:
            cpu = {arm:[int(r['task_clock_ns']) for r in cells[arm,workers]] for arm in ARMS}
            for arm, native in PAIRS:
                left, right = cpu[arm], cpu[native]
                signed = [F(a-b,workers) for a,b in zip(left,right)]
                rows.append(dict(kind='matched_cost', copy=copy, workers=workers,
                    arm=arm, native=native, clock='task-clock', paired_windows=96,
                    ratio_of_sums=float(F(sum(left),sum(right))),
                    excess_mean_ns_per_job=float(F(sum(left)-sum(right),96*workers)),
                    nonpositive_pairs=sum(x<=0 for x in signed),
                    **tails([F(a,b)for a,b in zip(left,right)],'ratio'),
                    **tails(signed,'excess_ns_per_job'),
                    scope='whole-job compiled minus its own native algorithm; no isolated call attribution'))
            co, cs, no, ns = [sum(cpu[arm]) for arm in ARMS]
            compiled_gain = F(co-cs,96*workers)
            native_gain = F(no-ns,96*workers)
            reduction = F((co-no)-(cs-ns),96*workers)
            assert compiled_gain == native_gain + reduction
            c = [F(a-b,workers)for a,b in zip(cpu['original'],cpu['selected'])]
            n = [F(a-b,workers)for a,b in zip(cpu['native-original'],cpu['native-candidate'])]
            e = [a-b for a,b in zip(c,n)]
            rows.append(dict(kind='benefit_decomposition', copy=copy, workers=workers,
                clock='task-clock', paired_windows=96,
                original_compiled_ns_per_job=float(F(co,96*workers)),
                candidate_compiled_ns_per_job=float(F(cs,96*workers)),
                original_native_ns_per_job=float(F(no,96*workers)),
                candidate_native_ns_per_job=float(F(ns,96*workers)),
                compiled_gain_ns_per_job=float(compiled_gain),
                native_gain_ns_per_job=float(native_gain),
                excess_reduction_ns_per_job=float(reduction),
                compiled_gain_percent=float(100*F(co-cs,co)),
                native_gain_percent=float(100*F(no-ns,no)),
                mean_identity_residual_ns=0,
                **tails(c,'compiled_gain_ns'), **tails(n,'native_gain_ns'),
                **tails(e,'excess_reduction_ns'),
                scope='mean compiled gain = mean native gain + reduction in mean excess CPU; separate medians are not additive; descriptive arithmetic, no agent credit'))
        for lower, upper in plan['intervals']:
            for arm, native in PAIRS:
                for clock, field in [('task-clock','task_clock_ns'),('wall','batch_ns')]:
                    low, high = cells[arm,lower], cells[arm,upper]
                    nl, nh = cells[native,lower], cells[native,upper]
                    a,b,c,d = [sum(int(r[field])for r in part)for part in [low,high,nl,nh]]
                    cg = F(lower*b,upper*a) if clock=='task-clock' else F(upper*a,lower*b)
                    ng = F(lower*d,upper*c) if clock=='task-clock' else F(upper*c,lower*d)
                    growth = F(b*c,d*a)
                    windows = [F(int(h[field])*int(n0[field]),int(n1[field])*int(l[field]))
                               for l,h,n0,n1 in zip(low,high,nl,nh)]
                    paired += len(windows)
                    rows.append(dict(kind='matched_scaling', copy=copy, clock=clock,
                        arm=arm, native=native, lower_callers=lower, upper_callers=upper,
                        compiled_growth=float(cg), native_growth=float(ng),
                        overhead_growth=float(growth), paired_windows=len(windows),
                        **tails(windows,'overhead_growth'),
                        scope=('CPU/job growth' if clock=='task-clock' else 'aggregate jobs/second growth')
                              +'; sequential population windows; paired labels are empirical, not concurrent controls'))
    for metric,value in dict(price_cells=80,matched_cost_cells=20,decomposition_cells=10,
        scaling_cells=24,paired_scaling_windows=paired,source_KVM_guests=2,
        source_checked_Git_outputs=23936,source_compiled_provider_requests=50959744,
        new_KVM_boots=0,new_agent_decisions=0,new_savings_credit_ns=0).items():
        rows.append(dict(kind='count',metric=metric,value=value))
    return rows

def paragraph(rows, raw):
    def span(kind, field, arm=None, clock=None):
        part=[r for r in rows if r['kind']==kind and (arm is None or r.get('arm')==arm)
              and (clock is None or r.get('clock')==clock)]
        if kind=='matched_scaling':part=[r for r in part if r['lower_callers']==8 and r['upper_callers']==16]
        else:part=[r for r in part if r['workers']in[8,16]]
        v=[float(r[field])for r in part]
        return f'{min(v):.3f}–{max(v):.3f}'
    excess=[r['excess_mean_ns_per_job']/1e6 for r in rows if r['kind']=='matched_cost'
            and r['arm']=='selected' and r['workers']in[8,16]]
    gains={key:[r[key]/1e6 for r in rows if r['kind']=='benefit_decomposition' and r['workers']in[8,16]] for key in ['compiled_gain_ns_per_job','native_gain_ns_per_job','excess_reduction_ns_per_job']}
    def ms(key):
        values=gains[key];return f'{min(values):.3f}–{max(values):.3f}'
    return (f'Held-out Git: doubling callers from eight to sixteen on eight CPUs changes candidate throughput by '
        f'{span("matched_scaling","compiled_growth","selected","wall")}x compiled/'
        f'{span("matched_scaling","native_growth","selected","wall")}x matched native. '
        f'Candidate CPU/job overhead changes by {span("matched_scaling","overhead_growth","selected","task-clock")}x; '
        f'added CPU is {min(excess):.3f}–{max(excess):.3f} ms/job at 8/16 callers. '
        f'Mean compiled savings are {ms("compiled_gain_ns_per_job")} ms/job: native algorithm gains '
        f'{ms("native_gain_ns_per_job")} ms/job plus reduced excess CPU {ms("excess_reduction_ns_per_job")} ms/job, reconciled separately in each cell. '
        'CSV separates both matched algorithms, all five caller counts '
        'and 1→8/8→16/1→16 growth. Mean compiled gain equals native gain plus the reduction in excess CPU; '
        'separate medians are not additive. These complete-job differences include provider/process/test-API costs. '
        'Sequential population stages and empirical paired tails do not establish a causal density effect; task-clock can include host descheduling. '
        'Two retained KVM guests checked 23,936 outputs and 50,959,744 compiled requests. No new execution, decision or savings credit. '
        'Generic verifier extensions/cap 2,048 versus upstream 256 remain; isolated CRC-call and whole compiled-kernel costs are unmeasured. '
        f'[CSV](results.csv); raw `{raw.relative_to(ROOT)if raw.is_relative_to(ROOT)else raw}/`.\n')

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw',type=Path)
    parser.add_argument('--report-dir',type=Path,default=HERE)
    args=parser.parse_args()
    rows=build(args.raw)
    args.report_dir.mkdir(parents=True,exist_ok=True)
    fields=list(dict.fromkeys(k for row in rows for k in row))
    stream=io.StringIO(newline='')
    writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n')
    writer.writeheader();writer.writerows(rows)
    data=stream.getvalue().encode();assert len(data)<=1_000_000
    text=paragraph(rows,args.raw)
    (args.report_dir/'results.csv').write_bytes(data)
    (args.report_dir/'analysis.md').write_text(text)
    (args.raw/'report.csv.gz').write_bytes(gzip.compress(data))
    (args.raw/'analysis.md.gz').write_bytes(gzip.compress(text.encode()))

if __name__=='__main__':
    main()
