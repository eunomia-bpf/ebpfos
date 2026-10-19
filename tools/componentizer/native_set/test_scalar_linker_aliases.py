#!/usr/bin/env python3
"""Scalar linker aliases keep the real object, source operations and refusals."""
import argparse,gzip,json,re,subprocess
from pathlib import Path

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['before','after','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);commands=[];checks=[]
 def run(label,argv,expected=0):
  argv=list(map(str,argv));r=subprocess.run(argv,capture_output=True)
  commands.append(dict(label=label,argv=argv,rc=r.returncode))
  (a.out/'commands.json').write_text(json.dumps(commands,indent=2))
  (a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr))
  assert r.returncode==expected,(label,r.returncode,r.stderr.decode()[-2000:])
  return r.stdout
 root=Path(__file__).resolve().parents[3];generator=a.out/'image-types'
 run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),
     '-I'+str(root/'kernel/tools/include'),Path(__file__).with_name('test_scalar_linker_aliases_image.cpp'),
     '-l:libbpf.so.1','-lelf','-lz','-o',generator])
 modes=['exact','notype','local-target','width32','volatile','interior','wrong-width',
        'overlap','weak-alias','weak-target','init','exit','percpu','tls',
        'const-target','source-const','source-signed','source-pointer','pointer-target',
        'target-present','overaligned','volatile-const-target','type-tag','native-signed',
        'nonzero-alias','absolute']
 positive={'exact','notype','local-target','width32','volatile'}
 for mode in modes:
  d=a.out/mode;d.mkdir(exist_ok=True)
  native_type='unsigned int'if mode=='width32'else'long long'if mode=='native-signed'else'unsigned long long'
  declaration=('static 'if mode=='local-target'else'')+('const volatile 'if mode=='volatile-const-target'else'const 'if mode=='const-target'else'')+native_type+' backing'
  if mode=='tls':declaration='__thread '+declaration
  area={'init':'.init.data','exit':'.exit.data','percpu':'.data..percpu'}.get(mode)
  attributes=['used']+(['weak']if mode=='weak-target'else[])+(['section("'+area+'")']if area else[])
  native=declaration+' __attribute__(('+','.join(attributes)+'))=17;\n'
  assembly=('.weak'if mode=='weak-alias'else'.globl')+' visible\n.set visible,'+('0x404000'if mode=='absolute'else'backing'+('+1'if mode=='interior'else''))+'\n'
  assembly+='.type visible,@'+('notype'if mode=='notype'else'tls_object'if mode=='tls'else'object')+'\n.size visible,'+('8'if mode=='nonzero-alias'else'0')+'\n'
  if mode=='overlap':assembly+='.globl overlap\n.set overlap,backing\n.type overlap,@object\n.size overlap,8\n'
  native+='__asm__('+json.dumps(assembly)+');\nint main(void){return 0;}\n';(d/'native.c').write_text(native)
  run(mode+'-native',['clang-18','-O0','-g','-no-pie','-Wl,--unique=.init.data','-Wl,--unique=.exit.data','-Wl,--unique=.data..percpu',d/'native.c','-o',d/'native'])
  run(mode+'-types',[generator,d/'native',d/'types.btf',mode])
  run(mode+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/'types.btf'),d/'native',d/'image'])
  scalar='unsigned int'if mode in ['width32','wrong-width']else'long'if mode=='source-signed'else'unsigned long'
  if mode=='source-pointer':scalar+=' *'
  qualifiers='const 'if mode=='source-const'else'volatile 'if mode=='volatile'else''
  source='extern '+qualifiers+scalar+' visible'+(' __attribute__((aligned(4096)))'if mode=='overaligned'else'')+';\n'
  source+='unsigned long observe(void){return (unsigned long)visible;}\n'
  if mode=='target-present':source+='extern unsigned long long backing;\nunsigned long other(void){return backing;}\n'
  if mode in positive:source+='void update('+scalar+' v){visible=v;}\n'
  (d/'source.c').write_text(source)
  run(mode+'-source',['clang-18','-O0','-g','-target','bpf','-emit-llvm','-c',d/'source.c','-o',d/'source.bc'])
  functions=['observe']+(['update']if mode in positive else[])+(['other']if mode=='target-present'else[])
  for arm,tool in [('before',a.before),('after',a.after)]:
   accepted=arm=='after'and mode in positive
   rows=json.loads(run(mode+'-'+arm,[tool.resolve(),d/'source.bc',d/'image',d/(arm+'.bc')]))
   aliases=[r for r in rows if r.get('linker_alias')]
   assert bool(aliases)==accepted,(mode,arm,rows)
   if accepted:assert len(aliases)==1 and aliases[0]['source_symbol']=='visible'and aliases[0]['symbol']=='backing'
   text=run(mode+'-'+arm+'-text',['llvm-dis-18',d/(arm+'.bc'),'-o','-']).decode()
   if accepted:
    assert 'section ".ksyms"'in next(l for l in text.splitlines()if l.startswith('@backing ='))
    text=re.sub(r'@backing(?=[^a-zA-Z0-9_.$]|$)','@visible',text)
   (d/(arm+'-projected.ll')).write_text(text)
   run(mode+'-'+arm+'-operations',['llvm-diff-18',d/'source.bc',d/(arm+'-projected.ll'),*functions])
   run(mode+'-'+arm+'-strict',[tool.resolve(),d/'source.bc',d/'image',d/(arm+'-strict.bc'),'--require-bound'],expected=0 if accepted else 6)
   checks.append(dict(case=mode,arm=arm,alias_bound=accepted,operations_preserved=True,strict_rc=0 if accepted else 6,executed=False))
  if mode in {'exact','width32','volatile'}:
   driver='''#include <stdio.h>
extern NATIVE backing;
unsigned long observe(void); void update(SOURCE);
int main(void){unsigned long first=observe();update(31);unsigned long second=observe();
printf("%lu,%lu,%llu\\n",first,second,(unsigned long long)backing);
return first!=17 || second!=31 || backing!=31;}
'''.replace('NATIVE',native_type).replace('SOURCE',scalar)
   (d/'driver.c').write_text(driver)
   run(mode+'-storage-object',['clang-18','-O0','-Dmain=unused_image_main','-c',d/'native.c','-o',d/'storage.o'])
   for arm,source in [('native',d/'source.c'),('compiled',d/'after.bc')]:
    run(mode+'-'+arm+'-object',['clang-18','-target','x86_64-linux-gnu','-O2','-c',source,'-o',d/(arm+'.o')])
    run(mode+'-'+arm+'-link',['clang-18','-no-pie',d/'storage.o',d/(arm+'.o'),d/'driver.c','-o',d/(arm+'-values')])
    assert run(mode+'-'+arm+'-values',[d/(arm+'-values')])==b'17,31,31\n'
   checks.append(dict(case=mode,arm='host native/compiled',alias_bound=True,operations_preserved=True,strict_rc=0,executed=True))
 (a.out/'checks.json').write_text(json.dumps(checks,indent=2));print(json.dumps(dict(cases=len(modes),checks=len(checks),errors=0)))
if __name__=='__main__':main()
