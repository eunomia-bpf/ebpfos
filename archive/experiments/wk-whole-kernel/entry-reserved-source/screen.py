from pathlib import Path
import bisect,csv,gzip,json,mmap,struct,hashlib
R=Path('/workspaces/repository');image=R/'results/rt-link-gap-20261018-01/reservations-fixed/execution-image/vmlinux';raw=R/'results/wk-open-image-20261018T032107Z'
# Read canonical ELF in place. This is a geometry-only screen, not ABI admission.
with image.open('rb')as f:
 m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ);assert m[:6]==b'\x7fELF\x02\x01';h=struct.unpack_from('<16sHHIQQQIHHHHHH',m);sections=[struct.unpack_from('<IIQQQQIIQQ',m,h[6]+i*h[11])for i in range(h[12])];syms={}
 for sh in sections:
  if sh[1]!=2:continue
  strings=sections[sh[6]];data=m[strings[4]:strings[4]+strings[5]]
  for at in range(sh[4],sh[4]+sh[5],sh[9]):
   name,info,other,idx,value,size=struct.unpack_from('<IBBHQQ',m,at)
   if value and idx<len(sections):syms.setdefault(data[name:data.find(b'\0',name)].decode(),[]).append((value,size,idx))
 def one(n):assert len(syms[n])==1;return syms[n][0][0]
 def readaddr(addr,size):
  sh=next(s for s in sections if s[1]==1 and s[3]<=addr<=addr+size<=s[3]+s[5]);return m[sh[4]+addr-sh[3]:sh[4]+addr-sh[3]+size]
 table=struct.unpack('<Q',readaddr(one('ebpfos_native_entry_functions'),8))[0];count=struct.unpack('<I',readaddr(one('ebpfos_native_entry_function_count'),4))[0];reservations=set(struct.unpack('<'+'Q'*count,readaddr(table,count*8)));print('reserved',count)
 lo,hi=one('__start_mcount_loc'),one('__stop_mcount_loc');sh=next(s for s in sections if s[3]<=lo<=hi<=s[3]+s[5]);sites=sorted(struct.unpack_from('<Q',m,sh[4]+at-sh[3])[0]for at in range(lo,hi,8));textlo,texthi=one('_stext'),one('_etext')
 inventory={r['function']:r for r in csv.DictReader(open('/workspaces/canonical/20261006-2d3e88d9f/inventory/functions.tsv'),delimiter='\t')};bb={r['function']for r in csv.DictReader((R/'experiments/m2-busybox-set/canonical-executed.tsv').open(),delimiter='\t')};linked={r['function']for r in csv.DictReader((R/'experiments/wk-whole-kernel/linked-coverage/functions.csv').open())};tried=set()
 for base in [R/'archive/experiments/wk-whole-kernel',R/'archive/experiments/rt-live']:
  for p in base.rglob('*.csv'):
   if p.name not in ['entry-offers.csv','candidates.csv','preparation.csv','runtime-refusals.csv','entry-refusals.csv']:continue
   for r in csv.DictReader(p.open()):
    if r.get('function'):tried.add(r['function'])
 selected=[];eligible=[];checkpoint=json.loads(gzip.decompress((raw/'stream-publication.json.gz').read_bytes()))
 for i in range(checkpoint['batch']+1):
  for r in map(json.loads,gzip.open(raw/'batches'/f'{i:04d}'/'per-function.jsonl.gz','rt')):
   n=r['function']
   if not r.get('admitted')or r.get('load_verification')!='admitted'or n in linked  or len(syms.get(n,[]))!=1:continue
   addr,size,idx=syms[n][0];j=bisect.bisect_left(sites,addr)
   if not textlo<=addr<texthi or addr not in reservations or size<9:continue
   pass # Geometry is a screen;the shared C++ reader checks the complete reservation table.
   a=dict(id=r['id'],function=n,instructions=r['instructions'],batch=i,section='.text',source=inventory[n]['source'],BusyBox=n in bb,source_unit_sha256=hashlib.sha256(gzip.decompress((raw/'units'/f"{r['id']}.bc.gz").read_bytes())).hexdigest(),complete_source_load_admitted=True,prior_materialized_entry_attempt=False,native_symbol=addr,native_trace_site=addr+4,native_slot_bytes=readaddr(addr,9).hex(),ABI_screen='unmeasured; source and emitted entry contracts must still pass')
   eligible.append(a)
logic=[r for r in eligible if not r['function'].startswith(('__bpf_trace_','__probestub_'))];print(json.dumps(dict(checkpoint=checkpoint,all_reserved_admitted=len(eligible),logic=logic)));Path('/tmp/wk-reserved-selection.json').write_text(json.dumps(logic));Path('/tmp/wk-reserved-eligible.json').write_text(json.dumps(eligible))
