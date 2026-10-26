#!/usr/bin/env python3
"""Summarize retained baseline windows without mixing their timing scopes."""
import argparse
import csv
from pathlib import Path
import statistics


def records(path):
    with path.open()as stream:return list(csv.DictReader(stream))


def summarize(calls, tty, sched):
    result=[]
    def add(arm,metric,values,unit,scope,source):
        result.append(dict(arm=arm,metric=metric,samples=len(values),median=statistics.median(values),
            minimum=min(values),maximum=max(values),unit=unit,scope=scope,source=str(source)))
    call_rows=records(calls/'results.csv')
    for arm in ['native','livepatch','trampoline']:
        by_cycle={}
        for row in call_rows:
            if row['arm']==arm and int(row['sample'])>=2:
                by_cycle.setdefault(row['cycle'],[]).append(float(row['ns_per_call']))
        add(arm,'kernel_call_loop',list(map(statistics.median,by_cycle.values())),'ns/call',
            'one KVM guest; 9 rotating cycles; common loop included',calls/'results.csv')
    tty_rows=records(tty/'results.csv')
    for arm in ['livepatch','trampoline']:
        ratios=[float(r['value'])for r in tty_rows if r['kind']=='paired_cycle'and r['arm']==arm]
        add(arm,'TTY_worker_CPU_ratio',ratios,'ratio to native',
            'whole worker; startup and ioctl validation included',tty/'results.csv')
        metrics=['install_syscall_ns','install_completion_ns','disable_syscall_ns','disable_completion_ns','unload_syscall_ns']if arm=='livepatch'else['load-trampoline_syscall_ns','unload_syscall_ns']
        for metric in metrics:
            values=[int(r['value'])/1_000_000 for r in tty_rows if r['kind']=='switch'and r['arm']==arm and r['metric']==metric]
            add(arm,metric.removesuffix('_ns'),values,'ms',
                'module operations; completion includes polling and scheduling'if 'completion'in metric else'module syscall; includes preparation',tty/'results.csv')
    ratios=[float(r['value'])for r in records(sched/'results.csv')if r['metric']=='wall_ratio']
    add('sched_ext','SHA256_workload_wall_ratio',ratios,'ratio to native',
        'separate cgroup-enabled image; 8 workers; 32 hashes per arm',sched/'results.csv')
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ['calls','tty','sched','out']:parser.add_argument('--'+key,type=Path,required=True)
    args=parser.parse_args();rows=summarize(args.calls,args.tty,args.sched)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('w')as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    print(f'{len(rows)} scoped baseline metrics; compiler calls 0; KVM calls 0')


if __name__=='__main__':main()
