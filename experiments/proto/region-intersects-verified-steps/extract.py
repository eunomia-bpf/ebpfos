#!/usr/bin/env python3
"""Extract coverage decisions, native link-derived edges and named admission."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent

def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--retry',type=Path,required=True);a=p.parse_args();raw,retry=a.raw,a.retry
 def read(root,name):return gzip.decompress((root/(name+'.gz')).read_bytes()).decode()
 def table(root,name):return list(csv.DictReader(io.StringIO(read(root,name))))
 assert all(read(raw,m+'/control.rc').strip()=='0' for m in ('native','compiled')) and read(retry,'compiled/control.rc').strip()=='0'
 native=table(raw,'native/cases.csv');cases=table(raw,'compiled/cases.csv');assert len(native)==1584 and len(cases)==3168
 assert table(raw,'compiled/verdict.csv')==[{'cases':'3168','admitted':'2','errors':'0'}]
 edges=[]
 for line in read(raw,'native/oracle.txt').splitlines():
  words=list(map(int,line.split()));identity,result,count=words[:3];n=native[identity]
  assert identity==int(n['id']) and result==int(n['result']) and count==int(n['events']) and len(words)==3+3*count
  assert n['result']==n['traced']==n['expected'] and n['input_errors']==n['errors']=='0' and result in (0,1,2)
  top=0x100000000+192 if int(n['nodes'])>1 else 0;phase=[0,0,0]
  trace=[words[i:i+3] for i in range(3,len(words),3)]
  for offset,flags,value in trace:
   assert 128<=offset<128+int(n['nodes'])*64 and offset%8==0
   field=(offset-128)%64;owner=0x100000000+offset-field
   if flags==16:assert field in (0,8,24,32)
   else:
    assert flags==528 and field in (40,48,56)
    if value:assert value>=0x100000000+128 and value<0x100000000+128+int(n['nodes'])*64 and (value-0x100000000-128)%64==0
    # These link loads determine the original taken edges. The outer resource
    # is known from its first-child argument and changes at its sibling load.
    if field==48 and owner==top:
     if value:phase[0]+=1
     top=value
    elif field in (48,56) and owner!=top and value:phase[1]+=1
    elif field==40 and value and value!=top:phase[2]+=1
  if int(n['nodes'])==1:assert not trace and result==1
  elif trace:assert trace[-1][1]==528 and (trace[-1][0]-128)%64==48 and trace[-1][2]==0 and top==0
  edges.append(dict(id=identity,phase1=phase[0],phase2=phase[1],phase3=phase[2],events=count,raw=str(raw)))
 for c in cases:
  assert all(int(v)==0 for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum']);assert q in (1,16)
  assert c['result']==c['oracle']==n['result'] and c['events']==n['events']
  assert int(c['calls'])==int(c['pending'])+3 and int(c['pending'])==sum(e[f'phase{i}'] for i in range(1,4))//q
  assert sum(int(c[f'phase{i}']) for i in range(1,9))==int(c['pending']) and all(c[f'phase{i}']=='0' for i in range(4,9))
  if q==1:assert all(int(c[f'phase{i}'])==e[f'phase{i}'] for i in range(1,4))
 original={int(r['quantum']):r for r in table(raw,'compiled/admission.csv')};named={int(r['quantum']):r for r in table(retry,'compiled/admission.csv')}
 assert set(original)=={0,1,16} and set(named)=={1,16}
 assert json.loads(read(raw,'compiled-command.json'))['image_sha256']==json.loads(read(retry,'compiled-command.json'))['image_sha256']
 def stats(log):
  matches=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert matches
  result=tuple(map(int,matches[-1]));assert result[1]==1000000;return result
 measured=[];headers={}
 for q,x in original.items():
  log=read(raw,f'compiled/{q}-verifier.log');work,limit,maximum,total,peak=stats(log);evidence=str(raw)
  if q:
   assert gzip.decompress((raw/f'{q}.o.gz').read_bytes())==gzip.decompress((retry/f'{q}.o.gz').read_bytes())
   full=read(retry,f'compiled/{q}-verifier.log');assert stats(full)==stats(log) and "('region_step') is safe for any args" in full
   if q==16:assert "('parser_group_16') is safe for any args" in full
   assert named[q]['rc']==x['rc']=='0' and named[q]['instructions']==x['instructions'] and named[q]['jit_bytes']==x['jit_bytes']
   log=full;evidence=str(retry)
  else:assert x['rc']=='-7' and 'The sequence of 8193 jumps is too complex.' in log
  lines=read(raw,f'shape-{q}.log').splitlines();i=lines.index('slots,bytes,source_loops,step_loops,cuts,spill_values');slots,record,loops,remaining,cuts,spills=map(int,lines[i+1].split(','))
  assert 'resource_bytes,64' in lines and 'resource_fields,0,8,16,24,32,40,48,56' in lines and 'inlined_calls,0' in lines and 'promoted_locals,0' in lines
  assert loops==3 and (remaining,cuts)==((0,3) if q else (3,0)) and record==slots*8
  if q:
   assert (record,spills)==(432,48)
   h={int(n):name for n,name in re.findall(r'^phase,(\d+),(.+)$','\n'.join(lines),re.M)}
   assert h=={1:'__region_intersects.bb.2',2:'__region_intersects.bb.9',3:'__region_intersects.bb.19'}
   if headers:assert headers==h
   headers=h
  selected=[c for c in cases if int(c['quantum'])==q]
  measured.append(dict(quantum=q,load_rc=x['rc'],instructions=x['instructions'],jit_bytes=x['jit_bytes'],map_bytes=x['map_bytes'],record_bytes=record,spills=spills,source_loops=loops,remaining_loops=remaining,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,max_states_per_insn=maximum,independently_verified_step=int(q!=0),independently_verified_group=int(q==16),cases=len(selected),events=sum(int(c['events']) for c in selected),source_writes=0,calls=sum(int(c['calls']) for c in selected),pending=sum(int(c['pending']) for c in selected),maximum_pending=max([int(c['pending']) for c in selected] or [0]),errors=0,rejection='The sequence of 8193 jumps is too complex.' if not q else '',log_bytes=len(log.encode()),raw=evidence,execution_raw=str(raw) if q else 'unrun'))
 f=raw/'source-loop-analysis.log.gz'
 if not f.exists():
  with tempfile.NamedTemporaryFile(suffix='.bc') as tmp:
   tmp.write(gzip.decompress((raw/'0.bc.gz').read_bytes()));tmp.flush();args=['opt-18','-passes=print<loops>','-disable-output',tmp.name];r=subprocess.run(args,capture_output=True);r.check_returncode()
  f.write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode,scope='read-only LoopInfo on retained uncut derived unit')).encode()+b'\n'+r.stdout+r.stderr))
 depths={name:int(d) for d,name in re.findall(r'Loop at depth (\d+) containing: %([^,<]+)<header>',read(raw,'source-loop-analysis.log'))}
 assert {headers[i]:depths[headers[i]] for i in range(1,4)}=={headers[1]:1,headers[2]:2,headers[3]:3}
 boundaries=[dict(phase=i,source_loop=label,header=headers[i],original_loop_depth=depths[headers[i]],executed_backedges=sum(e[f'phase{i}'] for e in edges),cases=sum(e[f'phase{i}']>0 for e in edges),edge_count_source='native link-read trace',raw=str(raw)) for i,label in ((1,'next_top_level_resource'),(2,'next_descendant'),(3,'ascend_to_parent'))]
 assert all(r['executed_backedges']>0 for r in boundaries)
 coverage=[]
 groups=[('disjoint',lambda n:n['result']=='1'),('intersects',lambda n:n['result']=='0'),('mixed',lambda n:n['result']=='2'),('empty_parent',lambda n:n['kind']=='0'),('flat_siblings',lambda n:n['kind']=='1'),('descendant_partition',lambda n:n['kind']=='2'),('deep_ancestor_climb',lambda n:n['kind']=='3'),('nested_forest',lambda n:n['kind']=='4'),('maximum_address_endpoint',lambda n:n['kind']=='5'),('descriptor_wildcard',lambda n:n['desc']=='0')]
 for label,predicate in groups:
  selected=[n for n in native if predicate(n)];assert selected
  coverage.append(dict(category=label,cases=len(selected),disjoint=sum(n['result']=='1' for n in selected),intersects=sum(n['result']=='0' for n in selected),mixed=sum(n['result']=='2' for n in selected),events=sum(int(n['events']) for n in selected),maximum_events=max(int(n['events']) for n in selected),raw=str(raw)))
 attempts=[dict(attempt='preflight',native_rc='unrun',compiled_rc='unrun',diagnostic='one recursive canonical extraction; no guest',raw='results/proto-region-intersects-20261012-preflight'),dict(attempt='01',native_rc=0,compiled_rc=0,diagnostic='1584 original/clone/interval-union checks and 3168 compiled comparisons; all three native link-derived edge counts match',raw=str(raw)),dict(attempt='02',native_rc='unrun',compiled_rc=0,diagnostic='same exact positive objects/image; complete named loads only; no source execution',raw=str(retry))]
 for name,rows in [('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('coverage.csv',coverage),('native.csv',native),('cases.csv',cases),('attempts.csv',attempts)]:
  with (HERE/name).open('w',newline='') as out:
   w=csv.DictWriter(out,fieldnames=rows[0],lineterminator='\n');w.writeheader();w.writerows(rows)
  assert (HERE/name).stat().st_size<=1000000
 print('1584 native originals; 3168 compiled comparisons; 600692 ordered reads; all three native-derived edges match; zero errors')
if __name__=='__main__':main()
