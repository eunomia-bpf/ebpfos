#!/usr/bin/env python3
"""Merge fresh changed-program verdicts with unchanged complete programs."""
import argparse,collections,csv,gzip,io,json,statistics,struct,sys,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
sys.path.insert(0,str(ROOT/'experiments/wk-whole-kernel'))
from subprograms import verdicts
from verifier_diagnostics import verifier_failure
from scheduler_kinds import kind,KINDS
p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--arm',choices=['atomic','all-checks'],default='atomic');a=p.parse_args();raw=a.raw.resolve() if a.arm=='atomic' else a.raw.resolve()/'all-checks';prefix='' if a.arm=='atomic' else 'all-checks-'
def read(p):return json.loads(gzip.decompress(p.read_bytes()))
def table(name,rows):
 rows=list(rows);assert rows
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with (HERE/(prefix+name+'.csv')).open('w') as f:w=csv.DictWriter(f,fieldnames=fields,lineterminator='\n');w.writeheader();w.writerows(rows)
 assert (HERE/(prefix+name+'.csv')).stat().st_size<=1_000_000
base=Path(read(raw/'identity.json.gz')['baseline']);members={r['function'] for r in csv.DictReader((ROOT/'experiments/wk-module-cut/large-members.csv').open()) if r['module']=='kernel/sched'}
old=[json.loads(l) for l in gzip.open(base/'per-function.jsonl.gz','rt') if l.strip()];old=[r for r in old if r['function'] in members];assert len(old)==827;by_name={r['function']:r for r in old};affected=set(read(raw/'affected.json.gz')['affected'])
records=[json.loads(l) for l in gzip.open(base/'subprogram-verdicts.jsonl.gz','rt') if l.strip()];records=[r for r in records if r['load_id'] not in affected]
fresh=[]
for archive in (raw/'kvm').glob('*.tar.gz'):
 with tarfile.open(archive) as t:d={m.name.removeprefix('./'):t.extractfile(m).read() for m in t if m.isfile()}
 for n,b in d.items():
  if n.endswith('.json') and n[:-5].isdigit():
   index=int(n[:-5]);result=json.loads(b);text=d[n[:-5]+'.verifier'].decode(errors='replace');fresh.append(dict(id=index,**result));records.extend(dict(load_id=index,**v) for v in verdicts(text,bool(result['rc']),verifier_failure))
prepared=[read(p) for p in (raw/'preparation').glob('*')]
expected={r['id'] for r in prepared if not r.get('rc',0)}
assert {r['id'] for r in fresh}==expected and len(fresh)==len(expected)
new={r['function']:dict(own='not_checked' if r['compiled'] else 'not_compiled',cause=r.get('verifier_message') or r.get('compiler_message') or '') for r in old}
for r in records:
 if r['function'] not in new or not by_name[r['function']]['compiled']:continue
 n=new[r['function']]
 if r['verdict']=='admitted':n.update(own='admitted',cause='')
 elif r['verdict']=='rejected' and n['own']!='admitted':n.update(own='rejected',cause=r.get('message',''))
