#!/usr/bin/env python3
"""Extract the final KVM cases, all preparation attempts and machine evidence."""
import argparse,csv,gzip,io,json,re,struct,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
def read(p):return gzip.decompress(p.read_bytes()).decode()
def write(name,rows):
 fields=list(dict.fromkeys(k for r in rows for k in r))
 with (HERE/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fields,lineterminator='\n');w.writeheader();w.writerows(rows)
def main():
 p=argparse.ArgumentParser();p.add_argument('--raw',type=Path,required=True);a=p.parse_args();raw=a.raw.resolve()
 rows=[];identities=[]
 for mode in ('native','compiled'):
  d=raw/mode
  assert read(d/'control.rc.gz').strip()=='0'
  cases=list(csv.DictReader(io.StringIO(read(d/'cases.csv.gz'))))
  assert {(int(r['cpu']),int(r['round'])) for r in cases}=={(c,n) for c in range(4) for n in range(4)} and len(cases)==16
  for r in cases:
   r={k:int(v) for k,v in r.items()};assert r['pages']==64
   assert r['compiled_stores']==(64 if mode=='compiled' else 0)
   assert not any(r[k] for k in ('changed','not_present','writable','parent_errors','child_errors'))
   rows.append(dict(run=raw.name,mode=mode,**r))
  cmd=json.loads(read(raw/(mode+'-command.json.gz')))
  identities.append(dict(mode=mode,image=cmd['argv'][cmd['argv'].index('-kernel')+1],image_sha256=cmd['image_sha256'],version=read(d/'version.gz').strip()))
 assert identities[0]['image_sha256']==identities[1]['image_sha256']
 write('cases.csv',rows);write('guests.csv',identities)
 notes=[('component-build','ELF section and symbol both named license'),
        ('control-build','C++ type alias and partial libbpf options initializer'),
        ('control-build','cached libbpf lacks the field-access setter'),
        ('compiled-load','internal userspace map alias; body unchecked'),
        ('compiled-load','field authority not transported by cached library route'),
        ('controller','admitted; internal map name lookup failed before attach'),
        ('controller','admitted; initial userspace map update failed before attach'),
        ('native-controller','MADV_DONTNEED unavailable in this kernel configuration'),
        ('complete','separate native oracle and compiled field stores passed')]
 attempts=[]
 prefix=raw.name.rsplit('-',1)[0]
 for n,(stage,note) in enumerate(notes,1):
  d=raw.parent/(prefix+f'-{n:02}');assert d.exists()
  row=dict(run=d.name,stage=stage,note=note)
  for mode in ('native','compiled'):
   f=d/mode/'control.rc.gz'
   if f.exists():row[mode+'_exit']=int(read(f))
  v=d/'compiled/verifier.log.gz'
  if v.exists():
   m=re.search(r'processed (\d+) insns \(limit (\d+)\).*total_states (\d+)',read(v))
   if m:row.update(processed=int(m[1]),limit=int(m[2]),states=int(m[3]))
  l=d/'compiled/control.log.gz'
  if l.exists():
   text=read(l);m=re.search(r'LOAD rc=(-?\d+)',text)
   if m:row['load_rc']=int(m[1])
   m=re.search(r'PROGRAM slots=(\d+) jited_bytes=(\d+)',text)
   if m:row.update(slots=int(m[1]),jited_bytes=int(m[2]))
  if n<4:
   build=read(d/(stage+'.log.gz'));row['build_rc']=json.loads(build.split('\n',1)[0])['rc']
  attempts.append(row)
 write('attempts.csv',attempts)
 xlated=gzip.decompress((raw/'compiled/xlated.bin.gz').read_bytes())
 jit=gzip.decompress((raw/'compiled/jit.bin.gz').read_bytes())
 assert len(xlated)==320 and struct.unpack('<BBhi',xlated[14*8:15*8])==(0x7b,0x12,0,0)
 assert len(jit)==255 and jit[0x7e:0x82]==bytes.fromhex('48897e00')
 with tempfile.TemporaryDirectory(dir=raw) as tmp:
  binary=Path(tmp)/'jit.bin';binary.write_bytes(jit)
  disassembly=subprocess.check_output(['objdump','-D','-b','binary','-m','i386:x86-64',binary])
 (raw/'jit-disassembly.log.gz').write_bytes(gzip.compress(disassembly))
 write('summary.csv',[dict(run=raw.name,native_pages=1024,compiled_pages=1024,compiled_stores=1024,cpus=4,rounds_per_cpu=4,errors=0,slots=40,jited_bytes=255,processed=63,limit=1000000,states=4,typed_store_slot=14,jit_store_offset=126)])
 print('32 final case rows; 9 attempts; 1,024 compiled PTE stores; zero observed errors')
if __name__=='__main__':main()
