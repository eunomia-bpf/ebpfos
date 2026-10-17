#!/usr/bin/env python3
"""Rebuild the final recognizer and compare with the exact executed ELF objects."""
from pathlib import Path
import argparse,csv,gzip,hashlib,shlex,subprocess
HERE=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);out=p.parse_args().out.resolve();w=out/'work'
def command(label,args):
 q=subprocess.run(list(map(str,args)),capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(q.stdout+q.stderr));q.check_returncode();return q.stdout
flags=shlex.split(command('final-flags',['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all']).decode());command('final-build',['clang++-18',*flags,'-O2','-std=c++17',HERE/'shape.cpp','-o',w/'shape-final']);rows=[]
for form,prefix,mode in [('memory',128,'memory'),('ssa32',32,'ssa'),('ssa128',128,'ssa')]:
 for entry in ['', 'entry-']:
  name=entry+form;source=w/(entry+'step.bc');bc=w/('replay-'+name+'.bc');obj=w/('replay-'+name+'.o');command(name+'-replay',[w/'shape-final',source,prefix,mode,bc]);command(name+'-replay-emit',['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',bc,'-o',obj]);assert obj.read_bytes()==(w/(name+'.o')).read_bytes();rows.append(dict(form=name,executed_ELF_sha256=hashlib.sha256(obj.read_bytes()).hexdigest(),final_source_reproduces=1))
with (HERE/'replay.csv').open('w') as f:
 wr=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');wr.writeheader();wr.writerows(rows)
print('All six executed transformed ELF objects reproduced')