table('preparation-stops',[dict(id=r['id'],function=r['function'],rc=r['rc'],cause=r['cause']) for r in prepared if r.get('rc')] or [dict(id='',function='',rc=0,cause='none')])
shapes={int(p.name.split('.')[0]):read(p) for p in (raw/'rows').glob('*')}
rows=[dict(id=r['id'],function=r['function'],kind=kind(r['function']),compiled=r['compiled'],before=r['own_body_verdict'] if r['compiled'] else 'not_compiled',after=new[r['function']]['own'],checks=shapes.get(r['id'],{}).get('checks',0),fresh_program=r['id'] in affected,cause=new[r['function']]['cause'],gain=new[r['function']]['own']=='admitted' and not r['admitted'],loss=new[r['function']]['own']!='admitted' and r['admitted']) for r in old]
# Keep regressions in the extract rather than suppressing a failing result.
table('functions',rows);table('new-loads',[dict(id=r['id'],rc=r['rc'],stage=r['stage'],loaded_functions=r['global_functions'],instructions=r['load_instructions']) for r in fresh])
table('counts',[dict(form=label,originals=827,compiled=sum(r['compiled'] for r in rows),**{v:sum(r[key]==v for r in rows) for v in ['admitted','rejected','not_checked','not_compiled']},real_entries=0) for label,key in [('WK062409Z existing checks','before'),('plus atomic word check' if a.arm=='atomic' else 'all four extra check rules','after')]])
table('kinds',[dict(kind=k,originals=sum(r['kind']==k for r in rows),before=sum(r['kind']==k and r['before']=='admitted' for r in rows),after=sum(r['kind']==k and r['after']=='admitted' for r in rows),gains=sum(r['kind']==k and r['gain'] for r in rows),losses=sum(r['kind']==k and r['loss'] for r in rows)) for k in KINDS])
table('sites',[dict(id=d['id'],root=d['function'],**s) for d in shapes.values() for s in d['sites']]);table('host-controls',read((raw if a.arm=='atomic' else raw.parent)/'host-controls.json.gz'))
failure_counts=collections.Counter((r['after'],r['cause']) for r in rows if r['after']!='admitted')
table('failure-classes',[dict(own=own,cause=cause,functions=n) for (own,cause),n in failure_counts.most_common()])
if a.arm=='all-checks':
 table('gains',[r for r in rows if r['gain']])
 table('rules',[dict(rule=rule,source_units=sum(any(s['rule']==rule for s in d['sites']) for d in shapes.values()),sites=sum(sum(s['rule']==rule for s in d['sites']) for d in shapes.values()),constant_cases=sum(d['rules'][0]['constant_cases'] for d in shapes.values()) if rule=='array' else 0) for rule in ['array','word','operand','atomic']])
 previous={r['function']:r for r in csv.DictReader((HERE / '../sched-percpu-operand-checks/functions.csv').open())}
 table('checkpoint-comparison',[dict(function=r['function'],old_proof=previous[r['function']]['proof'],old_checked=previous[r['function']]['operand'],current_wk=r['before'],current_checked=r['after'],same_compiler=False) for r in rows])
(raw/'named-evidence.json.gz').write_bytes(gzip.compress(json.dumps(records).encode()))
print('admitted before/after',sum(r['before']=='admitted' for r in rows),sum(r['after']=='admitted' for r in rows),'gains',[r['function'] for r in rows if r['gain']])
cost=raw/'cost/cost'
if (cost/'control.rc.gz').exists() and gzip.decompress((cost/'control.rc.gz').read_bytes()).strip()==b'0':
 for n in ['samples','loads']:(HERE/('cost-'+n+'.csv')).write_bytes(gzip.decompress((cost/(n+'.csv.gz')).read_bytes()))
 samples=list(csv.DictReader((HERE/'cost-samples.csv').open()));pairs=collections.defaultdict(dict)
 for r in samples:pairs[int(r['copy']),int(r['bit']),int(r['trial'])][r['arm']]=int(r['total_ns'])/int(r['count'])
 assert len(pairs)==567 and all(set(x)=={'proof','checked'} for x in pairs.values())
 result=[];q=lambda x:sorted(x)[int(.95*(len(x)-1))]
 for bit in [0,31,63]:
  ps={k:v for k,v in pairs.items() if k[1]==bit};before=[v['proof'] for v in ps.values()];after=[v['checked'] for v in ps.values()];delta=[v['checked']-v['proof'] for v in ps.values()];medians=[statistics.median(v['checked']-v['proof'] for k,v in ps.items() if k[0]==c) for c in range(3)]
  result.append(dict(bit=bit,pairs=len(ps),proof_median_ns=statistics.median(before),proof_p95_ns=q(before),checked_median_ns=statistics.median(after),checked_p95_ns=q(after),paired_added_median_ns=statistics.median(delta),paired_added_p95_ns=q(delta),copy_added_min_ns=min(medians),copy_added_max_ns=max(medians)))
 table('cost-summary',result)
 code=[]
 for name in ['before_zero','after_zero']:
  functions=list(csv.DictReader(io.StringIO(gzip.decompress((cost/(name+'.csv.gz')).read_bytes()).decode())));b=gzip.decompress((cost/(name+'.bpf.gz')).read_bytes())
  for i,f in enumerate(functions):
   start=int(f['bpf_offset']);end=int(functions[i+1]['bpf_offset']) if i+1<len(functions) else len(b)//8;ops=[struct.unpack_from('<BBhi',b,j*8) for j in range(start,end)]
   code.append(dict(program=name,function=f['function'],bpf_slots=end-start,conditional_jumps=sum((x[0]&7) in [5,6] and (x[0]&0xf0) not in [0,0x80,0x90] for x in ops),jit_bytes=f['jit_bytes']))
 table('cost-code',code);print('cost',result)
elif a.arm=='all-checks':print('Combined mode reuses separately measured check fixtures; no set-wide body timing')
else:print('no successful completed cost result; not credited')
