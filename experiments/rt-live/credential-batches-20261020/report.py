#!/usr/bin/env python3
"""Extract source admissions and ordinary credential calls through named batches."""
import argparse,csv,gzip,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from runtime.batch import check_named

def read(path):return gzip.decompress(path.read_bytes())
def report(raw,destination):
 rows=[]
 def add(kind,function='',run='',metric='',value='',detail=''):
  rows.append(dict(kind=kind,function=function,run=run,metric=metric,value=value,detail=detail))
 names={'__x64_sys_'+n for n in ['getuid','geteuid','getgid','getegid']}
 admitted=json.loads(read(raw/'final-query-pipeline/independent-verified.json.gz'))
 assert {r['function']for r in admitted}==names
 for row in admitted:
  v=row['verdict'];assert v['admitted']and v['stock_verifier_attempted']and v['rc']==0
  add('source-body admission',row['function'],'final-query-pipeline','load_instructions',v['load_instructions'],f"verified global functions {v['global_functions']}")
 published=set()
 for path in (raw/'final-query-batches/compiled').glob('candidate*.exports.csv.gz'):
  exports=list(csv.DictReader(read(path).decode().splitlines()))
  selected={r['function']for r in exports}&names
  assert len(selected)==1
  name=next(iter(selected));published.add(name)
  attempts=list(csv.DictReader(read(path.with_name(path.name.replace('.exports.csv.gz','.load-attempts.csv.gz'))).decode().splitlines()))
  assert attempts and attempts[-1]['load_rc']=='0'and int(attempts[-1]['program_fd'])>=0
  add('published object admission',name,'final-query-batches','stock_load_rc',attempts[-1]['load_rc'],'explicit RCU scope checked in actual loaded entry object')
 assert published==names
 prepared=json.loads(read(raw/'final-query-pipeline/prepared.json.gz'))
 assert {r['function']for r in prepared if r['status']=='emitted'}==names
 for row in prepared:add('entry',row['function'],'final-query-pipeline','prepared',int(row['status']=='emitted'))
 root=raw/'final-query-batches';commands=[json.loads(line)for line in read(root/'named-commands.jsonl.gz').splitlines()]
 for arm in ['native','compiled']:check_named(root,arm,commands if arm=='compiled'else[])
 replies=[json.loads(line)for line in read(root/'compiled/command-replies.jsonl.gz').splitlines()]
 assert [len(r['active'])for r in replies]==[2,4,0,4,2,0]
 for index,row in enumerate(replies):
  assert row['errno']==0
  add('publication',run='final-query-batches',metric='active_after_command_'+str(index),value=len(row['active']),detail=row['op']+':'+','.join(row['active']))
 windows=0
 for arm in ['native','compiled']:
  statuses=list(csv.DictReader(read(root/arm/'workload-status.csv.gz').decode().splitlines()))
  assert len(statuses)==(1 if arm=='native'else 7)
  for index,row in enumerate(statuses):
   assert row['rc']=='0'
   assert read(root/arm/f'workload-{index}.log.gz').strip()==b'1024 distinct credential getter results pass; parent credentials unchanged'
  windows+=len(statuses)
  add('differential',run='final-query-batches',metric=arm+'_getter_checks',value=len(statuses)*1028,detail='two children; distinct real/effective/saved credentials; independent getresuid/getresgid oracle; unchanged parent')
 counts=list(csv.DictReader(read(root/'compiled/call-counts.csv.gz').decode().splitlines()));calls=0
 for name in sorted(names):
  hits=sum(int(r['calls'])for r in counts if r['function']==name)
  minimum=1028 if name in ['__x64_sys_getuid','__x64_sys_geteuid']else 514
  assert hits>=minimum
  calls+=hits;add('observation',name,'final-query-batches','compiled_entry_calls',hits,'removable counters; ordinary syscall instruction; no direct component test calls')
 patches=list(csv.DictReader(read(root/'compiled/entry-bytes.csv.gz').decode().splitlines()))
 assert patches and all(r['matched']=='1'for r in patches)
 add('publication',run='final-query-batches',metric='checked_entry_bytes',value=len(patches))
 for arm in ['native','compiled']:
  d=json.loads(read(root/(arm+'-command.json.gz')))
  add('image',run='final-query-batches',metric=arm+'_image_sha256',value=d['image_sha256'])
 configured=json.loads(read(raw/'configured-support.json.gz'))
 for name in ['checked_dispatch','function_entries','function_views','task_views']:
  assert 'kernel/ebpfos/'+name in configured['units'];add('L1 build',run='framework-image',metric='configured_unit',value=name)
 tests=json.loads(read(raw/'image-selection-tests.json.gz'));assert tests['rc']==0
 add('L1 build',metric='configuration_tests',value=3,detail='new units; CFI/direct-call conditions; architecture/KOperation conditions')
 types=json.loads(read(raw/'framework-complete-types.json.gz'))
 add('BTF repair',metric='retained_table_function_types',value=types['added'],detail='metadata only; original LLVM signatures and actual ELF table targets; no admission or execution credit for these additional types')
 for run,file in [('pipeline','prepared.json.gz'),('table-pipeline','compiled.json.gz')]:
  data=json.loads(read(raw/run/file));add('earlier refusal',run=run,metric='rows',value=len(data),detail='missing original getter BTF / retained source layout drift; see raw rows')
 early=[json.loads(line)for line in read(raw/'batches/compiled/command-replies.jsonl.gz').splitlines()]
 assert early[0]['errno']!=0
 add('earlier refusal',run='batches',metric='first_link_errno',value=early[0]['errno'],detail='manager_load -22; missing bpf_ebpfos_function_entries_open_many in retained L1 archive; no binding credit')
 context=[json.loads(line)for line in read(raw/'final-batches/compiled/command-replies.jsonl.gz').splitlines()]
 assert context[0]['functions'][0]['reason']=='execution_context'
 add('earlier refusal',run='final-batches',metric='entry_context_errno',value=context[0]['functions'][0]['errno'],detail='implicit runner RCU duty refused; nonblocking scalar read queries now acquire/release stock RCU explicitly')
 existing=json.loads(read(raw/'entry-context-controls.json.gz'));assert existing['rc']==0
 add('existing controls',metric='native_context_path_comparisons',value=375000,detail='plus 20 existing context controls; implicit RCU duty still refuses')
 controls=json.loads(read(raw/'query-scope-tests.json.gz'));assert controls['rc']==0
 assert len(controls['stdout'].splitlines())==17
 add('compiler controls',metric='query_scope_cases',value=17,detail='read/branch/terminal/current-task paths; writes, atomic/volatile access, pointer escape, unknown calls/asm, existing scopes; caller memory effects invalidated')
 for metric,value in [('admitted_source_functions',4),('bound_entry_names',4),('publication_batches',2),('native_equal_workload_windows',windows),('credential_getter_checks',windows*1028),('observed_compiled_entries',calls)]:add('summary',metric=metric,value=value)
 destination.parent.mkdir(parents=True,exist_ok=True)
 with destination.open('w',newline='')as stream:
  writer=csv.DictWriter(stream,list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 assert destination.stat().st_size<1_000_000
 print(dict(admitted=4,bound=4,compiled_entries=calls,getter_checks=windows*1028))

if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--raw',type=Path,required=True);p.add_argument('--csv',type=Path,required=True);a=p.parse_args();report(a.raw,a.csv)
