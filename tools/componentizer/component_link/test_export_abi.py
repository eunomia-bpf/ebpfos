#!/usr/bin/env python3
"""Actual Clang internal convention, public C wrapper and strict refusal controls."""
import argparse,gzip,json,re,subprocess
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',type=Path,required=True);p.add_argument('--tool',type=Path,required=True);a=p.parse_args()
 out=a.out;out.mkdir(exist_ok=True)
 def run(args,name,success=True):
  result=subprocess.run(list(map(str,args)),capture_output=True)
  (out/(name+'.log.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=list(map(str,args)),rc=result.returncode)).encode()+b'\n'+result.stdout+result.stderr))
  if (result.returncode==0)!=success:raise RuntimeError(name+': '+result.stderr.decode())
  return result.stdout
 source=out/'source.c';source.write_text('''struct count { long value; };
static __attribute__((noinline)) long selected(struct count *c,long x)
{ c->value+=x;return c->value*3+x; }
long outer(struct count *c,long x){return selected(c,x);}
''')
 run(['clang-18','-O2','-g','-emit-llvm','-c',source,'-o',out/'original.bc'],'source')
 before=run(['llvm-dis-18',out/'original.bc','-o','-'],'original-ir').decode()
 if not re.search(r'define internal fastcc i64 @selected\(',before):raise RuntimeError('fixture did not use internal Fast convention')
 promoted=before.replace('define internal fastcc i64 @selected(', 'define dso_local fastcc i64 @selected(',1)
 (out/'public.ll').write_text(promoted)
 run(['llvm-as-18',out/'public.ll','-o',out/'public.bc'],'public-input')
 run([a.tool,out/'public.bc',out/'export.bc'],'export')
 after=run(['llvm-dis-18',out/'export.bc','-o','-'],'export-ir').decode()
 body=re.search(r'define internal fastcc i64 @selected\.implementation\([^\n]*\) [^{]*\{\n(.*?)\n\}',after,re.S)
 original=re.search(r'define internal fastcc i64 @selected\([^\n]*\) [^{]*\{\n(.*?)\n\}',before,re.S)
 if not body or not original or body[1]!=original[1]:raise RuntimeError('implementation changed')
 if not re.search(r'define (?:dso_local )?i64 @selected\(',after) or 'call fastcc i64 @selected.implementation' not in after:raise RuntimeError('wrapper ABI not explicit')
 driver=out/'driver.c';driver.write_text('''#include <stdio.h>
struct count { long value; };extern long ENTRY(struct count *,long);
int main(void){struct count c={7};for(long i=-16;i<=16;++i)printf("%ld,%ld,%ld\\n",i,ENTRY(&c,i),c.value);return 0;}
''')
 for name,bc,entry in [('original',out/'original.bc','outer'),('export',out/'export.bc','selected')]:
  run(['clang-18','-O2',bc,driver,'-DENTRY='+entry,'-o',out/name],name+'-native')
  run([out/name],name+'-run')
 if run([out/'original'],'original-repeat')!=run([out/'export'],'export-repeat'):raise RuntimeError('C entry differs from original C caller')
 members=out/'members';members.write_text('selected\n')
 run([a.tool,out/'public.bc',out/'direct.bc','--inline-entry',members],'direct-export')
 direct=run(['llvm-dis-18',out/'direct.bc','-o','-'],'direct-ir').decode()
 if 'selected.implementation' in direct or not re.search(r'define (?:dso_local )?i64 @selected\(',direct):raise RuntimeError('direct export retained an adapter')
 if re.search(r'call fastcc i64 @selected\(',direct):raise RuntimeError('old caller kept a mismatched convention')
 # libbpf treats hidden globals as static verifier subprograms. A selected
 # entry must publish its checked global contract even when already C ABI.
 hidden=re.sub(r'(^define [^\n]*?)i64 @selected\(',r'\1hidden i64 @selected(',direct,count=1,flags=re.M)
 (out/'hidden.ll').write_text(hidden)
 run(['llvm-as-18',out/'hidden.ll','-o',out/'hidden.bc'],'hidden-input')
 run([a.tool,out/'hidden.bc',out/'visible.bc','--inline-entry',members],'hidden-export')
 visible=run(['llvm-dis-18',out/'visible.bc','-o','-'],'visible-ir').decode()
 if re.search(r'define [^\n]*hidden[^\n]*@selected\(',visible):raise RuntimeError('selected C entry remains hidden')
 for entry in ['selected','outer']:
  run(['clang-18','-O2',out/'direct.bc',driver,'-DENTRY='+entry,'-o',out/('direct-'+entry)],'direct-'+entry+'-native')
  if run([out/('direct-'+entry)],'direct-'+entry+'-run')!=run([out/'original'],'direct-oracle-'+entry):raise RuntimeError('direct export changed state or returns')
 unsupported=promoted.replace('define dso_local fastcc i64 @selected(', 'define dso_local preserve_mostcc i64 @selected(',1).replace('call fastcc i64 @selected(', 'call preserve_mostcc i64 @selected(')
 (out/'unsupported.ll').write_text(unsupported)
 run(['llvm-as-18',out/'unsupported.ll','-o',out/'unsupported.bc'],'unsupported-input')
 refusal=run([a.tool,out/'unsupported.bc',out/'refused.bc'],'unsupported-convention',False)
 run([a.tool,out/'unsupported.bc',out/'refused-direct.bc','--inline-entry',members],'unsupported-direct-convention',False)
 print('Unchanged Fast implementation; 33 C entries match original; other conventions refused.')
if __name__=='__main__':main()
