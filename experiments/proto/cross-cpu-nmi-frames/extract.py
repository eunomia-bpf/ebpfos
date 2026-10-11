#!/usr/bin/env python3
"""Extract and compare real native/BPF overlap counts; retain exact JIT decoding."""
import argparse,csv,gzip,io,json,re,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def read(p):return gzip.decompress(p.read_bytes()).decode()
def write(name,rows):
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
 cases=[];identities=[];original=[]
 for mode in ('native','compiled'):
  d=raw/mode
  assert read(d/'insmod.rc.gz').strip()=='0' and read(d/'control.rc.gz').strip()=='0'
  original.append(read(d/'cases.csv.gz'))
  rows=list(csv.DictReader(io.StringIO(original[-1])))
  assert len(rows)==16 and {(int(r['task_cpu']),int(r['cpu'])) for r in rows}=={(a,b) for a in range(4) for b in range(4)}
  for row in rows:
   r={k:int(v) for k,v in row.items()};task=r['cpu']==r['task_cpu']
   assert r['task_calls']==(64 if task else 0) and r['nmi_calls']==(0 if task else 64)
   assert r['child_calls']==r['overlap']==64 and r['delivered']==(0 if task else 64)
   assert not any(r[k] for k in ('local_errors','child_errors','parent_errors','timeouts','not_nmi','irq_enabled','changed_state','missing_regs','recursion_misses'))
   cases.append(dict(run=raw.name,mode=mode,**r))
  command=json.loads(read(raw/(mode+'-command.json.gz')))
  identities.append(dict(mode=mode,image=command['argv'][command['argv'].index('-kernel')+1],image_sha256=command['image_sha256'],version=read(d/'version.gz').strip()))
 assert original[0]==original[1] and identities[0]['image_sha256']==identities[1]['image_sha256']
 write('cases.csv',cases);write('guests.csv',identities)
 text=read(raw/'compiled/control.log.gz');frames=[];functions=[]
 for line in text.splitlines():
  values=dict(re.findall(r'(\w+)=([\w.-]+)',line))
  if line.startswith('FRAMES '):
   frames.append(dict(run=raw.name,**{k:int(v) for k,v in values.items()}))
  elif line.startswith('FUNCTION '):
   functions.append(dict(run=raw.name,**values))
 assert len(frames)==4 and {r['task_cpu'] for r in frames}==set(range(4))
 for r in frames:
  assert r['depth1']==328 and r['depth2']==488
  assert all(r[k]==1 for k in ('private1','private2','cpu_bases1','cpu_bases2','distinct_frames'))
 assert [r['name'] for r in functions]==['component','frame_body','frame_child']
 write('frames.csv',frames);write('functions.csv',functions)
 v=read(raw/'compiled/verifier.log.gz')
 m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+) peak_states (\d+)',v)
 program=dict(re.findall(r'(\w+)=(\d+)',next(l for l in text.splitlines() if l.startswith('PROGRAM '))))
 write('summary.csv',[dict(run=raw.name,loaded_instances=1,native_task_calls=256,native_nmi_calls=768,compiled_task_calls=256,compiled_nmi_calls=768,compiled_four_cpu_groups=256,errors=0,**program,processed=m[1],limit=m[2],states=m[3],peak_states=m[4])])
 jit=gzip.decompress((raw/'compiled/jit.bin.gz').read_bytes());assert len(jit)==int(program['jited_bytes'])
 with tempfile.TemporaryDirectory(dir=raw) as tmp:
  offset=0
  for f in functions:
   length=int(f['jited_bytes']);part=jit[offset:offset+length];offset+=length
   path=Path(tmp)/(f['name']+'.bin');path.write_bytes(part)
   dump=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',path])
   (raw/(f['name']+'-jit-disassembly.log.gz')).write_bytes(gzip.compress(b'# Exported function bytes: relative call targets omit original allocation gaps.\n'+dump))
  assert offset==len(jit)
 print('Native/compiled tables match: 256 task and 768 NMI calls each; zero observed errors.')
if __name__=='__main__':main()
