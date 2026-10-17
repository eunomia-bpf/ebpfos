#!/usr/bin/env python3
"""Extract named verifier verdicts and complete load failures without inventing checks."""
import argparse,collections,csv,gzip,io,json,re,statistics,struct,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts,configure_names
from verifier_diagnostics import verifier_failure,message
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(name,rows,fields=None):
 rows=list(rows);fields=fields or list(rows[0]);p=HERE/(name+'.csv')
 with p.open('w') as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert p.stat().st_size<=1_000_000,p
baseline=Path(read(raw/'identity.json.gz')['baseline'])
if (raw/'compile-summary.json.gz').exists():
 compiler=read(raw/'compile-summary.json.gz');assert len(compiler)==827
 configure_names(line.split('\t') for line in gzip.decompress((baseline/'function-debug-names.tsv.gz').read_bytes()).decode().splitlines())
 both={};counts=[];evidence=[]
 for arm in ['proof','checked']:
  rows={x['id']:dict(id=x['id'],function=x['function'],compiled=x.get(arm,{}).get('compiled',False),
    own='not_compiled',load='not_prepared',cause=x.get(arm,{}).get('cause') or x.get('cause',''),
    global_checks=0,load_id='',processed=0,elf_functions=0,loader_attempt=False,instruction_check=False) for x in compiler}
  for x in compiler:
   if x.get('status')=='common prefix refusal':rows[x['id']]['cause']=message(gzip.decompress((raw/'compile'/str(x['id'])/(x['stage']+'.gz')).read_bytes()).decode(errors='replace'))
  for row in rows.values():
   boundary=raw/arm/'boundary'/f'{row["id"]}.json.gz'
   if boundary.exists():
    b=read(boundary);row['elf_functions']=b.get('elf_defined_functions',0)
    if b['outside_bodies']:row.update(compiled=False,cause='outside-module source body: '+';'.join(b['outside_bodies']))
   if row['compiled']:row['own']='not_checked'
   prep=raw/arm/'preparation'/f'{row["id"]}.json.gz'
   if prep.exists():
    prep=read(prep);row['load']='prepared' if prep['rc']==0 else 'preparation_failure'
    if prep['rc']:row['cause']=prep['message']
   if row['elf_functions']>256:row.update(load='host_upstream_function_limit',cause='not loaded: ELF has more than upstream256 functions')
  for archive in sorted((raw/arm/'kvm').glob('*.tar.gz')):
   with tarfile.open(archive,'r:gz') as t:
    data={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
   for name,value in data.items():
    if not re.fullmatch(r'\d+\.json',name):continue
    index=int(name.removesuffix('.json'))
    if index not in rows:continue
    outcome=json.loads(value);text=data.get(f'{index}.verifier',b'').decode(errors='replace');row=rows[index]
    row['loader_attempt']=True;row['instruction_check']=bool(re.search(r'processed \d+ insns',text))
    row['load']='admitted' if outcome['rc']==0 else outcome['stage']+'_failure'
    row['global_checks']=outcome['global_functions'];row['load_id']=index
    m=re.search(r'processed (\d+) insns',text);row['processed']=int(m[1]) if m else 0
    if outcome['rc']:row['cause']=verifier_failure(text)[0] if text else data.get(f'{index}.libbpf',b'').decode(errors='replace')[-1000:].replace('\n',' ')
    for check in verdicts(text,outcome['rc']!=0,verifier_failure):
     record=dict(arm=arm,load_id=index,**check);evidence.append(record)
     targets=[r for r in rows.values() if r['function']==check['function']]
     for target in targets:
      if not target['compiled']:continue
      if check['verdict']=='admitted':target.update(own='admitted',cause='',load_id=index)
      elif check['verdict']=='rejected' and target['own']!='admitted':target.update(own='rejected',cause=check.get('message',''),load_id=index)
  for row in rows.values():
   if row['own']=='admitted':row['cause']=''
  both[arm]=rows
  counts.append(dict(arm=arm,originals=827,compiled=sum(r['compiled'] for r in rows.values()),
   prepared=sum(r['compiled'] and r['load'] not in ['not_prepared','preparation_failure'] for r in rows.values()),
   loader_attempts=sum(r['loader_attempt'] for r in rows.values()),instruction_checks=sum(r['instruction_check'] for r in rows.values()),
   complete_loads=sum(r['load']=='admitted' for r in rows.values()),
   own_admitted=sum(r['own']=='admitted' for r in rows.values()),own_rejected=sum(r['own']=='rejected' for r in rows.values()),
   own_not_checked=sum(r['own']=='not_checked' for r in rows.values()),max_elf_functions=max(r['elf_functions'] for r in rows.values()),above_upstream_function_limit=sum(r['elf_functions']>256 for r in rows.values()),new_real_entries=0))
 table('counts',counts)
 function_rows=[]
 for source in sorted(compiler,key=lambda x:x['id']):
  index=source['id'];r=dict(id=index,function=source['function'],wk_compiled=source['baseline_compiled'],wk_admitted=source['baseline_admitted'])
  for arm in ['proof','checked']:
   r.update({arm+'_'+k:v for k,v in both[arm][index].items() if k not in ['id','function']})
  r['gain']=r['checked_own']=='admitted' and r['proof_own']!='admitted';r['loss']=r['checked_own']!='admitted' and r['proof_own']=='admitted';function_rows.append(r)
 table('functions',function_rows)
 from scheduler_kinds import kind,KINDS
 table('function-kinds',[dict(kind=k,originals=sum(kind(r['function'])==k for r in function_rows),
  proof_admitted=sum(kind(r['function'])==k and r['proof_own']=='admitted' for r in function_rows),
  checked_admitted=sum(kind(r['function'])==k and r['checked_own']=='admitted' for r in function_rows),
  gains=sum(kind(r['function'])==k and r['gain'] for r in function_rows),
  losses=sum(kind(r['function'])==k and r['loss'] for r in function_rows)) for k in KINDS])
 guards=[]
 for source in sorted(compiler,key=lambda x:x['id']):
  folder=raw/'compile'/str(source['id'])/'checked';nulls=0;arrays=0;cases=0;unsupported=0;edges=0
  for file in ['types.gz','array-checks.gz']:
   path=folder/file
   if not path.exists():continue
   for line in gzip.decompress(path.read_bytes()).decode(errors='replace').splitlines()[1:]:
    if not line.startswith('{'):continue
    try:d=json.loads(line)
    except json.JSONDecodeError:continue
    if 'checked_null_uses' in d:nulls=d['checked_null_uses']
    if 'checked_arrays' in d:arrays=d['checked_arrays'];cases=d['constant_cases'];unsupported=d['unsupported_arrays']
  path=folder/'loop-checks.gz'
  if path.exists():
   match=re.search(r'checked_loop_backedges total=(\d+)',gzip.decompress(path.read_bytes()).decode(errors='replace'))
   if match:edges=int(match[1])
  guards.append(dict(id=source['id'],function=source['function'],unit_null_checks=nulls,unit_array_checks=arrays,unit_constant_cases=cases,unit_unsupported_arrays=unsupported,unit_budget_edges=edges,checked_compiled=both['checked'][source['id']]['compiled'],checked_own=both['checked'][source['id']]['own']))
 table('guard-counts',guards)
 from report import normalize_cause_label
 groups=collections.Counter((arm,r['own'],normalize_cause_label(r['cause'])) for arm,rs in both.items() for r in rs.values() if r['own']!='admitted')
 table('failure-classes',[dict(arm=k[0],own=k[1],cause=k[2],functions=v) for k,v in sorted(groups.items(),key=lambda x:(x[0][0],-x[1],x[0][2]))])
 (raw/'named-evidence.json.gz').write_bytes(gzip.compress(json.dumps(evidence).encode()))
 print('census',counts)
cost=raw/'cost/cost'
if cost.exists():
 for n in ['samples','admission','errors']:(HERE/('cost-'+n+'.csv')).write_bytes(gzip.decompress((cost/(n+'.csv.gz')).read_bytes()))
 rows=list(csv.DictReader((HERE/'cost-samples.csv').open()));pairs=collections.defaultdict(dict)
 for r in rows:pairs[tuple(int(r[k]) for k in ['copy','elements','index','trial'])][r['arm']]=int(r['total_ns'])/int(r['invocations'])
 out=[];q=lambda x:sorted(x)[int(.95*(len(x)-1))]
 for e in sorted({k[1] for k in pairs}):
  for i in sorted({k[2] for k in pairs if k[1]==e}):
   selected=[v for (c,ee,ii,t),v in pairs.items() if ee==e and ii==i];before=[v['proof'] for v in selected];after=[v['checked'] for v in selected];delta=[v['checked']-v['proof'] for v in selected];bycopy=[statistics.median(v['checked']-v['proof'] for (c,ee,ii,t),v in pairs.items() if c==copy and ee==e and ii==i) for copy in range(3)]
   out.append(dict(elements=e,index=i,pairs=len(delta),proof_median_ns=statistics.median(before),proof_p95_ns=q(before),checked_median_ns=statistics.median(after),checked_p95_ns=q(after),paired_median_added_ns=statistics.median(delta),paired_p95_added_ns=q(delta),copy_median_min_ns=min(bycopy),copy_median_max_ns=max(bycopy)))
 table('cost-summary',out)
 code=[]
 for name in ['four_before','four_after','thirtytwo_before','thirtytwo_after','pointer_before','pointer_after']:
  path=cost/(name+'.functions.csv.gz')
  if not path.exists():continue
  funcs=list(csv.DictReader(io.StringIO(gzip.decompress(path.read_bytes()).decode())));b=gzip.decompress((cost/(name+'.bpf.gz')).read_bytes())
  for i,f in enumerate(funcs):
   start=int(f['bpf_offset']);end=int(funcs[i+1]['bpf_offset']) if i+1<len(funcs) else len(b)//8
   instructions=[struct.unpack_from('<BBhi',b,n*8) for n in range(start,end)]
   code.append(dict(program=name,function=f['function'],bpf_instructions=end-start,conditional_jumps=sum((x[0]&7) in [5,6] and (x[0]&0xf0) not in [0,0x80,0x90] for x in instructions),jit_bytes=f['jit_bytes']))
 if code:table('cost-code',code)
 print('cost windows',len(rows),'timed calls',sum(int(r['invocations']) for r in rows))
