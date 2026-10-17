#!/usr/bin/env python3
"""Prepare derived inputs for the longer control or RT's published object."""
from pathlib import Path
import argparse,csv,gzip,hashlib,json,subprocess
HERE=Path(__file__).resolve().parent;ROOT=next(p for p in HERE.parents if (p / 'AGENTS.md').is_file());RT=ROOT/'.build/rt-scheduler-frontier-20261015-07'
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--mode',choices=['long','current'],required=True);p.add_argument('--current-inputs',type=Path,default=RT/'refresh-component');a=p.parse_args();out=a.out.resolve();q=out/('long-window' if a.mode=='long' else 'current-119');q.mkdir(exist_ok=True);w=q/'work';w.mkdir(exist_ok=True)
def command(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(q/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
if a.mode=='long':
 for n in ['component.o','checks.o','divide.o','fields.tsv','members.h','layout.h','field_authority.o','field_authority_load.o']:
  if not (w/n).exists():(w/n).symlink_to(out/'work'/n)
 command('build',['clang++-18','-static','-O2','-std=c++17','-I',RT/'libbpf-include','-I',ROOT/'kernel/tools/lib','-I',ROOT/'kernel/tools/include/uapi','-I',w,'-I',ROOT,HERE/'long.cpp',w/'field_authority.o',w/'field_authority_load.o',RT/'libbpf/libbpf.a','-lelf','-lz','-lzstd','-o',w/'paired'])
else:
 ids={x['artifact']:x for x in csv.DictReader((ROOT/'experiments/rt-live/entry-types-data/identity.csv').open())};rows=[]
 for n in ['component.o','fields.tsv','component-final.bc','native-abi.json','entry-sites.json']:
  data=(a.current_inputs/n).read_bytes();digest=hashlib.sha256(data).hexdigest()
  if n in ['component.o','fields.tsv']:assert digest==ids['component' if n=='component.o' else 'fields']['sha256'],'different published cohort'
  (w/n).write_bytes(data);rows.append(dict(path=str(a.current_inputs/n),sha256=digest))
 (q/'borrowed-derived.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
 if not (w/'control').exists():(w/'control').symlink_to(out/'work/control')
 (q/'measurement-image.json.gz').write_bytes((out/'measurement-image.json.gz').read_bytes());image=Path(json.loads(gzip.decompress((out/'measurement-image.json.gz').read_bytes()))['image']);command('inspect',[out/'work/inspect',w/'component-final.bc',image/'vmlinux',out/'work/names.txt',w]);assert (w/'members.h').read_bytes()==(out/'work/members.h').read_bytes(),'changed physical call interface'
print(a.mode+' derived setup complete')
