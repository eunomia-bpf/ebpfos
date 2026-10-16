#!/usr/bin/env python3
"""Compiler semantic negative control; no Linux IR rewriting or timing."""
from pathlib import Path
import argparse,subprocess,gzip,json,re
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();w=out/'work'
def run(name,args):
 args=list(map(str,args));r=subprocess.run(args,capture_output=True);(out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=args,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));r.check_returncode();return r.stdout
code='''define i64 @f() {
entry:
 br i1 false, label %left, label %right
left:
 %p = mul i64 1, undef
 br label %join
right:
 %a = add i64 1, -1
 %q = mul i64 %a, undef
 br label %join
join:
 %r = phi i64 [ %p, %left ], [ %q, %right ]
 ret i64 %r
}
'''
(w/'undef-original.ll').write_text(code)
run('undef-shape',[w/'reuse',w/'undef-original.ll',w/'undef-final.bc'])
run('undef-final-ir',['llvm-dis-18',w/'undef-final.bc','-o',w/'undef-final.ll'])
# Deliberately broken test mutation. Only this tiny fixture is changed.
s=(w/'undef-final.ll').read_text().replace('%adjacent.x = freeze i64 1','%adjacent.x = add i64 1, 0').replace('%adjacent.y = freeze i64 undef','%adjacent.y = add i64 undef, 0');(w/'undef-no-freeze.ll').write_text(s)
rows=[]
for name,expected in [('original','0'),('final','0'),('no-freeze','undef')]:
 text=run('undef-'+name+'-optimized',['opt-18','-passes=instcombine,simplifycfg','-S',w/('undef-'+name+'.ll'),'-o','-']).decode();ret=re.search(r'ret i64 (\w+)',text)[1];assert ret==expected,(name,text);rows.append(dict(form=name,optimized_return=ret,expected_return=expected))
(out/'undef-control.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()));print(json.dumps(rows))
