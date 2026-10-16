#!/usr/bin/env python3
"""Report needed-provider closure and scoped KVM real-entry publications."""
import argparse,csv,gzip,io,json,re,subprocess
from collections import Counter
from pathlib import Path
from machine_code import instructions

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['run','out','native']:p.add_argument('--'+name,type=Path,required=True)
 p.add_argument('--phase',choices=['primary','dependent','public','imports'],default='primary')
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);code=a.run/('code'if a.phase=='primary'else'code-'+a.phase);code.mkdir(exist_ok=True)
 followup=a.phase in ['dependent','public'];prefix=a.phase+'-kvm/'if followup else'';joining=a.phase=='imports'
 def read(path):return gzip.decompress((a.run/(path+'.gz')).read_bytes()).decode()
 def table(path):return list(csv.DictReader(io.StringIO(read(path))))
 def write(name,rows):
  assert rows
  with(a.out/(name+'.csv')).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows({k:v.rstrip()if isinstance(v,str)else v for k,v in row.items()}for row in rows)
  assert(a.out/(name+'.csv')).stat().st_size<=1000000
 def blocks(arm):
  text=read(arm+'/workload.log');ms=list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n',text,re.S));assert ms and all(m[4]=='0'for m in ms);return ms,text[ms[-1].end():]
 total=json.loads(read(prefix+'compiled/summary.json'))['linked_in_place'];assert total==(185 if joining else 183 if a.phase=='public'else 184)
 base=json.loads(read('baseline.json'));old={r['function']for r in base};assert len(old)==(184 if joining else 182)
 links={r['function']:r for r in table(prefix+'compiled/linked.csv')};new=set(links)-old;assert len(new)==total-len(old)and len(links)==total and old<=set(links)
 oracle,_=blocks('native');body=oracle[0][3];assert all(m[3]==body for m in oracle)
 arms=[];work=[];patches=[];progress=[];journals=[];jit=[]
 for arm in ['native',prefix+'compiled',prefix+'failure']:
  s=json.loads(read(arm+'/summary.json'));assert int(read(arm+'/controller.rc'))==s['errors']==s['cold_failures']==s['new_timing_samples']==0
  assert s['load_failures']==sum(r['load_first']!='0'or r['load_second']!='0'for r in table(arm+'/functions.csv'))
  assert s['workload_ok']==not_failure(arm);arms.append(dict(arm=arm,**s));own={r['function']:r for r in table(arm+'/linked.csv')}
  if arm!='native':
   assert set(own)==set(links)and s['linked_in_place']==s['peak_active']==s['rolled_back']==total
   assert [int(r['total_functions'])for r in table(arm+'/progress.csv')]==[len(old),total]
  progress.extend(dict(arm=arm,**r)for r in table(arm+'/progress.csv'));js=table(arm+'/journal.csv');journals.extend(dict(arm=arm,**r)for r in js)
  for i in range(s['waves']):
   for step,state in [('invalid','-1'),('open','0'),('publish','1'),('update','2'),('close','-1')]:
    r=next(r for r in js if r['step']==f'wave{i}-{step}');assert r['transport_rc']=='0'and r['active_version']==state
    assert int(r['result'])<0 if step=='invalid'else r['result']=='0'
  for r in table(arm+'/entry-bytes.csv'):
   assert r['matched']=='1';v=int(r['version']);decoded=''
   if v:
    raw=int(r['word0']).to_bytes(8,'little')+int(r['word1']).to_bytes(8,'little');decoded=(int(r['trace_address'])+5+int.from_bytes(raw[1:5],'little',signed=True))%2**64
    assert raw[0]==0xe9 and decoded==int(r['target'])==int(own[r['function']]['first_target'if v==1 else'second_target'])
   patches.append(dict(arm=arm,**r,decoded_target=decoded))
  ms,tail=blocks(arm);assert all(m[3]==body for m in ms);final=sum(int(m[2])==len(links)for m in ms)
  if arm.endswith('compiled'):assert final and not tail
  work.append(dict(arm=arm,complete_blocks=len(ms),full_cohort_blocks=final,all_complete_bodies_equal_native=True,partial_tail_bytes=len(tail)))
  for path in sorted((a.run/arm).glob('*.exports.csv.gz')):
   stem=path.name.removesuffix('.exports.csv.gz');name,version=stem.rsplit('-',1);data=gzip.decompress((path.parent/(stem+'.jit.gz')).read_bytes());root=next(r for r in table(arm+'/'+stem+'.exports.csv')if r['function']==name)
   assert int(root['address'])==int(own[name][version+'_target'])and int(root['jit_offset'])+int(root['jit_bytes'])<=len(data);jit.append(dict(arm=arm,root=name,version=version,**root,total_jit_bytes=len(data)))
 for name,rows in [('arms',arms),('workload',work),('entry-bytes',patches),('progress',progress),('journals',journals),('jit-roots',jit)]:write(name,rows)
 canonical=Path(__file__).resolve().parents[2]/'docs/history/wk-runs/wk-busybox-open-scope-20261016T025403Z-result/functions.csv'
 members={r['function']for r in csv.DictReader(canonical.open())};assert len(set(links)&members)==total-133
 write('functions',[dict(**r,newly_linked=name in new,canonical_BusyBox_member=name in members,execution_hits='not measured',per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='',binding_jump_instructions=1)for name,r in links.items()])
 modules=Counter(r['module']for r in links.values());prior=Counter(r['module']for r in links.values()if r['function']in old)
 write('modules',[dict(module=m,prior_linked=prior[m],linked_in_place=n,newly_linked=n-prior[m],active_together_peak=n,new_timing_samples=0)for m,n in sorted(modules.items())])
 candidates=[];providers=[];fields=[];provided={};sources=json.loads(read('candidates.json'));pub=a.phase=='public';prepared=[(x,'public-prepare/'if pub else'prepare/')for x in json.loads(read('public-prepared.json'if pub else'prepared.json'))]
 if followup:sources+=json.loads(read('dependent-candidates.json'));prepared.extend((x,'public-dependent-prepare/'if pub else'dependent-prepare/')for x in json.loads(read('public-dependent-prepared.json'if pub else'dependent-prepared.json')))
 source={r['function']:r for r in sources}
 loads={r['function']:r for r in table(prefix+'compiled/functions.csv')}
 for row,preparation in prepared:
  name=row['function'];s=source[name];folder=preparation+str(s['id'])+'/component/'
  if(a.run/(folder+'providers-0.json.gz')).exists():imports=json.loads(read(folder+'providers-0.json'))
  else:
   undefined=set(read(folder+'provider-needs-0-0.log').split());imports={r['function']:dict(ir=str(Path(r['object']).with_name('component-final.bc')),fields=r['fields'])for r in base if r['function']in undefined}
  provided[name]=set(imports)
  if row['status']=='emitted':reason=''
  elif(a.run/(folder+'closure-selection.json.gz')).exists():reason=json.dumps(json.loads(read(folder+'closure-selection.json')))
  else:reason=read(folder+'provider-imports-0-0.log').strip().splitlines()[-1]
  load=loads.get(name,{})
  if load.get('load_first','0')!='0':reason=' | '.join(read(prefix+'compiled/'+name+'-first.verifier').strip().splitlines()[-6:])
  candidates.append(dict(function=name,module=row['module'],source_id=s['id'],ir_sha256=s['ir_sha256'],emitted=row['status']=='emitted',load_first=load.get('load_first',''),load_second=load.get('load_second',''),newly_linked=name in new,reason=reason))
  providers.extend(dict(caller=name,provider=n,**data)for n,data in imports.items())
  if name in links:
   table_fields=read(folder+'fields.tsv');actual={tuple(r.values())for r in csv.DictReader(io.StringIO(table_fields),delimiter='\t')};defined={r['function']for r in table(prefix+'compiled/'+name+'-first.exports.csv')}
   for n,data in imports.items():
    expected=list(csv.DictReader(Path(data['fields']).open(),delimiter='\t'));selected=[r for r in expected if r['function']in defined];assert all(tuple(r.values())in actual for r in selected)
    fields.append(dict(caller=name,provider=n,existing_owner_rows=len(selected),all_owner_rows_preserved=True))
 assert len(candidates)==len(providers)==(2 if joining else 5 if followup else 4);write('candidates',candidates);write('providers',providers);write('provider-fields',fields)
 # Capture source calls and their imported compiled callees from actual JITs.
 ins=[];counts=[];calls=[]
 native_symbols={int(parts[0],16):parts[2]for line in subprocess.check_output(['llvm-nm-18','-n','--defined-only',str(a.native)],text=True).splitlines()if len(parts:=line.split())==3 and parts[1]in ['t','T']}
 for root in sorted(new):
  entries=table(prefix+'compiled/'+root+'-first.exports.csv');data=gzip.decompress((a.run/(prefix+'compiled')/(root+'-first.jit.gz')).read_bytes());addresses={int(r['address']):r['function']for r in entries}
  for r in entries:
   name=r['function']
   if name=='__wk_load_component':continue
   base=int(r['address']);offset=int(r['jit_offset']);binary=code/(root+'-'+name+'.bin');binary.write_bytes(data[offset:offset+int(r['jit_bytes'])]);text=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16','--adjust-vma='+str(base),str(binary)],text=True);binary.with_suffix('.asm.gz').write_bytes(gzip.compress(text.encode()));rows=list(instructions(text));counts.append(dict(root=root,function=name,form='jit',instructions=len(rows),bytes=int(r['jit_bytes'])))
   for address,raw,op in rows:
    b=bytes.fromhex(raw);target=''
    if len(b)==5 and b[0]==0xe8:
     dest=(address+5+int.from_bytes(b[1:5],'little',signed=True))%2**64;target=addresses.get(dest,native_symbols.get(dest,str(dest)));calls.append(dict(root=root,caller=name,offset=address-base,target=target,internal=dest in addresses))
    ins.append(dict(root=root,function=name,form='jit',offset=address-base,bytes=raw,instruction=op,target=target))
  assert all(any(r['root']==root and r['target']==n and r['internal']for r in calls)for n in provided[root])
  native_callees={r['target']for r in calls if r['root']==root and not r['internal']and r['target']in native_symbols.values()}if joining else set()
  for name in sorted({root}|provided[root]|native_callees):
   text=subprocess.check_output(['objdump','-d','--insn-width=16','--disassemble='+name,str(a.native)],text=True);(code/(root+'-native-'+name+'.asm.gz')).write_bytes(gzip.compress(text.encode()));rows=list(instructions(text));counts.append(dict(root=root,function=name,form='native',instructions=len(rows),bytes=sum(len(bytes.fromhex(raw))for _,raw,_ in rows)))
   ins.extend(dict(root=root,function=name,form='native',offset=hex(addr),bytes=raw,instruction=op,target='')for addr,raw,op in rows)
 for name,rows in [('code-counts',counts),('instructions',ins),('calls',calls)]:write(name,rows)
 if joining:
  controls=json.loads((a.run/'controls/summary.json').read_text());assert len(controls['controls'])==12 and controls['host_return_and_memory_pairs']==4097 and controls['idempotent_conversion'];write('controls',controls['controls'])
  callers=json.loads(read('code-imports/native-callers.json'));write('native-callers',callers)
  before=[line.strip()for line in read('actual-before.ll').splitlines()if 'call fastcc'in line]
  after=[line.strip()for line in read('actual-after.ll').splitlines()if re.search(r'\bcall\b',line)]
  changes=[dict(before=line,after=line.replace('call fastcc','call'),operands_and_attributes_unchanged=line.replace('call fastcc','call')in after)for line in before if line.replace('call fastcc','call')in after];assert len(changes)==1;write('ir-join',changes)
  automatic=json.loads(read('automatic-control.json'));assert automatic['emitted']==1 and all(automatic.values());write('automatic-control',[automatic])
 print(json.dumps(dict(linked=total,new=sorted(new),kernel_sched=modules['kernel/sched'],BusyBox=len(set(links)&members),entry_checks=len(patches),workload=work)))

def not_failure(arm):return not arm.endswith('failure')

if __name__=='__main__':main()
