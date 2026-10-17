#!/usr/bin/env python3
"""Read-only counts and LLVM spill inventory for the same complete object."""
from pathlib import Path
import argparse,csv,gzip,io,json,shlex,subprocess,yaml
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work';r=out/'census';r.mkdir(exist_ok=True)
 def command(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);(r/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stderr));q.check_returncode();return q.stdout
 selected=json.loads(gzip.decompress((RT/'selection.json.gz').read_bytes()));(w/'all-selection.txt').write_text(''.join(str(x['id'])+' '+x['function']+'\n' for x in selected));flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode())
 command('build',['clang++-18',*flags,'-O2','-std=c++17',HERE/'census.cpp','-o',w/'census'])
 inventory=command('inventory',[w/'census',RT/'final/component-contracts.bc',w/'all-selection.txt']);(r/'inventory.csv.gz').write_bytes(gzip.compress(inventory))
 mir=command('frames',['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',RT/'final/component-final.bc','-o','-']);(r/'component.mir.gz').write_bytes(gzip.compress(mir));frames={}
 for f in yaml.load_all(mir,Loader=yaml.CSafeLoader):
  if not isinstance(f,dict) or 'name' not in f:continue
  spills=[x for x in f.get('stack') or [] if x.get('type')=='spill-slot'];frames[f['name']]=dict(spill_slots=len(spills),spill_bytes=sum(x['size'] for x in spills),stack_size=f['frameInfo']['stackSize'])
 rows=[]
 for row in csv.DictReader(io.StringIO(inventory.decode())):row.update(frames[row['function']]);rows.append(row)
 with (HERE/'inventory.csv').open('w') as f:writer=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
 print('Read-only complete linked-object inventory:',len(rows),flush=True)
if __name__=='__main__':main()
