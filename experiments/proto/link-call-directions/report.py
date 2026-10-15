#!/usr/bin/env python3
"""Small extracts and actual JIT call targets from completed KVM evidence."""
import argparse,csv,gzip,io,re,statistics,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def rows(p):return list(csv.DictReader(io.StringIO(gzip.decompress(p.read_bytes()).decode())))
def quantile(xs,q):
 x=sorted(xs);p=(len(x)-1)*q;i=int(p);return x[i]+(x[min(i+1,len(x)-1)]-x[i])*(p-i)
def write(name,data):
 with (HERE/name).open('w') as f:w=csv.DictWriter(f,fieldnames=list(data[0]),lineterminator='\n');w.writeheader();w.writerows(data)
def summary(data,keys,value):
 d={}
 for r in data:d.setdefault(tuple(r[k] for k in keys),[]).append(value(r))
 return [dict(zip(keys,k),samples=len(v),p50=statistics.median(v),p25=quantile(v,.25),p75=quantile(v,.75),p95=quantile(v,.95),p99=quantile(v,.99)) for k,v in sorted(d.items())]
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw
 data=[]
 for arm in ('native','compiled'):
  data.extend(dict(arm=arm,**r) for r in rows(raw/arm/'samples.csv.gz'))
 write('latency.csv',summary(data,['arm','copy','kind','mode','repetitions'],lambda r:int(r['elapsed_ns'])/int(r['repetitions'])))
 compiled=[r for r in data if r['arm']=='compiled'];index={(r['copy'],r['kind'],r['mode'],r['repetitions'],r['trial']):r for r in compiled};paired=[]
 for r in compiled:
  if r['mode']!='1':continue
  for ref,label in [('0','binding_minus_fixed'),('2' if r['kind']=='leaf' else '3','body_minus_native')]:
   b=index[(r['copy'],r['kind'],ref,r['repetitions'],r['trial'])];paired.append(dict(copy=r['copy'],kind=r['kind'],comparison=label,repetitions=r['repetitions'],trial=r['trial'],delta_ns=(int(r['elapsed_ns'])-int(b['elapsed_ns']))/int(r['repetitions'])))
 write('differences.csv',summary(paired,['copy','kind','comparison','repetitions'],lambda r:r['delta_ns']))
 write('admission.csv',rows(raw/'compiled/programs.csv.gz'));write('checks.csv',rows(raw/'compiled/checks.csv.gz'));write('switches.csv',rows(raw/'compiled/bindings.csv.gz'))
 functions=rows(raw/'compiled/functions.csv.gz');write('functions.csv',functions)
 addresses={}
 for line in gzip.decompress((raw/'compiled/native-addresses.txt.gz').read_bytes()).decode().splitlines():
  fields=line.split();addresses[fields[2]]=int(fields[0],16)
 grouped={}
 for r in functions:grouped.setdefault((r['copy'],r['generation']),[]).append(r)
 shapes=[];destinations=raw/'disassembly';destinations.mkdir(exist_ok=True)
 for (copy,gen),fs in grouped.items():
  code=gzip.decompress((raw/'compiled'/f'jit-{copy}-{gen}.bin.gz').read_bytes());offset=0
  for r in fs:
   length=int(r['jit_bytes']);part=code[offset:offset+length];offset+=length;address=int(r['jit_address']);stem=f'{copy}-{gen}-{r["name"]}'
   with tempfile.NamedTemporaryFile() as f:
    f.write(part);f.flush();log=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64','--adjust-vma='+hex(address),f.name],text=True)
   (destinations/(stem+'.log.gz')).write_bytes(gzip.compress(log.encode()));(destinations/(stem+'.bin.gz')).write_bytes(gzip.compress(part))
   calls=[]
   for line in log.splitlines():
    match=re.match(r'\s*([0-9a-f]+):\s*((?:[0-9a-f]{2}\s+)+)\s*call\s+(0x[0-9a-f]+)',line)
    if match:calls.append((int(match[1],16),match[2].split()[0],int(match[3],16)))
   if r['name']=='compiled_import':
    target='link_native_a' if gen=='1' else 'link_native_b';assert len(calls)==1,(r,log)
    pc,opcode,actual=calls[0];assert opcode=='e8' and actual==addresses[target],(r,calls,target,addresses)
    shapes.append(dict(copy=copy,generation=gen,function=r['name'],instruction=hex(pc),opcode=opcode,target=target,address=hex(actual),matches_native=1))
   elif r['name']=='compiled_leaf':assert not calls,(r,calls)
  assert offset==len(code)
 write('call-shape.csv',shapes)
 attempts=[]
 for r in sorted((raw/'attempts').iterdir()):
  fail=r/'failure.log.gz';attempts.append(dict(attempt=r.name,status='failed' if fail.exists() else 'complete',detail=gzip.decompress(fail.read_bytes()).decode().splitlines()[-1] if fail.exists() else ''))
 write('attempts.csv',attempts)
 print(len(data),'timing windows;',len(shapes),'direct native JIT call targets verified')
if __name__=='__main__':main()
