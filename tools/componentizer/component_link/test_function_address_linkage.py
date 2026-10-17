#!/usr/bin/env python3
"""Check BPF callback linkage while preserving exports and function bodies."""
import argparse,gzip,json,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True);rows=[]
 def run(label,args):
  cmd=list(map(str,args));r=subprocess.run(cmd,capture_output=True);(out/(label+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=cmd,rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr));assert r.returncode==0,(label,r.stderr.decode());return r.stdout.decode()
 common='typedef unsigned long word; __attribute__((noinline)) word callback(word x){return x*7+3;}\n'
 cases=[('address',common+'void *root(word x){return x?(void*)callback:0;}\n',True,False,False),('direct-and-address',common+'void *root(word x){return callback(x)?(void*)callback:0;}\n',True,False,False),('direct-only',common+'word root(word x){return callback(x);}\n',False,False,False),('retention-only',common+'word root(word x){return x+5;}\n',False,False,True),('public-address-target',common+'void *root(word x){return x?(void*)callback:0;}\n',False,True,False),('native-target',common+'void *root(word x){return x?(void*)callback:0;}\n',False,False,False),('self-address',common+'void *root(word x){return x?(void*)root:0;}\n',False,False,False),('manifest-export-target',common+'void *root(word x){return x?(void*)callback:0;}\n',False,False,False),('manifest-private-target',common+'void *root(word x){return x?(void*)callback:0;}\n',True,False,False),('manifest-no-exports',common+'void *root(word x){return x?(void*)callback:0;}\n',True,False,False),('manifest-other-owner',common+'void *root(word x){return x?(void*)callback:0;}\n',True,False,False)]
 for label,source,local,export,retained in cases:
  d=out/label;d.mkdir(exist_ok=True);(d/'source.c').write_text(source);target='x86_64-unknown-linux-gnu'if label=='native-target'else'bpf';run(label+'-compile',['clang-18','-target',target,'-O1','-g','-fno-inline','-emit-llvm','-c',d/'source.c','-o',d/'source.bc'])
  text=run(label+'-source-ir',['llvm-dis-18',d/'source.bc','-o','-'])
  if retained:
   text+='\n@llvm.used = appending global [1 x ptr] [ptr @callback], section "llvm.metadata"\n';(d/'retained.ll').write_text(text);run(label+'-retain',['llvm-as-18',d/'retained.ll','-o',d/'source.bc'])
  (d/'members').write_text('root\ncallback\n');cmd=[a.tool.resolve(),'--input',d/'source.bc','--members',d/'members','--entry','root','--out',d/'after.bc','--graph',d/'graph.tsv']
  if export:cmd+=['--entry','callback']
  if label.startswith('manifest-'):
   component=dict(id='selected',member_functions=['root','callback'],imports=[])
   if label!='manifest-no-exports':component['exports']=[dict(symbol='root')]+([dict(symbol='callback')]if label=='manifest-export-target'else[])
   components=[component]
   if label=='manifest-other-owner':components.append(dict(id='other',member_functions=['callback'],imports=[],exports=[dict(symbol='callback')]))
   (d/'manifest.json').write_text(json.dumps(dict(components=components)))
   cmd+=['--manifest',d/'manifest.json','--component','selected']
  run(label+'-link',cmd);after=run(label+'-after-ir',['llvm-dis-18',d/'after.bc','-o','-'])
  line=next(x for x in after.splitlines()if x.startswith('define ')and'@callback('in x);assert ('internal 'in line)==local,(label,line)
  root=next(x for x in after.splitlines()if x.startswith('define ')and'@root('in x);assert 'internal 'not in root
  # The linker may normalize debug locations, attributes and retained scopes;
  # compare every original executable IR instruction, with debug operands removed.
  def body(ir,name):
   s=re.search(r'^define [^\n]*@'+name+r'\([^\n]*\{\n(.*?)^}',ir,re.M|re.S)[1]
   return [re.sub(r',? !dbg !\d+','',x).strip()for x in s.splitlines()if '@llvm.dbg.'not in x]
  assert body(text,'root')==body(after,'root') and body(text,'callback')==body(after,'callback'),label
  # Re-link the actual result: internal callback identities must remain local.
  repeat=list(map(str,cmd))
  repeat[repeat.index(str(d/'source.bc'))]=str(d/'after.bc');repeat[repeat.index(str(d/'after.bc'),repeat.index('--out'))]=str(d/'repeat.bc')
  run(label+'-repeat',repeat);again=run(label+'-repeat-ir',['llvm-dis-18',d/'repeat.bc','-o','-']);againline=next(x for x in again.splitlines()if x.startswith('define ')and'@callback('in x);assert ('internal 'in againline)==local
  if target=='bpf':
   run(label+'-codegen',['llc-18','-mtriple=bpf','-mcpu=v4','-filetype=obj',d/'after.bc','-o',d/'after.o']);symbols=run(label+'-symbols',['llvm-readelf-18','--symbols','--wide',d/'after.o']);match=next(x for x in symbols.splitlines()if x.rstrip().endswith('callback'));assert ('LOCAL'in match)==local
  rows.append(dict(control=label,callback_internal=local,entry_global=True,executable_IR_unchanged=True,repeated_linkage_stable=True))
 (out/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(controls=rows,kvm=False)).encode()));print(json.dumps(dict(controls=rows,kvm=False)))
if __name__=='__main__':main()
