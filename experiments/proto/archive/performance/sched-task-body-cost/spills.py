#!/usr/bin/env python3
"""LLVM frame objects for the complete frozen admitted set; no executions."""
from pathlib import Path
import argparse,csv,gzip,io,json,resource,subprocess,yaml
HERE=Path(__file__).resolve().parent
def main():
 resource.setrlimit(resource.RLIMIT_CORE,(0,0));p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--latest',action='store_true');p.add_argument('--extract-only',action='store_true');a=p.parse_args();out=a.out;w=out/'work';raw=out/('machine-frames-current' if a.latest else 'machine-frames');raw.mkdir(exist_ok=True);rows=[]
 for source in csv.DictReader(io.StringIO(gzip.decompress((out/('latest-inventory.csv.gz' if a.latest else 'inventory.csv.gz')).read_bytes()).decode())):
  uid=source['id'];args=['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',str(w/('units-current' if a.latest else 'units')/(uid+'.bc')),'-o','-'];r=subprocess.run(args,capture_output=True) if not a.extract_only else subprocess.CompletedProcess(args,0,gzip.decompress((raw/(uid+'.mir.gz')).read_bytes()),b'');(raw/(uid+('-extract' if a.extract_only else '')+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stderr));entry=dict(id=uid,function=source['function'],rc=r.returncode,spill_slots='',spill_bytes='',ordinary_slots='',ordinary_bytes='',stack_size='')
  if r.returncode==0:
   (raw/(uid+'.mir.gz')).write_bytes(gzip.compress(r.stdout));docs=list(yaml.safe_load_all(r.stdout));fn=next(d for d in docs if isinstance(d,dict) and d.get('name')==source['function']);objects=fn.get('stack') or [];spills=[x for x in objects if x.get('type')=='spill-slot'];ordinary=[x for x in objects if x.get('type')!='spill-slot'];entry.update(spill_slots=len(spills),spill_bytes=sum(x['size'] for x in spills),ordinary_slots=len(ordinary),ordinary_bytes=sum(x['size'] for x in ordinary),stack_size=fn['frameInfo']['stackSize'])
  rows.append(entry)
 with (HERE/'machine-frames.csv').open('w') as f:writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print(json.dumps(dict(functions=len(rows),completed=sum(x['rc']==0 for x in rows),functions_with_spills=sum(bool(x['spill_slots']) for x in rows),spill_bytes=sum(x['spill_bytes'] for x in rows if x['rc']==0))),flush=True)
if __name__=='__main__':main()
