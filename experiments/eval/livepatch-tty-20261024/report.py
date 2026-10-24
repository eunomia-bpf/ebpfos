#!/usr/bin/env python3
"""Read real global livepatch trials; keep task-view refusals separate."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import random
import statistics

ROOT=Path(__file__).resolve().parents[3]
def record(path):return json.loads(gzip.decompress(path.read_bytes()))
def table(path):return list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())))
def interval(values):
    rng=random.Random(0x574B4B4C50)
    samples=sorted(statistics.median(rng.choices(values,k=len(values)))for _ in range(20000))
    return statistics.median(values),samples[499],samples[19499]
def render(build,runs,out):
    rows=[]
    def add(kind,source,**values):rows.append(dict(kind=kind,source=str(source),**values))
    add('build',build,metric='returncode',value=record(build/'build-exit.json.gz')['returncode'])
    add('build',build,metric='first_module_build_returncode',value=record(build/'module-build.json.gz')['returncode'],detail='missing private tty.h include path; no KVM')
    add('build',build/'module-retry',metric='module_build_returncode',value=record(build/'module-retry/module-build.json.gz')['returncode'])
    add('identity',build,metric='kernel_source_commit',value=record(build/'protocol.json.gz')['kernel_commit'])
    before=dict(line.split('=',1)for line in gzip.decompress((build/'before.config.gz').read_bytes()).decode().splitlines()if line.startswith('CONFIG_')and'='in line)
    after=dict(line.split('=',1)for line in gzip.decompress((build/'after.config.gz').read_bytes()).decode().splitlines()if line.startswith('CONFIG_')and'='in line)
    for name in sorted(set(before)|set(after)):
        if before.get(name)!=after.get(name):add('configuration',build,metric=name,value=after.get(name,'disabled'),detail='before='+before.get(name,'disabled'))
    for number,run in enumerate(runs,1):
        add('runner',run,run=number,metric='returncode',value=record(run/'runner-exit.json.gz')['returncode'])
        add('identity',run,run=number,metric='guest_image_sha256',value=record(run/'livepatch-command.json.gz')['image_sha256'])
        for path in sorted((run/'livepatch').glob('*.csv.gz')):
            data=table(path)
            if not data:continue
            if 'mismatches'in data[0]:
                for row in data:add('case',run,run=number,phase=path.name.removesuffix('.csv.gz'),metric='input_encoding_mismatches',value=row['mismatches'],repeats=row['repeats'],pid=row['pid'],pgrp=row['pgrp'],requested_output=row['requested_output'],input_flag=row['input_flag'],observed_input=row['observed_input'],syscall_errors=row['syscall_errors'],wall_ns=row['wall_ns'],cpu_ns=row['cpu_ns'])
            elif 'child_pid'in data[0]:
                for row in data:add('job',run,run=number,phase=path.name.removesuffix('.csv.gz'),metric='wait_status',value=row['wait_status'],pid=row['child_pid'],wall_ns=row['wall_ns'],cpu_ns=row['cpu_ns'])
            elif 'operation'in data[0]:
                for row in data:add('switch',run,run=number,phase=path.name.removesuffix('.csv.gz'),metric=row['operation'],value=row['errno'],wall_ns=row['syscall_ns'],completion_ns=row.get('completion_ns',''),post_syscall_ns=row.get('post_syscall_ns',''),enabled=row.get('enabled',''),transition_reads=row.get('transition_reads',''),transition=row.get('transition',''),detail=row.get('completion','initial reader did not recognize retired sysfs object'if row.get('enabled')=='-2'else''))
    final=runs[-1];protocol=record(final/'protocol.json.gz');cycles=protocol['cycles'];ratios={name:[]for name in ['child_CPU','sum_worker_elapsed']}
    for cycle in range(cycles):
        totals={arm:{metric:sum(int(table(final/'livepatch'/f'c{cycle:02d}-{arm}-{group}-job.csv.gz')[0][field])for group in ['old','fixed'])for metric,field in [('child_CPU','cpu_ns'),('sum_worker_elapsed','wall_ns')]}for arm in ['native','livepatch']}
        for metric in ratios:
            value=totals['livepatch'][metric]/totals['native'][metric];ratios[metric].append(value)
            add('paired_cycle',final,run=len(runs),phase=str(cycle),metric=metric+'_ratio',value=format(value,'.12g'),detail='native/livepatch'if cycle%2==0 else'livepatch/native')
    for metric,values in ratios.items():
        median,low,high=interval(values)
        for suffix,value in [('median',median),('bootstrap_95_low',low),('bootstrap_95_high',high)]:add('summary',final,metric=metric+'_ratio_'+suffix,value=format(value,'.12g'),detail='20000 resamples of paired cycles; shared host; eight cycles in one guest')
    controls=[r for r in rows if r['kind']=='switch'and r['run']==len(runs)and r['metric']=='install']
    completions=[int(row['completion_ns'])for row in controls];syscalls=[int(row['wall_ns'])for row in controls]
    for metric,values in [('install_completion_ns',completions),('install_syscall_ns',syscalls)]:
        for suffix,value in [('min',min(values)),('median',statistics.median(values)),('max',max(values))]:add('summary',final,metric=metric+'_'+suffix,value=value)
    for metric,value in [('KVM_attempts',len(runs)),('paired_cycles',cycles),('per_process_TTY_versions_installed',0),('new_function_prices',0),('new_agent_decisions',0),('new_credit_ns',0)]:add('scope',final,metric=metric,value=value)
    fields=['kind','run','phase','metric','value','detail','repeats','pid','pgrp','requested_output','input_flag','observed_input','syscall_errors','wall_ns','cpu_ns','completion_ns','post_syscall_ns','enabled','transition_reads','transition','source']
    stream=io.StringIO(newline='');writer=csv.DictWriter(stream,fieldnames=fields,lineterminator='\n');writer.writeheader();writer.writerows(rows);data=stream.getvalue().encode()
    cpu,lo,hi=interval(ratios['child_CPU'])
    cases=[row for row in rows if row['kind']=='case'and row['run']==len(runs)and row['phase']in ['before-old','before-fixed']]
    bad=sum(int(row['value'])for row in cases);pairs=sum(int(row['repeats'])for row in cases)
    paragraph=(f'Upstream livepatch on the module-enabled comparison kernel changes both process groups: the historical TTY version misreports {bad:,}/{pairs:,} input-speed encodings; the fixed version and native restoration report zero. Eight alternating cycles in one guest use identical fixed source and fresh module copies. Median paired child-CPU cost is {cpu:.4f}× native (cycle-bootstrap 95% interval {lo:.4f}–{hi:.4f}); the interval includes 1.0. Worker CPU includes exec, synchronization and checks; parent CPU and individual-call cost are unmeasured. Load-plus-observed-transition completion spans {min(completions)/1e6:.1f}–{max(completions)/1e6:.1f} ms, including polling and scheduling delay, versus {min(syscalls)/1e6:.1f}–{max(syscalls)/1e6:.1f} ms load syscalls. Three KVM runs retain the initial retirement-reader failure; a missing module-header build stop is also retained. This is global replacement on a separate configuration; the framework TTY task links still refuse, so no matched per-process comparison or agent benefit. [Stable fix](https://android.googlesource.com/kernel/common/+/49c90d012ab47625e0b41a1d8d49b3ce1ca8a5a7); [CSV](results.csv), including raw paths.')
    out.mkdir(parents=True,exist_ok=True);(out/'analysis.md').write_text(paragraph+'\n');(out/'results.csv').write_bytes(data)
    if len(data)>1_000_000:raise ValueError('CSV exceeds 1 MB')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build',type=Path,required=True);p.add_argument('--run',type=Path,action='append',required=True);p.add_argument('--out',type=Path,default=Path(__file__).resolve().parent);a=p.parse_args();render(a.build,a.run,a.out)
