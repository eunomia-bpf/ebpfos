#!/usr/bin/env python3
"""Extract checked-reader and priority-loop code; no source transformation."""
from pathlib import Path
import argparse,csv,gzip,importlib.util,json,re,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args();out=args.out.resolve();spec=importlib.util.spec_from_file_location('report',HERE/'report.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r);w=out/'work';rows=[];code=out/'code';code.mkdir(exist_ok=True)
 for form,stage in [('base','compiled'),('clean','clean'),('first','first'),('step','step')]:
  path=r.latest(out,stage);exports=r.read(path/'exports.csv.gz');body=gzip.decompress((path/'copy0.jit.gz').read_bytes());offset=0
  for x in exports:
   if x['copy']!='0':continue
   size=int(x['jit_bytes']);part=body[offset:offset+size];offset+=size;name=x['function']
   if not (name.startswith('cpupri_find') or name.startswith('__ebpfos_read_') or 'scalar_computation.cpupri_find' in name):continue
   f=w/(form+'-'+name+'.bin');f.write_bytes(part);asm=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',f]);(code/(form+'-'+name+'-jit.asm.gz')).write_bytes(gzip.compress(asm));adjust=sum(int(x,16) for x in re.findall(rb'\bsub\s+\$0x([0-9a-f]+),%rsp',asm));rows.append(dict(form=form,function=name,jit_bytes=size,protected_read_range_guards=len(re.findall(rb'\$0xffffffffff600000',asm)),direct_calls=len(re.findall(rb'\bcall\s',asm)),jit_stack_allocation_bytes=adjust))
  assert offset==len(body)
 r.write('helper-code.csv',rows)
 controls=sorted((out/'attempts').glob('*-variants'))[-1]/'controls.log.gz';text=gzip.decompress(controls.read_bytes()).decode().split('\n',1)[1];rows=list(csv.DictReader(text.splitlines()));assert len(rows)==14;r.write('controls.csv',rows)
 selection=list(csv.DictReader((HERE/'selection.csv').open()));inventory={x['function']:x for x in csv.DictReader((HERE / '../sched-linked-body-cost/inventory.csv').open())}
 r.write('interfaces.csv',[dict(function=x['function'],native_parameters=x['native_parameters'],physical_signature=inventory[x['function']]['signature'],argument_packet=x['packet'],source_native_calls=inventory[x['function']]['native_boundary_calls'],retained_root_IR_loops=inventory[x['function']]['loops'],compiler_null_checks=inventory[x['function']]['inserted_null_checks']) for x in selection])
 domains={'balance_stop':('NULL/non-NULL stop task and queued/unqueued state','never installed on an actual runqueue'),'sched_get_rd':('sixteen positive reference counts; one increment per independent object','no ownership transfer or release'),'cpupri_find':('priority -1/0..99/100; no-hit and early/late-hit vector masks; NULL/non-NULL output mask','real nr_cpu_ids and active CPU mask; valid affinity/vector objects')}
 r.write('domains.csv',[dict(function=x['function'],cases=16,inputs=domains[x['function']][0],limit=domains[x['function']][1],independent_objects_in_32_call_window=32) for x in selection])
 words=['phase: 0 fresh; 1 resume; 2 complete','returned result','cpupri pointer','output mask is NULL','converted task priority','next bucket index','task pointer','output mask pointer','saved-argument record pointer']
 r.write('saved-state.csv',[dict(word=i,byte_offset=i*8,description=v,layout_bytes=72,source_cut='priority bucket back edge',resume='dispatch phase 1 to next bucket with stored index') for i,v in enumerate(words)])
 rows=[]
 for name,cmd in [('clang',['clang-18','--version']),('LLVM',['llvm-config-18','--version']),('BPF backend',['llc-18','--version']),('pahole',[w/'pahole','--version'])]:
  q=subprocess.run(list(map(str,cmd)),capture_output=True);q.check_returncode();(out/('toolchain-'+name.replace(' ','-')+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));rows.append(dict(component=name,identity=q.stdout.decode().splitlines()[0]))
 for name,path in [('native diagnostic image',r.latest(out,'native')/'version.gz'),('RT entry image',sorted(out.glob('rt-context-*'))[-1]/'context/version.gz')]:rows.append(dict(component=name,identity=gzip.decompress(path.read_bytes()).decode().strip()))
 r.write('toolchain.csv',rows)
 cov=list(csv.DictReader((HERE/'coverage.csv').open()));r.write('contributors.csv',[dict(attribute=f,all135=sum(int(v[f])>0 for v in inventory.values()),timed100=sum(int(inventory[x['function']][f])>0 and x['body_timed_in_retained_object_studies']=='1' for x in cov),untimed35=sum(int(inventory[x['function']][f])>0 and x['body_timed_in_retained_object_studies']=='0' for x in cov),scope='retained root IR only; cpupri_find has a separate helper-driven source loop') for f in ['loops','spill_bytes','inserted_null_checks','native_boundary_calls']])
 source=out/'RT-published-binding-scope.csv.gz'
 if not source.exists():source.write_bytes(gzip.compress((ROOT/'experiments/rt-live/entry-callback-data/bindings.csv').read_bytes()))
 names={x['function'] for x in selection};rows=[x for x in r.read(source) if x['function'] in names];assert len(rows)==3;r.write('rt-binding-scope.csv',rows)
 spec=importlib.util.spec_from_file_location('native_audit',HERE / '../sched-linked-body-cost/audit.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a);a.NAMES={'cpupri_find_fitness'};image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);body=a.functions(image/'vmlinux');assert set(body)=={'cpupri_find_fitness'}
 asm=subprocess.check_output(['objdump','-dw','--disassemble=cpupri_find_fitness',image/'vmlinux']);(code/'native-priority-loop.asm.gz').write_bytes(gzip.compress(asm));r.write('native-loop-code.csv',[dict(function='cpupri_find_fitness',native_bytes=len(body['cpupri_find_fitness']),entry_wrapper_bytes=16,native_loop_calls=len(re.findall(rb'\bcall\s',asm)),entry_route='cpupri_find zeroes fitness argument and tail-jumps here')])
 probe=out/'interface-probe.csv.gz';r.write('interface-probe.csv',r.read(probe))
 prio=[99,98,90,75,50,25,1,0,100,-1,98,50,0,100,1,99];visits=[0,1,9,24,49,1,21,99,100,0,1,49,99,1,21,0]
 r.write('cases.csv',[dict(input=i,task_prio=x,expected_native_bucket_visits=visits[i],expected_source_steps=max(1,visits[i]),output_mask_is_null=int(i%3==0),basis='fixture construction and original loop; no added timing instrumentation') for i,x in enumerate(prio)])
 print('Helper code, saved state, interfaces, controls and input domains extracted')
if __name__=='__main__':main()
