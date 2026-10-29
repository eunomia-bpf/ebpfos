#!/usr/bin/env python3
"""Direct native DWARF storage: complete graphs and unchanged source accesses."""
import argparse,gzip,json,subprocess
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['encoder','globals','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True);commands=[];rows=[]
 def run(label,cmd,fail=False):
  cmd=list(map(str,cmd));r=subprocess.run(cmd,capture_output=True)
  (a.out/(label+'.log.gz')).write_bytes(gzip.compress(r.stdout+r.stderr))
  commands.append(dict(label=label,argv=cmd,rc=r.returncode));(a.out/'commands.json').write_text(json.dumps(commands,indent=2)+'\n')
  if not fail:r.check_returncode()
  return r
 root=Path(__file__).resolve().parents[3];generator=a.out/'generator'
 run('generator',['clang++-18','-std=c++17','-I'+str(root/'kernel/tools/lib'),'-I'+str(root/'kernel/tools/include'),Path(__file__).with_suffix('.cpp'),'-l:libbpf.so.1','-lelf','-lz','-o',generator])
 source='''typedef unsigned long word;
struct flag {word mask;const char *name;};
static const struct flag flags[3]={{1,"A"},{2,"B"},{4,"C"}};
static const char states[4]="ABC";
static word numbers[3]={11,13,17};
static word matrix[2][2]={{19,23},{29,31}};
static struct flag record={37,"D"};
static word scalar=41;
word observe(word i){return flags[i%3].mask+(unsigned char)flags[i%3].name[0]+states[i%3]+numbers[i%3]+matrix[i%2][i%2]+record.mask+scalar;}
int main(void){return observe(1);}
'''
 expected={'flags','states','numbers','matrix','record','scalar'}
 missing={'poc':set(),'char-display':set(),'member-name':{'flags','record'},'member-offset':{'flags','record'},'record-size':{'flags','record'},'record-duplicate':{'flags','record'},'pointer-qualification':{'flags','record'},'pointer-tag':{'flags','record'},'type-contract':{'flags','record'},'field-contract':{'flags','record'},'array-bound':{'flags'},'signed':expected-{'states'},'char-sign':{'flags','states','record'},'init-data':{'flags'},'alias':{'flags'},'interior-alias':{'flags'},'global':{'flags'},'zero':{'flags'}}
 for mode,refused in missing.items():
  d=a.out/mode;d.mkdir(exist_ok=True);text=source
  if mode=='init-data':text=text.replace('flags[3]=','flags[3] __attribute__((section(".init.data")))=')
  if mode=='global':text=text.replace('static const struct flag flags','const struct flag flags')
  if mode=='alias':text+='extern const struct flag another[3] __attribute__((alias("flags")));\n'
  if mode=='interior-alias':text+='asm(".local interior\\n.type interior,@object\\n.set interior,flags+1\\n.size interior,47");\n'
  if mode=='zero':
   text=text.replace('flags[3]={{1,"A"},{2,"B"},{4,"C"}}','flags[0]={}').replace('flags[i%3].mask+(unsigned char)flags[i%3].name[0]+','(word)flags+');refused={'flags'}
  inp=d/'source.c';inp.write_text(text)
  run(mode+'-native',['clang-18','-g','-O0','-no-pie',inp,'-o',d/'native'])
  run(mode+'-types',[generator,d/'native',mode,d/'old.btf'])
  run(mode+'-image',['llvm-objcopy-18','--add-section=.BTF='+str(d/'old.btf'),d/'native',d/'image'])
  result=run(mode+'-metadata',[a.encoder.resolve(),d/'image',d/'old.btf',d/'new.btf'])
  added={x.split(b'\t')[0].decode()for x in result.stdout.splitlines()}
  assert added==expected-refused,(mode,added,expected-refused)
  run(mode+'-source',['clang-18','-g','-O0','-target','bpf','-emit-llvm','-c',inp,'-o',d/'source.bc'])
  run(mode+'-updated-image',['llvm-objcopy-18','--update-section=.BTF='+str(d/'new.btf'),d/'image',d/'updated-image'])
  result=run(mode+'-binding',[a.globals.resolve(),d/'source.bc',d/'updated-image',d/'bound.bc'])
  bindings=json.loads(result.stdout);bound={x['symbol']for x in bindings if x['status']=='typed kernel symbol'}
  assert bound==added,(mode,bound,added,bindings)
  run(mode+'-unchanged',['llvm-diff-18',d/'source.bc',d/'bound.bc','observe','main'])
  strict=run(mode+'-strict',[a.globals.resolve(),d/'source.bc',d/'updated-image',d/'strict.bc','--require-bound'])
  assert strict.returncode==0 and (d/'strict.bc').exists(),(mode,strict.returncode)
  strict_rows=json.loads(strict.stdout)
  assert refused <= {x['symbol'] for x in strict_rows if x['status']=='native symbol relocation'},(mode,strict_rows)
  repeat=d/'repeat.btf';result=run(mode+'-repeat',[a.encoder.resolve(),d/'updated-image',d/'old.btf',repeat]);assert not result.stdout and repeat.read_bytes()==(d/'new.btf').read_bytes(),mode
  rows.append(dict(case=mode,added=len(added),refused=len(refused),source_functions_unchanged=2,executed=False))
 (a.out/'summary.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(rows))
