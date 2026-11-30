#!/usr/bin/env python3
"""Select source members from RT's exact checked library with LLVM tools."""
from pathlib import Path
import argparse,csv,gzip,json,shlex,subprocess,traceback
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'tools/jobs/__init__.py').is_file())
RT=ROOT/'.build/rt-scheduler-switch-20261015-05'
def pack(path,data):path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(gzip.compress(data))
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);w=out/'work';w.mkdir(exist_ok=True);r=out/('build-%02d'%(len(list(out.glob('build-*')))+1));r.mkdir()
 def command(label,args):
  args=list(map(str,args));q=subprocess.run(args,capture_output=True);pack(r/(label+'.log.gz'),json.dumps(dict(argv=args,rc=q.returncode)).encode()+b'\n'+q.stdout+q.stderr);q.check_returncode();return q.stdout
 try:
  for p in HERE.glob('*'):
   if p.is_file():pack(r/(p.name+'.gz'),p.read_bytes())
  rows=json.loads(gzip.decompress((RT/'selection.json.gz').read_bytes()));(w/'all-selection.txt').write_text(''.join(str(x['id'])+' '+x['function']+'\n' for x in rows))
  scalar=[x for x in csv.DictReader((HERE / '../../performance/sched-linked-body-cost/selection.csv').open()) if x['status']=='selected'];(w/'selection.txt').write_text(''.join(x['source_id']+' '+x['function']+'\n' for x in scalar))
  flags=shlex.split(command('flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode())
  for name in ['subset','context_subset']:command(name+'-build',['clang++-18',*flags,'-O2','-std=c++17',HERE/(name+'.cpp'),'-o',w/name])
  command('scalar-selection',[w/'subset',RT/'final/component-final.bc',w/'selection.txt',w/'native-subset.bc'])
  command('closure-selection',[w/'context_subset',RT/'final/component-final.bc',w/'all-selection.txt',w/'context-subset.bc',HERE / 'context-selection.csv'])
  for name in ['native-subset','context-subset']:
   command(name+'-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',w/(name+'.bc'),'-o',w/(name+'.o')]);pack(out/(name+'.o.gz'),(w/(name+'.o')).read_bytes())
  print('Original scalar and instruction-free-closure subsets emitted',flush=True)
 except BaseException:pack(r/'failure.log.gz',traceback.format_exc().encode());raise
if __name__=='__main__':main()
