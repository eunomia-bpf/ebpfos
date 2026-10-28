"""Private unsized formals retain real caller context; public contracts remain."""

import argparse,gzip,json,re,subprocess

from pathlib import Path

rows=[]

cases=[('void','void *p',True),('const-void','const void *p',True),('typedef','opaque p',True),('callback','long (*p)(long)',True),('record','struct cell *p',False),('byte','char *p',False),('scalar','long p',False),('public','void *p',False),('manifest-export','void *p',False),('native','void *p',False),('no-debug','void *p',False)]

def run(label,args):
 v=subprocess.run(list(map(str,args)),capture_output=True);(a.out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=v.returncode)).encode()+b'\n'+v.stdout+v.stderr));assert v.returncode==0,(label,v.stderr.decode());return v.stdout.decode()

def body(ir,name):
 b=re.search(r'^define[^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',ir,re.M|re.S)[1]
 return [re.sub(r',? !dbg !\d+','',l).strip()for l in b.splitlines()if '@llvm.dbg.'not in l]


def main():
    global a, arm, cmd, d, definition, ir, l, local, name, p, param, results, source, tool
    p=argparse.ArgumentParser(__doc__)
    for name in ['before','after','out']:p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    for name,param,local in cases:
     d=a.out/name;d.mkdir(exist_ok=True)
     source='typedef void *opaque; struct cell {long x;};\n__attribute__((noinline)) long helper('+param+'){return p!=0;}\nlong root('+param+'){return helper(p)+1;}\n'
     (d/'source.c').write_text(source);run(name+'-compile',['clang-18','-O1',*(['-g']if name!='no-debug'else[]),'-target','x86_64-linux-gnu'if name=='native'else'bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc']);(d/'members').write_text('root\nhelper\n')
     results=[]
     for arm,tool in [('before',a.before),('after',a.after)]:
      cmd=[tool.resolve(),'--input',d/'source.bc','--members',d/'members','--entry','root','--out',d/(arm+'.bc'),'--graph',d/(arm+'.tsv')]
      if name=='public':cmd+=['--entry','helper']
      if name=='manifest-export':
       (d/'manifest.json').write_text(json.dumps(dict(components=[dict(id='selected',member_functions=['root','helper'],imports=[],exports=[dict(symbol='root'),dict(symbol='helper')])])));cmd+=['--manifest',d/'manifest.json','--component','selected']
      run(name+'-'+arm,cmd);ir=run(name+'-'+arm+'-ir',['llvm-dis-18',d/(arm+'.bc'),'-o','-']);definition=next(l for l in ir.splitlines()if l.startswith('define ')and'@helper('in l);assert ('internal'in definition)==(arm=='after'and local),(name,arm,definition);assert 'internal'not in next(l for l in ir.splitlines()if l.startswith('define ')and'@root('in l);results.append(ir)
     assert body(results[0],'helper')==body(results[1],'helper') and body(results[0],'root')==body(results[1],'root'),name
     rows.append(dict(case=name,private_context=local,instructions_unchanged=True,public_entry_preserved=True))
    (a.out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(rows).encode()))
    print(json.dumps(dict(controls=len(rows),kvm=False)))
