#!/usr/bin/env python3
"""Extract scoped arrivals, distinct-version switches and actual JIT code."""
import argparse,csv,difflib,gzip,io,json,re,subprocess
from collections import Counter
from pathlib import Path
from machine_code import instructions

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['run','out','native']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);code=a.run/'code';code.mkdir(exist_ok=True)
 def read(path):return gzip.decompress((a.run/(path+'.gz')).read_bytes()).decode()
 def table(path):return list(csv.DictReader(io.StringIO(read(path))))
 def write(path,rows):
  assert rows
  with(a.out/path).open('w',newline='')as f:
   w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows({k:v.rstrip()if isinstance(v,str)else v for k,v in row.items()}for row in rows)
  assert(a.out/path).stat().st_size<=1000000
 def blocks(arm):
  text=read(arm+'/workload.log');ms=list(re.finditer(r'RT_WORK_BLOCK_BEGIN (\d+) (\d+)\n(.*?)RT_WORK_BLOCK_END \1 \2 (\d+)\n',text,re.S));assert ms and all(m[4]=='0'for m in ms);return ms,text[ms[-1].end():]
 baseline=json.loads(read('baseline.json'));old={r['function']for r in baseline};assert len(old)==181
 links={r['function']:r for r in table('compiled/linked.csv')};new=set(links)-old;assert old<=set(links)and len(new)==1 and len(links)==182
 versions=table('compiled/versions.csv');changed={r['function']for r in versions if r['distinct_objects']=='1'};assert len(changed)==10
 oracle,_=blocks('native');body=oracle[0][3];assert all(m[3]==body for m in oracle)
 arms=[];work=[];patches=[];progress=[];journals=[];jit=[];pairs=[]
 for arm in ['native','compiled','failure','invalid-pair/compiled']:
  s=json.loads(read(arm+'/summary.json'));bad=arm.startswith('invalid-pair/');rc=int(read(arm+'/controller.rc'))
  assert rc==s['errors']==int(bad)and s['new_timing_samples']==s['cold_failures']==0
  assert s['workload_ok']==(arm in ['native','compiled']);arms.append(dict(arm=arm,controller_rc=rc,**s));own={r['function']:r for r in table(arm+'/linked.csv')}
  pr=table(arm+'/progress.csv');progress.extend(dict(arm=arm,**r)for r in pr)
  if arm!='native':
   assert set(own)==(old if bad else set(links))and s['linked_in_place']==s['peak_active']==s['rolled_back']==len(own)
   assert [int(r['total_functions'])for r in pr]==([181]if bad else[181,182])and s['load_failures']==(0 if bad else 3)
  js=table(arm+'/journal.csv');journals.extend(dict(arm=arm,**r)for r in js)
  for i in range(s['waves']):
   for step,state in [('invalid','-1'),('open','0'),('publish','1'),('close','-1')]+([]if bad else[('update','2')]):
    r=next(r for r in js if r['step']==f'wave{i}-{step}');assert r['transport_rc']=='0'and r['active_version']==state
    assert int(r['result'])<0 if step=='invalid'else r['result']=='0'
  for r in table(arm+'/entry-bytes.csv'):
   assert r['matched']=='1';v=int(r['version']);decoded=''
   if v:
    raw=int(r['word0']).to_bytes(8,'little')+int(r['word1']).to_bytes(8,'little');decoded=(int(r['trace_address'])+5+int.from_bytes(raw[1:5],'little',signed=True))%2**64
    assert raw[0]==0xe9 and decoded==int(r['target'])==int(own[r['function']]['first_target'if v==1 else'second_target'])
   patches.append(dict(arm=arm,**r,decoded_target=decoded))
  ms,tail=blocks(arm);assert all(m[3]==body for m in ms);final=sum(int(m[2])==len(links)for m in ms)
  if arm=='compiled':assert final and not tail
  work.append(dict(arm=arm,complete_blocks=len(ms),full182_cohort_blocks=final,all_complete_bodies_equal_native=True,partial_tail_bytes=len(tail)))
  for r in table(arm+'/versions.csv'):
   assert int(r['first_btf_id'])==int(r['second_btf_id'])>0;pairs.append(dict(arm=arm,**r))
  for path in sorted((a.run/arm).glob('*.exports.csv.gz')):
   prefix=path.name.removesuffix('.exports.csv.gz');name,version=prefix.rsplit('-',1);data=gzip.decompress((path.parent/(prefix+'.jit.gz')).read_bytes());root=next(r for r in table(arm+'/'+prefix+'.exports.csv')if r['function']==name)
   assert int(root['address'])==int(own[name][version+'_target'])and int(root['jit_offset'])+int(root['jit_bytes'])<=len(data);jit.append(dict(arm=arm,root=name,version=version,**root,total_jit_bytes=len(data)))
 for name,rows in [('arms',arms),('workload',work),('entry-bytes',patches),('progress',progress),('journals',journals),('jit-roots',jit),('versions',pairs)]:write(name+'.csv',rows)
 members={r['function']for r in csv.DictReader((Path(__file__).with_name('busybox-link-data')/'functions.csv').open())if r['canonical_BusyBox_member']=='True'}
 assert len(set(links)&members)==49
 write('functions.csv',[dict(**r,newly_linked=name in new,distinct_version_objects=name in changed,canonical_BusyBox_member=name in members,execution_hits='not measured',per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns='',binding_jump_instructions=1)for name,r in links.items()])
 modules=Counter(r['module']for r in links.values());prior=Counter(r['module']for r in links.values()if r['function']in old)
 write('modules.csv',[dict(module=m,prior_linked=prior[m],linked_in_place=n,newly_linked=n-prior[m],active_together_peak=n,new_timing_samples=0)for m,n in sorted(modules.items())])
 source={r['function']:r for r in json.loads(read('candidates.json'))};loads={r['function']:r for r in table('compiled/functions.csv')};candidates=[]
 for x in json.loads(read('prepared.json')):
  name=x['function'];s=source[name];load=loads.get(name);reason=''
  if load and load['load_first']!='0':
   lines=read('compiled/'+name+'-first.verifier').splitlines();reason=next(line for line in lines if 'replacement requires'in line or 'must be referenced or trusted'in line)
  if x['status']!='emitted':
   folder=a.run/'prepare'/str(s['id']);selection=folder/'component/closure-selection.json.gz'
   if selection.exists():reason=json.dumps(json.loads(gzip.decompress(selection.read_bytes())))
   else:reason=read('prepare/'+str(s['id'])+'/'+x['stage']+'.log').strip().splitlines()[-1]
  candidates.append(dict(module=s['module'],function=name,source_id=s['id'],ir_sha256=s['ir_sha256'],prepared=x['status']=='emitted',preparation_stage=x.get('stage',''),load_first=load['load_first']if load else'',load_second=load['load_second']if load else'',cold_link=load['cold_link']if load else'',newly_linked=name in new,reason=reason,per_function_differential='not measured',per_call_median_ns='',per_call_tail_ns=''))
 assert len(candidates)==9 and sum(x['prepared']for x in candidates)==4;write('candidates.csv',candidates)
 # Disassemble real first/second exports from the SAME guest, including helpers.
 ins=[];counts=[];diffs=[]
 for root in sorted(changed|new):
  forms={}
  for version in ['first','second']:
   entries=table('compiled/'+root+'-'+version+'.exports.csv');data=gzip.decompress((a.run/'compiled'/(root+'-'+version+'.jit.gz')).read_bytes());byaddress={int(x['address']):x['function']for x in entries};forms[version]={}
   for x in entries:
    name=x['function']
    if name!=root and not name.startswith('__ebpfos_read_'):continue
    offset=int(x['jit_offset']);body=data[offset:offset+int(x['jit_bytes'])];binary=code/(root+'-'+version+'-'+name+'.bin');binary.write_bytes(body);base=int(x['address'])
    text=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--insn-width=16','--adjust-vma='+str(base),str(binary)],text=True);binary.with_suffix('.asm.gz').write_bytes(gzip.compress(text.encode()));seq=[]
    for address,raw,op in instructions(text):
     opcode,*rest=op.split(None,1);operand=rest[0]if rest else'';b=bytes.fromhex(raw);normalized=op
     if opcode.startswith('call')and len(b)==5 and b[0]==0xe8:
      dest=(address+5+int.from_bytes(b[1:5],'little',signed=True))%2**64;normalized=opcode+' '+byaddress.get(dest,str(dest))
     elif opcode.startswith('j'):
      m=re.match(r'(?:0x)?([0-9a-f]+)',operand)
      if m:normalized=opcode+' local+'+str(int(m[1],16)-base)
     row=dict(root=root,function=name,version=version,offset=address-base,bytes=raw,normalized=normalized);ins.append(row);seq.append(row)
    forms[version][name]=(body,seq)
  assert forms['first'].keys()==forms['second'].keys()
  for name,(before,seq)in forms['first'].items():
   after,other=forms['second'][name];counts.append(dict(root=root,function=name,instructions_first=len(seq),instructions_second=len(other),removed_instructions=len(seq)-len(other),bytes_first=len(before),bytes_second=len(after),body_bytes_equal=before==after))
   if name!=root:assert before==after
   matcher=difflib.SequenceMatcher(a=[x['normalized']for x in seq],b=[x['normalized']for x in other],autojunk=False)
   for tag,i,j,k,l in matcher.get_opcodes():
    if tag!='equal':diffs.append(dict(root=root,function=name,change=tag,first='; '.join(x['normalized']for x in seq[i:j]),second='; '.join(x['normalized']for x in other[k:l])))
  native=subprocess.check_output(['objdump','-d','--insn-width=16','--disassemble='+root,str(a.native)],text=True);(code/(root+'-native.asm.gz')).write_bytes(gzip.compress(native.encode()))
  ins.extend(dict(root=root,function=root,version='native',offset=hex(address),bytes=raw,normalized=op)for address,raw,op in instructions(native))
 assert sum(x['removed_instructions']for x in counts)==140
 for name,rows in [('jit-instructions',ins),('code-counts',counts),('instruction-diffs',diffs)]:write(name+'.csv',rows)
 print(json.dumps(dict(linked=len(links),new=sorted(new),distinct_versions=len(changed),modules=modules,entry_checks=len(patches),workload=work)))

if __name__=='__main__':main()
