#!/usr/bin/env python3
"""Validate full ChaCha histories and extract the focused KVM result."""
import argparse,csv,gzip,io,json,re,statistics
from pathlib import Path
from run_minmax import HERE
from extract_parking_handover import executable

def raw(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
def rows(root,name):return list(csv.DictReader(io.StringIO(raw(root,name))))
def write(name,data):
 data=list(data);assert data
 path=HERE/('chacha-group-'+name+'.csv')
 fields=list(dict.fromkeys(k for row in data for k in row))
 with path.open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(data)
 assert path.stat().st_size<=1000000,path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--failed',type=Path,required=True);a=p.parse_args()
 result=[];timing=[];programs=[];verifier=[];traces=[];checks=[]
 streams=('cases.csv','ownership.csv','held.csv','verdict.csv')
 for name in streams:
  assert raw(a.run/'native',name)==raw(a.run/'compiled',name),name
  checks.append(dict(check=name,rows=len(rows(a.run/'compiled',name)),result='equal complete native/eBPF history'))
 for mode in ('native','compiled'):
  guest=a.run/mode
  assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
  verdict=rows(guest,'verdict.csv')[0]
  assert verdict==dict(loads='9',closes='9',publications='9',requests='144',source_blocks='288',source_permutations='288',held_calls='8',refusals='49',rollbacks='8',failures='0'),verdict
  result.append(dict(mode=mode,**verdict))
  cases=rows(guest,'cases.csv');assert len(cases)==144
  prior=0xfffffffc;wraps=0;rounds=set()
  for r in cases:
   before=int(r['counter_before']);after=int(r['counter_after']);assert before==prior
   assert after==(before+2)&0xffffffff
   wraps+=after<before;prior=after;rounds.add(r['rounds'])
   assert r['before']==r['after']==r['variant']
   state=bytes.fromhex(r['owned']);assert len(state)==64 and int.from_bytes(state[48:52],'little')==after
   assert len(bytes.fromhex(r['first']))==len(bytes.fromhex(r['second']))==64
  assert wraps==1 and prior==284 and rounds=={'12','20'}
  state=rows(guest,'ownership.csv');assert len(state)==34
  assert state[-1]['event']=='removed' and state[-1]['counter']=='284'
  held=rows(guest,'held.csv');assert len(held)==8
  for trial in range(8):
   h=held[trial];assert h['trial']==str(trial) and h['holders']==h['closed']=='1'
   events=[r for r in state if r['trial']==str(trial)]
   assert [r['event'] for r in events]==['held_refuses','partial_rollback','published','retired']
   assert int(events[1]['counter'])==(int(h['counter'])+1)&0xffffffff
   assert events[1]['state']==events[2]['state']
   assert events[1]['current']!=events[2]['current']
   assert int(events[3]['counter'])==(int(events[2]['counter'])+2)&0xffffffff
  checks.append(dict(check=mode+' state progression',rows=144,result='all 128 output bytes and 64 state bytes retained; one unsigned counter wrap; eight held groups and rollback histories'))
  ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==1
  programs.extend(dict(mode=mode,**r) for r in ps)
  for name,columns in [('timings.csv',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary.csv',('call_ns',))]:
   rr=rows(guest,name);assert len(rr)==(8 if name=='timings.csv' else 128)
   for column in columns:
    values=[int(r[column]) for r in rr];timing.append(dict(mode=mode,operation=column,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
  for path in sorted(guest.glob('*-verifier.log.gz')):
   text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
   processed,limit=matches[-1];assert limit=='1000000'
   verifier.append(dict(mode=mode,program=path.name,processed=processed,limit=limit))
  trace=raw(guest,'workload.trace');target=raw(guest,'trace-target').strip();events=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in trace.splitlines() if not line.startswith('#'))
  assert target in ('chacha_block_generic','chacha_permute') and events>0
  traces.append(dict(mode=mode,target=target,native_kernel_trace_events=events,replaceable_source_members=2,private_busybox_originals_total=7,live_linux_routes_replaced=0))
  for name in ('timings','ordinary'):write(mode+'-'+name,rows(guest,name+'.csv'))
 for name in ('cases','ownership','held'):write(name,rows(a.run/'compiled',name+'.csv'))
 write('results',result);write('timings',timing);write('programs',programs);write('verifier',verifier);write('trace',traces);write('differential',checks)
 context=json.loads(raw(a.run,'context.json'));write('context',[dict(key=k,value=json.dumps(v) if isinstance(v,(dict,list)) else v) for k,v in context.items()])
 for previous in ('rt-chacha-group-20261014-03','rt-chacha-group-20261014-04'):
  for name in ('v1.o','v2.o','manager.o'):
   left=gzip.decompress((a.run.parent/previous/(name+'.gz')).read_bytes())
   right=gzip.decompress((a.run/(name+'.gz')).read_bytes())
   assert executable(left)==executable(right),(previous,name)
   checks.append(dict(check=previous+' '+name,rows=len(executable(right)),result='unchanged complete provider/runtime executable sections'))
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)]
 assert contracts[0]==contracts[1]
 write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for v in (1,2):
  full=raw(a.run,f'component{v}.ll')
  entry_calls=[line for line in full.splitlines() if 'call void @v'+str(v)+'_chacha_block_generic(' in line]
  assert len(entry_calls)==2
  scalar=[re.search(r'i32 noundef (%[0-9]+)\)',line).group(1) for line in entry_calls]
  assert scalar[0]==scalar[1],entry_calls
  source_definitions=[line for line in full.splitlines() if line.startswith('define ') and '_chacha_' in line and '@rt_chacha_entry(' not in line]
  assert source_definitions and all('internal ' in line for line in source_definitions),source_definitions
  checks.append(dict(check=f'component{v} caller context',rows=len(source_definitions),result='full source bodies retained as static subprograms; checked scalar guard at public entry'))
  ir=raw(a.run,f'v{v}.ll');definitions=[line for line in ir.splitlines() if line.startswith('define ')]
  assert any('@v'+str(v)+'_chacha_block_generic(' in line for line in definitions)
  assert any('@v'+str(v)+'_chacha_permute' in line for line in definitions)
  assert 'rt_runtime' not in ir and 'ebpfos_execution_' not in ir
  checks.append(dict(check=f'provider{v} direct source',rows=len(definitions),result='both Linux bodies present; no runtime owner or switching entry calls'))
 write('differential',checks)
 write('selection',[dict(function='chacha_permute',wk_id=15415,trace_events=46,own_body='admitted in completed 184705Z',closure='complete in completed WK worklist',native_callees=0,choice='direct helper and complete 64-byte record'),dict(function='chacha_block_generic',wk_id=15416,trace_events=46,own_body='admitted in completed 184705Z',closure='complete in completed WK worklist',native_callees=0,choice='exported entry and retained counter; direct helper edge')])
 write('attempts',[dict(run='rt-chacha-select-20261014-01',stage='focused two-body selection',guests=0,result='two original prepared units; no whole-image compilation'),dict(run=a.failed.name,stage='typed ELF linking',guests=0,result='refused ambiguous chacha_state: wrapper omitted u32 typedef; corrected declaration only'),dict(run='rt-chacha-group-20261014-02',stage='host controller build',guests=0,result='C++ struct name hidden by global declaration; explicit struct tags restore compilation'),dict(run='rt-chacha-group-20261014-03',stage='first KVM global-context load',guests=1,result='ENOSPC in rotated 16 MiB diagnostic; retained terminal verifier limit at 1000001 instructions; zero source executions'),dict(run='rt-chacha-group-20261014-04',stage='first static-context KVM load',guests=1,result='same terminal limit; second block reloads round scalar without guard; capture validated operation scalar once'),dict(run=a.run.name,stage='full differential',guests=2,result='native/eBPF zero failures')])
 print(json.dumps(dict(comparisons=len(checks),results=result,timing=timing),indent=2))
if __name__=='__main__':main()
