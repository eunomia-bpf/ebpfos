#!/usr/bin/env python3
"""Keep registered native calls distinct from real compiled source imports."""
import argparse,json,subprocess
from pathlib import Path


def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['tool','previous','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);records=[]
 def run(argv,accept=True):
  q=subprocess.run(list(map(str,argv)),capture_output=True,text=True)
  records.append(dict(argv=list(map(str,argv)),returncode=q.returncode,stdout=q.stdout,stderr=q.stderr))
  (a.out/'commands.json').write_text(json.dumps(records))
  assert (q.returncode==0)==accept,(argv,q.stdout,q.stderr)
  return q
 def source(name,text):
  c=a.out/(name+'.c');c.write_text(text)
  target=a.out/(name+'.bc')
  run(['clang-18','-O1','-g','-fno-eliminate-unused-debug-types','-emit-llvm','-c',c,'-o',target])
  return target
 def link(name,tool,caller,*providers,flags=('--link',),accept=True):
  target=a.out/(name+'.bc');q=run([tool,*flags,caller,target,*providers],accept)
  return target,q
 caller=source('caller','''
extern long checked(long) __attribute__((section(".ksyms")));
extern long provider(long);
long root(long x) { return checked(x)+provider(x); }
''')
 provider=source('provider','long provider(long x) { return 3*x+7; }')
 wrong=source('wrong','void checked(void *x) { *(volatile long *)x=1; }')
 same=source('same','long checked(long x) { return x+1; }')
 mixed=source('mixed','long provider(long x) { return 3*x+7; } long checked(long x) { return x+1; }')
 declarations=run([a.tool,'--list-unbound',caller]).stdout.splitlines()
 assert declarations==['provider'],declarations
 link('previous-replaces-native',a.previous,caller,provider,wrong,flags=('--replace-native','--link'),accept=False)
 old,_=link('previous-preserves',a.previous,caller,provider)
 new,_=link('current-preserves',a.tool,caller,provider)
 assert old.read_bytes()==new.read_bytes()
 text=run(['llvm-dis-18',new,'-o','-']).stdout
 assert any(line.startswith('declare ')and'@checked('in line and'section ".ksyms"'in line for line in text.splitlines())
 assert any(line.startswith('define ')and'@provider('in line for line in text.splitlines())
 assert run([a.tool,'--list-unbound',new]).stdout==''
 # Previously, LinkOnlyNeeded could resolve this native declaration even
 # though the import planner had deliberately excluded it from `needed`.
 incidental,_=link('previous-incidental-native',a.previous,caller,mixed)
 old_text=run(['llvm-dis-18',incidental,'-o','-']).stdout
 assert any(line.startswith('define ')and'@checked('in line for line in old_text.splitlines())
 for label,body in [('matching-native',same),('different-native',wrong),('incidental-native',mixed)]:
  bodies=(body,) if body==mixed else (provider,body)
  _,q=link(label,a.tool,caller,*bodies,accept=False)
  assert 'compiled provider collides with checked native import: checked'in q.stderr
 # The explicit replacement mode is unchanged: a compatible interface can
 # still be composed, while an incompatible native prototype still refuses.
 for label,body,accept in [('explicit-same',same,True),('explicit-wrong',wrong,False)]:
  before,_=link(label+'-before',a.previous,caller,provider,body,flags=('--replace-native','--link'),accept=accept)
  after,_=link(label+'-after',a.tool,caller,provider,body,flags=('--replace-native','--link'),accept=accept)
  if accept:assert before.read_bytes()==after.read_bytes()
 for label,body in [('inspect-same',same),('inspect-wrong',wrong)]:
  before,_=link(label+'-before',a.previous,caller,provider,body,flags=())
  after,_=link(label+'-after',a.tool,caller,provider,body,flags=())
  assert before.read_bytes()==after.read_bytes()
 # An unbound source import does not become a native call to avoid a mismatch.
 wrong_provider=source('wrong-provider','long provider(void *x) { return *(volatile long *)x; }')
 _,q=link('unbound-mismatch',a.tool,caller,wrong_provider,accept=False)
 assert 'incompatible logical source prototype: provider'in q.stderr
 (a.out/'oracle.c').write_text('''
extern long root(long);
long checked(long x) { return 5*x-3; }
int main(void) { for(long i=-2048;i<2048;++i)if(root(i)!=8*i+4)return 1;return 0; }
''')
 run(['clang-18',new,a.out/'oracle.c','-o',a.out/'host']);run([a.out/'host'])
 print('bound native imports: selection, byte identity, 3 collision refusals, explicit replacement and source mismatch controls;4096 host pairs PASS')


if __name__=='__main__':main()
