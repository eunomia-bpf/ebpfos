from tests.compiler.ir import assert_same_ir
#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Typed source closures specialize real callbacks without privatizing state."""
import argparse,csv,json,subprocess
from pathlib import Path

SOURCE='''
unsigned long state;
unsigned long callback(unsigned long x) { return 3*x; }
__attribute__((noinline)) unsigned long adaptor(unsigned long x, unsigned long (*f)(unsigned long)) {
  ++*(volatile unsigned long *)&state;
  return f(x)+state;
}
unsigned long root(unsigned long x) { return adaptor(x,callback); }
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['units','tool','previous','out']:p.add_argument('--'+key,type=Path,required=True)
 a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);records=[]
 def run(argv,accept=True):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True,text=True);records.append(dict(argv=argv,rc=q.returncode,stdout=q.stdout,stderr=q.stderr));(a.out/'commands.json').write_text(json.dumps(records))
  assert(q.returncode==0)==accept,(argv,q.stdout,q.stderr)
  return q
 (a.out/'source.c').write_text(SOURCE)
 run(['clang-18','-O0','-Xclang','-disable-O0-optnone','-g','-emit-llvm','-c',a.out/'source.c','-o',a.out/'source.bc'])
 run([a.units,'--input',a.out/'source.bc','--out',a.out/'units','--select-function=root,adaptor,callback','--preserve-root-inlining'])
 with(a.out/'units/functions-0.tsv').open()as f:units={r['function']:a.out/'units'/(r['id']+'.bc')for r in csv.DictReader(f,delimiter='\t')}
 def join(tool,target,*flags,accept=True,provider=None):
  return run([tool,*flags,units['root'],a.out/target,units['adaptor'],provider or units['callback']],accept)
 join(a.previous,'old.bc','--link');join(a.tool,'default.bc','--link')
 assertassert_same_ir(a.out/'old.bc', a.out/'default.bc') is None
 join(a.tool,'source-closure.bc','--source-closure')
 text=run(['llvm-dis-18',a.out/'source-closure.bc','-o','-']).stdout
 assert any(x.startswith('define internal ')and'@adaptor('in x for x in text.splitlines())
 assert any(x.startswith('@state = ')and'internal'not in x for x in text.splitlines())
 assert any(x.startswith('define ')and'internal'not in x and'@root('in x for x in text.splitlines())
 for name in ['default','source-closure']:
  run(['opt-18','-passes=default<O2>,verify',a.out/(name+'.bc'),'-o',a.out/(name+'-opt.bc')])
 before=run(['llvm-dis-18',a.out/'default-opt.bc','-o','-']).stdout
 after=run(['llvm-dis-18',a.out/'source-closure-opt.bc','-o','-']).stdout
 assert 'call i64 %'in before
 assert not any(' call 'in x and'@'not in x for x in after.splitlines())
 (a.out/'oracle.c').write_text('''extern unsigned long root(unsigned long),state;
int main(void){for(unsigned long i=0;i<1025;i++)if(root(i)!=3*i+i+1||state!=i+1)return 1;return 0;}
''')
 run(['clang-18','-Wno-override-module',a.out/'source-closure-opt.bc',a.out/'oracle.c','-o',a.out/'host']);run([a.out/'host'])
 raw=run(['llvm-dis-18',units['callback'],'-o','-']).stdout
 assert 'name: "unsigned long", size: 64'in raw
 (a.out/'wrong.ll').write_text(raw.replace('name: "unsigned long", size: 64','name: "unsigned long", size: 32'))
 run(['llvm-as-18',a.out/'wrong.ll','-o',a.out/'wrong.bc']);bad=join(a.tool,'refused.bc','--source-closure',accept=False,provider=a.out/'wrong.bc');assert'incompatible logical source prototype'in bad.stderr
 (a.out/'summary.json').write_text(json.dumps(dict(default_byte_identical=True,source_callback_closed=True,shared_state_external=True,host_return_and_state_pairs=1025,source_mismatch_refused=True)))
 print('source closure: default bytes unchanged;callback closed;1025 host return/state pairs;source mismatch refuses PASS')
