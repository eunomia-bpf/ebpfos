#!/usr/bin/env python3
"""Extract emitted helper costs and selection domains; no IR transformation."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,re,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args();out=args.out.resolve();spec=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r);w=out/'work';rows=[]
 for form,stage in [('base','compiled'),('clean','clean'),('peel','peel')]:
  path=r.latest(out,stage);exports=r.read(path/'exports.csv.gz');body=gzip.decompress((path/'copy0.jit.gz').read_bytes());offset=0
  for x in exports:
   if x['copy']!='0':continue
   size=int(x['jit_bytes']);part=body[offset:offset+size];offset+=size
   if not x['function'].startswith('__ebpfos_read_'):continue
   f=w/(form+'-'+x['function']+'.bin');f.write_bytes(part);asm=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',f]);(out/'code'/(form+'-'+x['function']+'-jit.asm.gz')).write_bytes(gzip.compress(asm));rows.append(dict(form=form,function=x['function'],jit_bytes=size,protected_read_range_guards=len(re.findall(rb'\$0xffffffffff600000',asm)),direct_calls=len(re.findall(rb'\bcall\s',asm))))
  assert offset==len(body)
 r.write('read-helpers.csv',rows)
 controls=sorted((out/'attempts').glob('*-variants'))[-1]/'controls.log.gz';text=gzip.decompress(controls.read_bytes()).decode().split('\n',1)[1];rows=list(csv.DictReader(text.splitlines()));assert len(rows)==5;r.write('controls.csv',rows)
 selection=list(csv.DictReader((HERE/'selection.csv').open()));inventory={x['function']:x for x in csv.DictReader((HERE / '../sched-linked-body-cost/inventory.csv').open())}
 r.write('interfaces.csv',[dict(function=x['function'],native_parameters=x['native_parameters'],physical_signature=inventory[x['function']]['signature'],argument_packet=x['packet'],source_native_calls=inventory[x['function']]['native_boundary_calls'],source_loops=inventory[x['function']]['loops'],compiler_null_checks=inventory[x['function']]['inserted_null_checks']) for x in selection])
 r.write('domains.csv',[dict(function=x['function'],cases=8,tree_sizes='1;3;7;15;31;63;127;255' if x['function'].startswith('__pick_') else '',empty_tree_KVM_cases=0,empty_tree_in_retained_IR='terminal failure before nullable return' if x['function'].startswith('__pick_') else 'not applicable',null_rq_idle_or_stop_tested=int(x['function'] in ['pick_task_idle','pick_task_stop']),same_object_reused_within_32_call_window=1) for x in selection])
 rows=[]
 for name,cmd in [('clang',['clang-18','--version']),('LLVM',['llvm-config-18','--version']),('BPF backend',['llc-18','--version']),('pahole',[w/'pahole','--version'])]:
  q=subprocess.run(list(map(str,cmd)),capture_output=True);q.check_returncode();(out/('toolchain-'+name.replace(' ','-')+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));rows.append(dict(component=name,identity=q.stdout.decode().splitlines()[0]))
 for name,path in [('native diagnostic image',r.latest(out,'native')/'version.gz'),('RT entry image',sorted(out.glob('rt-context-*'))[-1]/'context/version.gz')]:rows.append(dict(component=name,identity=gzip.decompress(path.read_bytes()).decode().strip()))
 r.write('toolchain.csv',rows)
 # Keep the old object and current WK scopes distinct in contributor coverage.
 cov=list(csv.DictReader((HERE/'coverage.csv').open()));inv=inventory
 r.write('contributors.csv',[dict(attribute=f,all135=sum(int(v[f])>0 for v in inv.values()),timed89=sum(int(inv[x['function']][f])>0 and x['body_timed_in_retained_object_studies']=='1' for x in cov),untimed46=sum(int(inv[x['function']][f])>0 and x['body_timed_in_retained_object_studies']=='0' for x in cov)) for f in ['loops','spill_bytes','inserted_null_checks','native_boundary_calls']])
 print('Helper guards, interfaces, controls and input-domain extracts complete')
if __name__=='__main__':main()
