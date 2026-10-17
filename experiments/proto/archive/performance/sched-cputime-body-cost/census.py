#!/usr/bin/env python3
"""Source and LLVM frame inventory of the frozen admitted scheduler set."""
from pathlib import Path
import argparse,csv,gzip,io,json,shlex,subprocess,zipfile,yaml
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file())
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out;w=out/'work';units=w/'units';units.mkdir(exist_ok=True);raw=out/'frames';raw.mkdir(exist_ok=True)
 def command(label,args):
  args=list(map(str,args));r=subprocess.run(args,capture_output=True);(raw/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stderr));r.check_returncode();return r.stdout
 with zipfile.ZipFile(ROOT/'results/wk-sched-compiler-refresh-20261015T123955Z/sched/admitted-sources.zip') as z:
  manifest=json.loads(z.read('manifest.json'));assert len(manifest)==198
  for row in manifest:(units/(str(row['id'])+'.bc')).write_bytes(gzip.decompress(z.read(row['member'])))
 (w/'selection.txt').write_text(''.join(str(r['id'])+' '+r['function']+'\n' for r in manifest));flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('build',['clang++-18',*flags,'-O2','-std=c++17',HERE / '../sched-body-cost/inspect.cpp','-o',w/'inspect']);inventory=command('inventory',[w/'inspect',units,w/'selection.txt']);(out/'inventory.csv.gz').write_bytes(gzip.compress(inventory));rows=[]
 for row in csv.DictReader(io.StringIO(inventory.decode())):
  uid=row['id'];mir=command(uid,['llc-18','-mtriple=bpf','-mcpu=v3','-stop-after=prologepilog',units/(uid+'.bc'),'-o','-']);(raw/(uid+'.mir.gz')).write_bytes(gzip.compress(mir));f=next(x for x in yaml.safe_load_all(mir) if isinstance(x,dict) and x.get('name')==row['function']);spills=[x for x in f.get('stack') or [] if x.get('type')=='spill-slot'];row.update(spill_slots=len(spills),spill_bytes=sum(x['size'] for x in spills),stack_size=f['frameInfo']['stackSize']);rows.append(row)
 with (HERE/'inventory.csv').open('w') as f:wri=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');wri.writeheader();wri.writerows(rows)
 print('Complete frozen source/frame census:',len(rows),'spill bytes:',sum(r['spill_bytes'] for r in rows),flush=True)
if __name__=='__main__':main()
