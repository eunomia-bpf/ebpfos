#!/usr/bin/env python3
"""Extract BTF container migration, rollback and the unchanged ChaCha regression."""
import argparse,csv,gzip,json,re,statistics
from pathlib import Path
from run_minmax import HERE
from extract_chacha import raw,rows
from extract_parking_handover import executable

def write(name,data):
 data=list(data);assert data
 path=HERE/('chacha-layout-'+name+'.csv');fields=list(dict.fromkeys(k for row in data for k in row))
 with path.open('w',newline='') as stream:
  writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(data)
 assert path.stat().st_size<=1000000,path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run',type=Path,required=True);p.add_argument('--regression',type=Path,required=True);a=p.parse_args()
 baseline=a.run.parent/'rt-chacha-group-20261014-05'
 checks=[];results=[];programs=[];verifiers=[];timings=[];traces=[];contexts=[]
 def check(name,count,result):checks.append(dict(check=name,rows=count,result=result))
 common=('cases.csv','ownership.csv','held.csv','verdict.csv')
 for root,streams in [(a.run,common+('migrations.csv',)),(a.regression,common)]:
  context=json.loads(raw(root,'context.json'));contexts.extend(dict(run=root.name,key=k,value=json.dumps(v) if isinstance(v,(dict,list)) else v) for k,v in context.items())
  layout=root==a.run;assert context['layout']==layout
  for stream in streams:
   assert raw(root/'native',stream)==raw(root/'compiled',stream),(root,stream)
   check(root.name+' '+stream,len(rows(root/'compiled',stream)),'equal complete native/eBPF histories')
  for mode in ('native','compiled'):
   guest=root/mode
   assert raw(guest,'control.rc').strip()==raw(guest,'workload.rc').strip()=='0'
   verdict=rows(guest,'verdict.csv')[0];expected=dict(loads='9',closes='9',publications='9',requests='152' if layout else '144',source_blocks='304' if layout else '288',source_permutations='304' if layout else '288',held_calls='8',refusals='109' if layout else '49',rollbacks='8',failures='0');assert verdict==expected,(root,mode,verdict)
   results.append(dict(run=root.name,mode=mode,**verdict))
   cases=rows(guest,'cases.csv');assert len(cases)==int(expected['requests'])
   counter=0xfffffffc;wraps=0
   for row in cases:
    before=int(row['counter_before']);after=int(row['counter_after']);assert before==counter and after==(before+2)&0xffffffff
    wraps+=after<before;counter=after;assert row['before']==row['after']==row['variant']
    assert len(bytes.fromhex(row['first']))==len(bytes.fromhex(row['second']))==64
    assert int.from_bytes(bytes.fromhex(row['owned'])[48:52],'little')==after
   assert wraps==1 and counter==(300 if layout else 284)
   check(root.name+' '+mode+' counters',len(cases),'continuous full source operations; one unsigned wrap; exact current-state progress')
   ps=rows(guest,'programs.csv');assert len(ps)==9 and len({r['program_id'] for r in ps})==9 and len({r['map_id'] for r in ps})==(2 if layout else 1)
   programs.extend(dict(run=root.name,mode=mode,**r) for r in ps)
   if layout:
    state=rows(guest,'ownership.csv');migration=rows(guest,'migrations.csv');assert len(state)==len(migration)==94
    assert [r['event'] for r in state]==[r['event'] for r in migration]
    for owner,record in zip(state,migration):
     old=bytes.fromhex(record['old_storage']);new=bytes.fromhex(record['new_storage']);assert len(old)==64 and len(new)==72
     assert owner['state']==(record['old_storage'] if owner['current']=='1' else new[8:].hex())
    for trial in range(8):
     e={r['event']:r for r in migration if r['trial']==str(trial)};s={r['event']:r for r in state if r['trial']==str(trial)}
     assert len(e)==(13 if trial%2 else 10)
     if trial%2:
      assert e['reverse_refused']['completed']=='0' and e['reverse_refused']['phase']=='1'
      assert e['reverse_refused']['old_storage']==e['reverse_aborted']['old_storage']=='5a'*64
      assert e['reverse_refused']['new_storage']==e['reverse_aborted']['new_storage']
      assert bytes.fromhex(e['reverse_refused']['new_storage'])[:8]==(7).to_bytes(8,'little')
      assert e['reverse_input_restored']['new_storage'][16:]==e['reverse_refused']['new_storage'][16:]
      assert bytes.fromhex(e['reverse_input_restored']['new_storage'])[:8]==bytes(8)
     assert e['cancel_begin']['completed']=='0' and e['cancel_begin']['phase']=='1'
     for name in ['cancel_copied','failed_publication_copied','publication_copied','published']:
      record=e[name];assert record['expected']==record['completed']=='1'
      new=bytes.fromhex(record['new_storage']);assert new[:8]==bytes(8) and new[8:].hex()==record['old_storage']
     assert s['cancel_begin']['state']==s['cancel_copied']['state']==s['cancel_aborted']['state']
     assert e['cancel_aborted']['phase']=='2' and e['cancel_aborted']['error']=='-125'
     assert int(s['cancel_old_updated']['counter'])==(int(s['cancel_aborted']['counter'])+2)&0xffffffff
     for name in ['failed_publication_copied','partial_rollback','publication_copied','published']:
      assert s[name]['state']==s['cancel_old_updated']['state']
     assert e['partial_rollback']['phase']=='2' and e['partial_rollback']['error']=='-116'
     assert e['published']['phase']==e['retired']['phase']=='3' and e['published']['error']=='0'
     assert int(s['retired']['counter'])==(int(s['published']['counter'])+2)&0xffffffff
    assert state[-1]['event']=='removed' and state[-1]['counter']=='300'
    check(root.name+' '+mode+' migration',len(migration),'complete bytes; cancellation, four refused inverses, current-state retry and atomic entry publication')
   for filename,columns in [('timings.csv',('prepare_ns','publish_ns','retire_ns','closed_to_publication_ns')),('ordinary.csv',('call_ns',))]+([('layout-timings.csv',('cancel_copy_ns','failed_copy_ns','publish_copy_ns','closed_to_publication_ns'))] if layout else []):
    data=rows(guest,filename);assert len(data)==(128 if filename=='ordinary.csv' else 8)
    for column in columns:
     values=[int(r[column]) for r in data];timings.append(dict(run=root.name,mode=mode,stream=filename,operation=column,samples=len(values),median_ns=statistics.median(values),minimum_ns=min(values),maximum_ns=max(values)))
   for path in sorted(guest.glob('*-verifier.log.gz')):
    text=gzip.decompress(path.read_bytes()).decode();matches=re.findall(r'processed (\d+) insns \(limit (\d+)\)',text);assert matches,path
    processed,limit=matches[-1];assert limit=='1000000';verifiers.append(dict(run=root.name,mode=mode,program=path.name,processed=processed,limit=limit))
   target=raw(guest,'trace-target').strip();trace=raw(guest,'workload.trace');count=sum(bool(re.search(r'\b'+re.escape(target)+r'\b',line)) for line in trace.splitlines() if not line.startswith('#'));assert target=='chacha_block_generic' and count>0
   traces.append(dict(run=root.name,mode=mode,target=target,native_kernel_trace_events=count,private_busybox_originals=7,live_linux_routes_replaced=0))
 for name in common:
  assert raw(a.regression/'compiled',name)==raw(baseline/'compiled',name),name
  check('preceding '+name,len(rows(a.regression/'compiled',name)),'fresh regression equals retained complete preceding workflow')
 for name in ['v1.o','v2.o','component1.o','component2.o','manager.o']:
  before=gzip.decompress((baseline/(name+'.gz')).read_bytes());after=gzip.decompress((a.regression/(name+'.gz')).read_bytes());assert executable(before)==executable(after),name
  check('preceding '+name,len(executable(after)),'unchanged complete preceding executable sections')
 for name in ['v1.o','v2.o']:
  before=gzip.decompress((baseline/(name+'.gz')).read_bytes());after=gzip.decompress((a.run/(name+'.gz')).read_bytes());assert executable(before)==executable(after),name
  check('layout '+name,len(executable(after)),'unchanged complete original Linux provider executable sections')
 migration=json.loads(raw(a.run,'migration.json'));assert migration['old_size']==64 and migration['new_size']==72 and migration['default']=='0' and migration['inverse_requires_current_default']
 contracts=[json.loads(raw(a.run,f'contract{v}.json')) for v in (1,2)]
 assert contracts[0]['symbol_hash']==contracts[1]['symbol_hash'] and contracts[0]['prototype_hash']==contracts[1]['prototype_hash'] and contracts[0]['layouts_hash']!=contracts[1]['layouts_hash']
 assert json.loads(contracts[0]['type_versions'])['rt_chacha_record']==migration['from'] and json.loads(contracts[1]['type_versions'])['rt_chacha_record_v2']==migration['to']
 check('BTF migration and actual objects',2,'actual owned layout versions equal generated forward/reverse plan; callable ABI stays fixed')
 write('migration',[migration]);write('contracts',[dict(variant=i+1,**r) for i,r in enumerate(contracts)])
 for name in ['cases','ownership','held','migrations']:write(name,rows(a.run/'compiled',name+'.csv'))
 for mode in ['native','compiled']:
  for name in ['timings','layout-timings','ordinary']:write(mode+'-'+name,rows(a.run/mode,name+'.csv'))
 write('results',results);write('programs',programs);write('verifier',verifiers);write('timings',timings);write('trace',traces);write('context',contexts);write('differential',checks)
 print(json.dumps(dict(comparisons=len(checks),results=results,timings=timings),indent=2))
if __name__=='__main__':main()
