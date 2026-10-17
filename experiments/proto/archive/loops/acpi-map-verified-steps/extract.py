#!/usr/bin/env python3
"""Extract range-lookup reads, taken edges and unchanged saved state."""
import argparse,csv,gzip,io,json,re,struct,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
HEAD=16;MAP_BASE=128;MAP_STRIDE=128;ADDRESS_BASE=0x100000000

def elf_sections(blob):
 assert blob[:6]==b'\x7fELF\x02\x01';offset=struct.unpack_from('<Q',blob,40)[0];stride,count,names=struct.unpack_from('<HHH',blob,58);headers=[struct.unpack_from('<IIQQQQIIQQ',blob,offset+i*stride) for i in range(count)];strings=blob[headers[names][4]:headers[names][4]+headers[names][5]]
 return {strings[h[0]:].split(b'\0',1)[0].decode():blob[h[4]:h[4]+h[5]] for h in headers if h[1]!=8}


def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);p.add_argument('--initial',type=Path,required=True);a=p.parse_args();raw=a.raw
 def read(n,folder=raw):return gzip.decompress((folder/(n+'.gz')).read_bytes()).decode()
 def rows(n,folder=raw):return list(csv.DictReader(io.StringIO(read(n,folder))))
 assert all(read(mode+'/control.rc').strip()=='0' for mode in ('native','compiled'))
 native=rows('native/cases.csv');cases=rows('compiled/cases.csv');assert len(native)==468 and len(cases)==936
 assert all(int(n['size'])<=0x7fffffff for n in native)
 assert 'zext nneg i32' in read('source.ll')
 assert all(n['errors']=='0' and n['result']==n['original']==n['expected'] for n in native)
 edges=[]
 for line in read('native/oracle.txt').splitlines():
  v=list(map(int,line.split()));id,result,count=v[:3];trace=[v[i:i+3] for i in range(3,len(v),3)];assert len(trace)==count and result==int(native[id]['result'])
  links=[(off,value) for off,flags,value in trace if flags==1552]
  assert links and links[0][0]==HEAD and all(flags in (16,528,1552) for _,flags,_ in trace)
  taken=max(0,sum(value!=ADDRESS_BASE+HEAD for _,value in links)-1)
  # Each taken source backedge has read the next link, while head exit has
  # no suspension. Build a separate position/count check from native events.
  nodes=[off for off,flags,value in trace if flags==16 and (off-MAP_BASE)%MAP_STRIDE==24]
  assert len(nodes)==sum(value!=ADDRESS_BASE+HEAD for _,value in links)
  fields={name:sum(flags==bits and (off-MAP_BASE)%MAP_STRIDE==field for off,flags,value in trace) for name,bits,field in [('phys',16,24),('size',16,32),('virt',528,16)]}
  assert fields['virt']==int(bool(result)) and fields['size']<=fields['phys']
  edges.append(dict(id=id,list_edges=taken,reads=count,volatile_links=len(links),phys=fields['phys'],size=fields['size'],virt=fields['virt'],result=result))
 assert len(edges)==468
 for c in cases:
  assert all(v=='0' for k,v in c.items() if k.endswith('_errors'))
  n=native[int(c['id'])];e=edges[int(c['id'])];q=int(c['quantum']);assert q in (1,16)
  assert (c['result'],c['reads'])==(n['result'],n['reads']);assert int(c['pending'])==e['list_edges']//q
  assert int(c['calls'])==int(c['pending'])+3 and int(c['phase1'])==int(c['pending'])
  if q==1:assert int(c['phase1'])==e['list_edges']
 assert rows('compiled/verdict.csv')==[{'cases':'936','errors':'0'}]
 measured=[];boundaries=[]
 for r in rows('compiled/admission.csv'):
  q=int(r['quantum']);log=read(f'compiled/{q}-verifier.log');stats=re.findall(r'processed (\d+) insns \(limit (\d+)\) max_states_per_insn (\d+) total_states (\d+) peak_states (\d+)',log);assert stats
  work,limit,maximum,total,peak=map(int,stats[-1]);assert limit==1000000
  shape=read(f'shape-{q}.log');m=re.search(r'slots,bytes,source_loops,step_loops,cuts,spill_values\n(\d+),(\d+),(\d+),(\d+),(\d+),(\d+)',shape);assert m
  slots,size,loops,remaining,cuts,spills=map(int,m.groups());assert loops==1 and (remaining,cuts)==((0,1) if q else (1,0))
  selected=[c for c in cases if int(c['quantum'])==q]
  if q:
   assert r['rc']=='0' and "('map_lookup_step') is safe for any args" in log
   if q==16:assert "('parser_group_16') is safe for any args" in log
   assert (slots,size,spills)==(20,160,14);rejection=''
   if q==1:
    for phase,latch,header in re.findall(r'source_edge,(\d+),([^\n,]+),([^\n,]+)',shape):
     key='list_edges'
     boundaries.append(dict(phase=phase,latch=latch,header=header,native_taken_backedges=sum(e[key] for e in edges),jit_pending_returns=sum(int(c['phase'+phase]) for c in selected),raw=str(raw)))
  else:
   assert r['rc']=='-22';m=re.search(r'infinite loop detected at insn \d+|The sequence of \d+ jumps is too complex\.|BPF program is too large\. Processed \d+ insn',log);assert m;rejection=m.group()
  measured.append(dict(quantum=q,load_rc=r['rc'],rejection=rejection,instructions=r['instructions'],jit_bytes=r['jit_bytes'],record_bytes=size,spills=spills,cuts=cuts,processed=work,limit=limit,total_states=total,peak_states=peak,independent_step=int(q!=0),independent_group=int(q==16),cases=len(selected),reads=sum(int(c['reads']) for c in selected),pending=sum(int(c['pending']) for c in selected),errors=0,raw=str(raw)))
 sel=json.loads(read('selection.json'));priority=[dict(function='acpi_map_vaddr_lookup',wk_archive=sel['wk_archive'],busybox_paths=sel['blocker']['functions'],cause=sel['blocker']['cause'],new_operations=0)]
 initial=rows('native/cases.csv',a.initial);initialcases=rows('compiled/cases.csv',a.initial)
 assert len(initial)==468 and len(initialcases)==936 and all(n['errors']=='0' for n in initial)
 assert sum(int(n['size'])>0x7fffffff for n in initial)==117
 for n in initial:n['input_domain']='outside retained nneg size assumption' if int(n['size'])>0x7fffffff else 'within retained nneg size assumption'
 attempts=[dict(attempt='name parser source inspection',stage='known stack-address local; no repeated compilation or guest',native_rc='unrun',compiled_rc='unrun',outside_size_domain=0,raw='results/proto-acpi-name-length-20261013-preflight'),dict(attempt='range source preflight',stage='one recursive canonical extraction',native_rc='unrun',compiled_rc='unrun',outside_size_domain=0,raw='results/proto-acpi-map-20261013-preflight'),dict(attempt='01',stage='both guests match; 117 original inputs violate retained nneg size assumption; diagnostic only for those rows',native_rc=0,compiled_rc=0,outside_size_domain=117,raw=str(a.initial)),dict(attempt='02',stage='replace UINT_MAX by INT_MAX only in fixture; both fresh guests pass; source and split unchanged',native_rc=0,compiled_rc=0,outside_size_domain=0,raw=str(raw))]
 comparisons=[]
 for name in ('0.o','1.o','16.o','native.o'):
  old=elf_sections(gzip.decompress((a.initial/(name+'.gz')).read_bytes()));new=elf_sections(gzip.decompress((raw/(name+'.gz')).read_bytes()))
  for section in (('.text','.rela.text') if name=='native.o' else ('.text','tc','.rel.text','.reltc')):
   assert old[section]==new[section];comparisons.append(dict(object=name,section=section,bytes=len(new[section]),same=1,sha256=hashlib.sha256(new[section]).hexdigest(),before=str(a.initial),after=str(raw)))
 outputs=[('initial-native.csv',initial),('code-comparison.csv',comparisons),('measurements.csv',measured),('boundaries.csv',boundaries),('native-edges.csv',edges),('native.csv',native),('cases.csv',cases),('priority.csv',priority),('attempts.csv',attempts)]
 source=read('shape-1.log').split('PRE_CUT_BEGIN\n',1)[1].split('PRE_CUT_END',1)[0];precut={m[1]:m[2] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$',source,re.M)};ir=read('1.ll');begin=re.search(r'define[^\n]*@map_lookup_step\(',ir).start();body=ir[begin:ir.index('\n}',begin)+2];postcut={m[1]:m[2].split(', !dbg',1)[0] for m in re.finditer(r'^\s*(%[\w.]+) = (.*)$',body,re.M)};slots={m[1]:int(m[2]) for m in re.finditer(r'(%state\.slot\w*) = getelementptr i64, ptr %state, i64 (\d+)',body)}
 def origin(value,visited=None):
  visited=set() if visited is None else visited
  if value in visited or value in precut:return value
  visited.add(value);statement=postcut.get(value,'')
  if statement.startswith(('ptrtoint ','inttoptr ','zext ','trunc ','bitcast ')):
   operands=re.findall(r'%[\w.]+',statement)
   if operands:return origin(operands[0],visited)
  return value
 stored={}
 for m in re.finditer(r'store i64 ([^,]+), ptr (%state\.slot\w*)',body):
  cell=slots[m[2]]
  if cell>=6:stored.setdefault(cell,origin(m[1]))
 assert set(stored)==set(range(6,20));definitions={};uses=[];block=''
 for line in source.splitlines():
  label=re.match(r'^([\w.]+):',line)
  if label:block=label[1]
  d=re.match(r'^\s*(%[\w.]+) = (.*)$',line);statement=d[2] if d else line
  if d:definitions[d[1]]=(block,statement)
  if line.startswith(' '):uses.append((block,statement))
 phis=[v for v,(_,s) in definitions.items() if s.startswith('phi ')];cross=[v for v,(home,s) in definitions.items() if not s.startswith(('phi ','alloca ')) and any(v in re.findall(r'%[\w.]+',u) and (home!=b or u.startswith('phi ')) for b,u in uses)];original={6+i:v for i,v in enumerate(cross+phis)};saved=[]
 for cell,first in sorted(stored.items()):
  value=original.get(cell,first);statement=precut.get(value,postcut.get(value,'constant or generated reload'));operands=re.findall(r'%state\.slot\w*',statement);kind='cross-block value' if cell<6+len(cross) else 'PHI' if cell<6+len(cross)+len(phis) else 'generated PHI reload';saved.append(dict(cell=cell,storage_bits=64,kind=kind,source_value=value,source_statement=statement,first_written_value=first,referenced_cell=slots[operands[0]] if kind=='generated PHI reload' and operands else ''))
 outputs += [('saved-values.csv',saved),('source-values.csv',[dict(value=v,instruction=s) for v,s in precut.items()])]
 outputs.append(('selection.csv',[dict(function='acpi_ns_get_internal_name_length',decision='source inspection only; same stack-address local as earlier acpi_ps_get_arg; no compile or guest repeated',raw='results/proto-acpi-name-length-20261013-preflight'),dict(function='acpi_map_vaddr_lookup',decision='unmeasured 838-path list/range lookup; measured here',raw=str(raw))]))
 for name,data in outputs:
  with (HERE/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
  assert (HERE/name).stat().st_size<=1000000
 print(json.dumps(dict(original_calls=len(native),comparisons=len(cases),reads=sum(int(c['reads']) for c in cases),pending=sum(int(c['pending']) for c in cases),errors=0,measurements=measured,boundaries=boundaries)))
if __name__=='__main__':main()
