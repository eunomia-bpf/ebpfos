#!/usr/bin/env python3
"""Select witnessed bodies with owned volatile integer reads before timing."""
import argparse,csv,gzip,json,shlex,subprocess,tarfile
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[2];PURE=HERE.parent/'witnessed-pure-20261020'
def scan(out,source,mode='volatile'):
 work=out/'work';work.mkdir();selected=work/'selected';selected.mkdir();derived=work/'eligible';derived.mkdir()
 with tarfile.open(source/'work.tar.gz','r|gz')as archive:
  for member in archive:
   if member.isfile()and member.name.startswith('work/selected/')and member.name.endswith(('.bc','.tsv')):(selected/Path(member.name).name).write_bytes(archive.extractfile(member).read())
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','core','irreader','bitwriter','transformutils','ipo','passes'],text=True));p=subprocess.run(['clang++-18',*flags,'-std=c++17','-O2',str(PURE/'filter.cpp'),'-o',str(work/'filter')],capture_output=True);(out/'build-filter.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr));p.check_returncode()
 with(selected/'functions-0.tsv').open()as f:inventory=list(csv.DictReader(f,delimiter='\t'))
 (work/'inputs.tsv').write_text(''.join(r['id']+'\t'+r['function']+'\n'for r in inventory));p=subprocess.run([str(work/'filter'),str(work/'inputs.tsv'),str(selected),str(derived),'--owned-'+mode],capture_output=True);(out/'frontier.log.gz').write_bytes(gzip.compress(p.stdout+p.stderr));p.check_returncode()
 with(derived/'eligibility.csv').open()as f:eligibility=list(csv.DictReader(f))
 ids={r['function']:r['id']for r in inventory};chosen=[]
 for row in eligibility:
  if not row['reason']:
   text=subprocess.check_output(['llvm-dis-18',str(derived/(ids[row['function']]+'.bc')),'-o','-'],text=True)
   if mode=='map'or 'load volatile 'in text:chosen.append(row['function'])
 (out/'selected-functions.txt.gz').write_bytes(gzip.compress(('\n'.join(chosen)+'\n').encode()))
 for name in ['eligibility.csv','owned-inputs.csv']:(out/(name+'.gz')).write_bytes(gzip.compress((derived/name).read_bytes()))
 (out/'selection.json.gz').write_bytes(gzip.compress(json.dumps(dict(witnessed=279,selected=chosen,source=str(source),mode=mode,scope='host fixture eligibility only; no admission or price; chosen before measurement')).encode()));(out/'executed-frontier.py.gz').write_bytes(gzip.compress(Path(__file__).read_bytes()))
 with tarfile.open(out/'work.tar.gz','w:gz')as archive:archive.add(work,arcname='work')
 print(json.dumps(dict(selected=chosen,eligible=sum(not r['reason']for r in eligibility))),flush=True);return chosen
if __name__=='__main__':p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--source',type=Path,default=ROOT/'results/wk-witnessed-pure-20261020-16');p.add_argument('--mode',choices=['volatile','map'],default='volatile');a=p.parse_args();a.out.mkdir();scan(a.out.resolve(),a.source.resolve(),a.mode)
