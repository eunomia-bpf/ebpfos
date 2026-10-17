#!/usr/bin/env python3
"""Check exact recorded inputs/outputs and retain medians, tails and refusals."""
from pathlib import Path
import argparse,csv,gzip,hashlib,io,json,re,statistics,struct,subprocess,yaml
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def data(p):return gzip.decompress(p.read_bytes()) if p.suffix=='.gz' else p.read_bytes()
def rows(p):return list(csv.DictReader(io.StringIO(data(p).decode())))
def write(name,rs):
 rs=list(rs)
 with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]),lineterminator='\n');w.writeheader();w.writerows(rs)
def elf_section(p,name):
 b=data(p);h=struct.unpack_from('<16sHHIQQQIHHHHHH',b);sh=[struct.unpack_from('<IIQQQQIIQQ',b,h[6]+i*h[11]) for i in range(h[12])];s=sh[h[13]];names=b[s[4]:s[4]+s[5]]
 for x in sh:
  if names[x[0]:names.index(0,x[0])].decode()==name:return b[x[4]:x[4]+x[5]]
 raise ValueError(name)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--native',required=True);p.add_argument('--compiled',required=True);a=p.parse_args();out=a.out;groups={};latency=[];frequencies={};all_rows=[];references={};admissions=[];bindings=[]
 for arm,label in [('native',a.native),('compiled',a.compiled)]:
  assert data(out/label/'control.rc.gz').strip()==b'0'
  for n in ['clock-before','clock-after']:assert data(out/label/(n+'.gz')).strip()==b'tsc'
  bs=rows(out/label/'bindings.csv.gz');frequencies[arm]=float(bs[0]['tsc_khz']);assert all(float(r['tsc_khz'])==frequencies[arm] for r in bs);bindings.extend(dict(arm=arm,**r) for r in bs)
  for r in rows(out/label/'samples.csv.gz'):
   reps=int(r['repetitions']);signature=tuple(r[k] for k in ['stime','utime','rtime','previous_u','previous_s']);result=(int(r['last_u']),int(r['last_s']));key=r['input'];assert int(r['sum_u'])==(result[0]*reps)&((1<<64)-1) and int(r['sum_s'])==(result[1]*reps)&((1<<64)-1)
   if key in references:assert references[key]==(signature,result)
   references[key]=(signature,result);key=(arm,r['mode'],r['copy'],r['input'],r['direct_native'],r['repetitions']);groups.setdefault(key,[]).append(int(r['ticks'])/reps);all_rows.append((arm,r))
  if arm=='compiled':
   admissions=rows(out/label/'admission.csv.gz');assert len(admissions)==15;assert sum(r['rc']=='0' for r in admissions)==12
   for r in admissions:
    log=data(out/label/(r['mode']+'-'+r['copy']+'.verifier.gz')).decode();limit=re.search(r'processed (\d+) insns \(limit 1000000\)',log);assert limit
    r['processed']=int(limit.group(1));r['limit']=1000000
    if r['mode']=='productfast':assert r['rc']=='-7' and r['processed']>1000000 and 'too large' in log
    else:assert r['rc']=='0' and r['processed']<=1000000
 assert len(all_rows)==42660 and len(references)==9;write('admission.csv',admissions);write('bindings.csv',bindings)
 def q(v,p):v=sorted(v);return v[min(len(v)-1,int((len(v)-1)*p))]
 for key,v in sorted(groups.items()):
  arm,mode,copy,name,direct,reps=key;latency.append(dict(arm=arm,mode=mode,copy=copy,input=name,direct_native=direct,repetitions=reps,windows=len(v),p50_ticks=statistics.median(v),p99_ticks=q(v,.99),max_ticks=max(v),p50_ns=statistics.median(v)*1e6/frequencies[arm],p99_ns=q(v,.99)*1e6/frequencies[arm],max_ns=max(v)*1e6/frequencies[arm]))
 write('latency.csv',latency);summary=[];contrasts=[]
 def median(arm,mode,copy,name,direct):return statistics.median(groups[(arm,mode,copy,name,direct,'32')])*1e6/frequencies[arm]
 for name in references:
  native=[median('native','native',str(c),name,'0') for c in range(3)]
  for mode in ['base','divfast','outline_control','outlined']:
   compiled=[median('compiled',mode,str(c),name,'0') for c in range(3)];controls=[median('compiled',mode,str(c),name,'1') for c in range(3)];summary.append(dict(input=name,mode=mode,native_ns=statistics.median(native),compiled_ns=statistics.median(compiled),control_ns=statistics.median(controls),min_copy_ns=min(compiled),max_copy_ns=max(compiled)))
  for copy in range(3):
   base=median('compiled','base',str(copy),name,'0');fast=median('compiled','divfast',str(copy),name,'0');control=median('compiled','outline_control',str(copy),name,'0');outlined=median('compiled','outlined',str(copy),name,'0');contrasts.append(dict(input=name,copy=copy,fast_minus_base_ns=fast-base,outline_control_minus_fast_ns=control-fast,outlined_minus_fast_ns=outlined-fast,outlined_minus_control_ns=outlined-control))
 write('summary.csv',summary);write('contrasts.csv',contrasts);write('inputs.csv',(dict(input=n,stime=v[0][0],utime=v[0][1],rtime=v[0][2],previous_u=v[0][3],previous_s=v[0][4],result_u=v[1][0],result_s=v[1][1]) for n,v in references.items()));frames=[];jit=[]
 for mode in ['base','divfast','productfast','outline_control','outlined']:
  for d in yaml.safe_load_all(data(out/(mode+'.mir.gz'))):
   if isinstance(d,dict) and d.get('name') in ['cputime_adjust','wide_product_quotient']:
    spills=[s for s in d.get('stack') or [] if s.get('type')=='spill-slot'];frames.append(dict(mode=mode,function=d['name'],spill_slots=len(spills),spill_bytes=sum(s['size'] for s in spills),stack_bytes=d['frameInfo']['stackSize']))
 for r in admissions:
  if r['rc']!='0':continue
  label=r['mode']+'-'+r['copy'];lengths=[int(x) for x in data(out/a.compiled/(label+'.lengths.gz')).splitlines()];code=data(out/a.compiled/(label+'.jit.gz'));assert len(lengths)==(3 if r['mode'].startswith('outlin') else 2);assert sum(lengths)==len(code);offset=0
  for i,length in enumerate(lengths):
   body=code[offset:offset+length];offset+=length
   if i==0:continue
   tmp=out/'audit.bin';tmp.write_bytes(body);assembly=subprocess.check_output(['objdump','-D','-w','-b','binary','-m','i386:x86-64',tmp]).decode();(out/(label+'-'+str(i)+'.asm.gz')).write_bytes(gzip.compress(assembly.encode()));instructions=[x.split('\t')[2].strip() for x in assembly.splitlines() if len(x.split('\t'))>=3 and x.split('\t')[0].strip().endswith(':')];jit.append(dict(mode=r['mode'],copy=r['copy'],function='cputime_adjust' if i==1 else 'wide_product_quotient',bytes=length,instructions=len(instructions),calls=sum(x.startswith('call') for x in instructions),conditional_branches=sum(x.startswith('j') and not x.startswith('jmp') for x in instructions),sha256=hashlib.sha256(body).hexdigest()));tmp.unlink()
 write('frames.csv',frames);write('jit.csv',jit)
 inventory=rows(HERE/'inventory.csv');counts=dict(admitted_scheduler_functions=198,source_spill_functions=sum(int(x['spill_slots'])>0 for x in inventory),source_spill_slots=sum(int(x['spill_slots']) for x in inventory),source_spill_bytes=sum(int(x['spill_bytes']) for x in inventory),source_null_sites=sum(int(x['inserted_null_checks']) for x in inventory),source_null_functions=sum(int(x['inserted_null_checks'])>0 for x in inventory),source_native_calls=sum(int(x['native_boundary_calls']) for x in inventory),source_native_call_functions=sum(int(x['native_boundary_calls'])>0 for x in inventory),source_loop_functions=sum(int(x['loops'])>0 for x in inventory),current_timed_functions=1,current_admitted_objects=12,current_complexity_refusals=3,timing_windows=len(all_rows),timed_source_calls=sum(int(r['repetitions']) for arm,r in all_rows));write('counts.csv',(dict(item=k,count=v) for k,v in counts.items()));(out/'final-arms.json.gz').write_bytes(gzip.compress(json.dumps(dict(native=a.native,compiled=a.compiled,frequencies_khz=frequencies,counts=counts)).encode()));print(json.dumps(counts,indent=2));print(*summary,sep='\n')
if __name__=='__main__':main()
