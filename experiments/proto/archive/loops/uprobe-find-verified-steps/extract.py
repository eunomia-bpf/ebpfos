#!/usr/bin/env python3
"""Extract positive returns, negative retries, captured roots and named loads."""
import argparse,csv,gzip,io,json,re,tempfile,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=0x100000000

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);a=p.parse_args();raw,retry=a.raw,a.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,m+'/control.rc').strip()=='0' for m in ('native','compiled')) and read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv');assert len(native)==432 and len(cases)==864
 assert table(raw,'compiled/verdict.csv')==[{'cases':'864','admitted':'2','errors':'0'}]
 edges=[]
 for line in read(raw,'native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];n=native[identity];data=words[3:3+8224];control=words[3+8224:3+8224+16]
  trace=[words[i:i+3] for i in range(3+8224+16,len(words),3)];assert len(words)==3+8224+16+count*3 and len(trace)==count==int(n['events'])
  assert result==int(n['result']) and n['errors']==n['input_errors']=='0'
  mode,odd,tries,nodes=map(lambda k:int(n[k]),('mode','odd','retries','count'))
  assert control[6]==int(n['attempts']) and control[9]==int(n['validations']) and control[10]==int(n['root_reads']) and control[11]==int(n['publications']) and control[12]==0
  if mode==0:assert n['result']==n['initial']==n['final']
  elif mode==1:assert n['initial']=='0' and n['result']==n['final'] and result
  else:assert n['result']==n['initial'] and n['result']!=n['final'] and result and control[9]==0
  phase=[0,0,0];state='wait';seenOdd=False;sample=None;attempts=validations=roots=0
  for offset,flags,value in trace:
   if offset==72:
    assert flags==8 and 0<=value<=0xffffffff
    if state=='search':
     validations+=1
     if value!=sample:phase[0]+=1;state='wait';seenOdd=False
     else:state='absent'
    else:
     assert state=='wait'
     if not seenOdd:attempts+=1
     if value&1:
      if seenOdd:phase[1]+=1
      seenOdd=True
     else:sample=value;state='ready'
   elif offset==64:
    assert flags==528 and state=='ready';state='search';roots+=1
    expectedRoot=control[1] if mode==1 and attempts>tries else control[0]
    assert value==expectedRoot
   else:
    assert state=='search' and 256<=offset<256+2*nodes*256
    field=(offset-256)%256
    assert (flags,field) in ((528,8),(528,16),(528,128),(16,168)) and value==data[offset//8]
    if field in (8,16) and value:phase[2]+=1
    if flags==528 and field!=128 and value:assert BASE+256<=value<BASE+256+2*nodes*256 and (value-BASE-256)%256==0
    if field==128:assert BASE+128<=value<BASE+256 and (value-BASE-128)%8==0
  assert attempts==int(n['attempts']) and roots==attempts==int(n['root_reads']) and validations==int(n['validations'])
  assert phase[0]==validations-(not bool(result)) and phase[1]==attempts*max(0,odd-1)
  if result:
   assert state=='search' and trace[-1]==[result-BASE+168,16,(int(n['bias'])+2*(int(n['target'])%16)+(not int(n['hit'])))&((1<<64)-1)]
  else:assert state=='absent' and trace[-1]==[72,8,sample]
  edges.append(dict(id=identity,phase1=phase[0],phase2=phase[1],phase3=phase[2],attempts=attempts,validations=validations,root_reads=roots,found=int(bool(result)),raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum']);assert q in (1,16)
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  total=sum(e[f'phase{i}'] for i in range(1,4));assert int(c['pending'])==total//q and int(c['calls'])==int(c['pending'])+3
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(4,9))
  if q==1:assert all(int(c[f'phase{i}'])==e[f'phase{i}'] for i in range(1,4))
 original={int(r['quantum']):r for r in table(raw,'compiled/admission.csv')};named={int(r['quantum']):r for r in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  m=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert m
  v=tuple(map(int,m[-1]));assert v[1]==1000000;return v
 measured=[];headers={}
 for q,x in original.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw)
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log) and "('uprobe_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   log=full;evidence=str(retry)
  else:assert x['rc']=='-22' and 'infinite loop detected at insn 57' in log
  lines=read(raw,f'shape-{q}.log').splitlines();i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[i+1].split(','))
  assert 'uprobe_bytes,232' in lines and 'read_fields,root,64,sequence,72,right,8,left,16,inode,128,offset,168' in lines
  assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0)) and record==slots*8
  if q:
   assert (slots,record,spills)==(22,176,16)
   h={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
   assert h=={1:'find_uprobe_rcu.bb.1',2:'find_uprobe_rcu.bb.2',3:'find_uprobe_rcu.bb.4'}
   if headers:assert headers==h
   headers=h
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q!=0),independently_verified_group=int(q==16),schedule_cases=len(selected),events=sum(int(c['events']) for c in selected),source_writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,log_bytes=len(log.encode()),raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 f=raw/'source-loop-analysis.log.gz'
 if not f.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as tmp:
   tmp.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));tmp.flush();args=['opt-18','-passes=print<loops>','-disable-output',tmp.name];r=subprocess.run(args,capture_output=True);r.check_returncode()
  f.write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode,scope='read-only LoopInfo of retained uncut source fixture')).encode()+b'\n'+r.stdout+r.stderr))
 depths={name:int(d) for d,name in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',read(raw,'source-loop-analysis.log'))}
 assert [depths[headers[i]] for i in range(1,4)]==[1,2,2]
 boundaries=[dict(phase=i,source_loop=label,header=headers[i],original_loop_depth=depths[headers[i]],executed_backedges=sum(e[f'phase{i}'] for e in edges),cases=sum(e[f'phase{i}']>0 for e in edges),edge_count_source='native read trace',raw=str(raw)) for i,label in ((1,'negative_search_retry'),(2,'odd_sequence_wait'),(3,'tree_descent'))]
 coverage=[]
 groups=[('positive_search',lambda n:n['result']!='0'),('negative_search',lambda n:n['result']=='0'),('immutable_tree',lambda n:n['mode']=='0'),('publish_after_misses',lambda n:n['mode']=='1'),('publish_after_root_capture',lambda n:n['mode']=='2'),('balanced_shape',lambda n:n['shape']=='0'),('skewed_shape',lambda n:n['shape']!='0'),('negative_offset_keys',lambda n:int(n['bias'])<0)]
 for label,predicate in groups:
  sel=[n for n in native if predicate(n)];assert sel
  coverage.append(dict(category=label,schedule_cases=len(sel),original_stable_calls=len(sel)*2,found=sum(n['result']!='0' for n in sel),initial_final_differences=sum(n['initial']!=n['final'] for n in sel),validations=sum(int(n['validations']) for n in sel),events=sum(int(n['events']) for n in sel),maximum_events=max(int(n['events']) for n in sel),raw=str(raw)))
 attempts=[dict(attempt='preflight',native_rc='unrun',compiled_rc='unrun',diagnostic='one canonical recursive extraction; no guest',raw='results/proto-uprobe-find-20261012-preflight'),dict(attempt='01',native_rc='unrun',compiled_rc='unrun',diagnostic='C++ controller build refuses mixed unsigned/int initializer list; all three BPF objects emitted; no guest',raw='results/proto-uprobe-find-20261012-01'),dict(attempt='02',native_rc=0,compiled_rc=0,diagnostic='uniform unsigned initializer; 864 stable original calls and 864 scheduled compiled comparisons pass',raw=str(raw)),dict(attempt='03',native_rc='unrun',compiled_rc=0,diagnostic='same exact positive objects/image; named loads only; no source execution',raw=str(retry))]
 for name,rows in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('native.csv',native),('cases.csv',cases),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as out:
   w=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 print('864 stable originals; 864 compiled schedule comparisons; 81168 ordered reads; all three native-derived edges match; zero errors')
if __name__=='__main__':main()
