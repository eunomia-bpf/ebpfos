from pathlib import Path
import csv,json,sys,collections
r=Path('/workspaces/repository');raw=r/'results/p-scalar-memory-refresh-20261023';w=raw.resolve().parent;sys.path.insert(0,str(r/'experiments/wk-whole-kernel'));import run
from native_dependencies import ebpf_callees,available_compiled_members
run.CACHE=None;run.KERNEL_BUILD=None;run.BPF_CPU='v3';run.NATIVE_SET=None;run.NATIVE_UNITS=None
updates={x['function']:x for x in json.load(open(r/'results/p-loop-state-refresh-20261023/retained-image-state.json'))};state=[updates.get(x['function'],x)for x in json.load(open(r/'results/p-entry-contracts-20261020/image-inventory.json'))];s={x['function']:x for x in state};ids={n:int(x['id'])for n,x in s.items()};byid={int(x['id']):x for x in state};inventory=list(csv.DictReader(open(r/'results/p-entry-contracts-20261020/functions.tsv'),delimiter='\t'));g={x['function']:x for x in inventory};bank={int(x.split('\t')[0]):Path(x.split('\t')[1])for x in(raw/'bank.tsv').read_text().splitlines()};summary=json.load(open(raw/"paired-compile-summary.json"));changed=set(json.load(open(raw/'scope.json'))['changed'])
reverse=collections.defaultdict(set)
for n,x in g.items():
 for c in ebpf_callees(x):reverse[c].add(n)
def ancestors(names):
 seen=set(names);pending=list(names)
 while pending:
  for n in reverse[pending.pop()]:
   if n not in seen:seen.add(n);pending.append(n)
 return seen
invalid={n for n,x in g.items()if int(x['indirect'])or not s.get(n,{}).get('compiled')or any(c not in g for c in ebpf_callees(x))};closed=(ancestors(changed)-ancestors(invalid))&set(g);selected=closed|changed
for x in state:
 if any(c.get('function')in changed and c.get('verdict')=='admitted'for c in x.get('subprogram_verdicts',[])):selected.add(x['function'])
selected.update(n for n in ancestors(changed)if s.get(n,{}).get('admitted'))
selected.update(json.load(open(raw/'scope.json'))['selected']);indices=sorted(ids[n]for n in selected);plan=dict(selected=indices,changed=sorted(changed),closed=sorted(closed),replacement_units=sorted(summary),abi_changed_bodies=sorted(changed),before_abi_changed_bodies=sorted(changed));(raw/'plan.json').write_text(json.dumps(plan,indent=2));print('roots',len(indices),'sourceclosed',len(closed),'changed',len(changed),flush=True)
needed=set()
for i in indices:needed.update(available_compiled_members(byid[i]['function'],g,byid))
neededids={ids[n]for n in needed}
for ident in neededids-set(bank):
 filename=str(ident)+'.bc.gz';source=r/'results/p-finite-result-conventions-20261022/after/units'/filename
 for prior in ['p-shift-loop-progress-20261022/v3','p-source-loop-order-20261022/stable','p-hidden-link-refusals-20261022/after','p-source-data-linkage-20261022/after','p-sized-entry-memory-20261022/after','p-finite-recursion-reach-20261022/after','p-required-scalar-readers-20261022/after','p-bounded-data-results-20261022/after']:
  candidate=r/'results'/prior/'units'/filename
  if candidate.exists():source=candidate;break
 assert source.exists(),('missing bank artifact',ident);bank[ident]=source
(raw/'prepared-bank-scope.json').write_text(json.dumps(dict(roots=len(indices),linked_members=len(needed),member_ids=sorted(neededids))))
for arm in ['before','after']:
 folder=raw/arm;folder.mkdir(exist_ok=True)
 for name in ['units','objects']:
  (folder/name).mkdir(exist_ok=True)
  for ident in sorted(neededids):
   unit=bank[ident];source=unit if name=='units'else unit.parent.parent/'objects'/(str(ident)+'.o.gz');dest=folder/name/(str(ident)+('.bc.gz'if name=='units'else'.o.gz'))
   if not dest.exists():dest.symlink_to(source.resolve())
 for n,record in summary.items():
  assert record[arm]['stage']=='compiled',(n,record)
  for name,src,suffix in [('units','unit.bc.gz','.bc.gz'),('objects','object.o.gz','.o.gz')]:
   dest=folder/name/(str(ids[n])+suffix);dest.unlink(missing_ok=True);dest.symlink_to((folder/n/src).resolve())
 previous={int(x['id']):x for x in json.load(open(folder/'preparation.json'))}if(folder/'preparation.json').exists()else{}
 rows={int(x['id']):dict(id=int(x['id']),function=x['function'],compiled=x['compiled'],admitted=False,verification='pending'if x['compiled']else'not_compiled',compiler_stage=x.get('compiler_stage'),compiler_message=x.get('compiler_message'))for x in state};rows.update(previous);missing=[i for i in indices if i not in previous]
 try:
  if missing:run.assemble_all(w/(arm+'-compiler'),folder,w/'unused.bc',inventory,rows,4,indices=missing,standalone_units=True)
 finally:(folder/'preparation.json').write_text(json.dumps([rows[i]for i in indices if rows[i]['verification']in ['ready','link_failure','not_compiled']],indent=2))
 print(arm,'roots',len(indices),'new',len(missing),'ready',sum(rows[i]['verification']=='ready'for i in indices),flush=True)
