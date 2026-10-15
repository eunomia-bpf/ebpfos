#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One typed-record ABI family: complete pointer fields, aliases and refusals."""
import argparse,json,subprocess
from pathlib import Path
SOURCE = r"""struct box { unsigned long value; };
struct pair { struct box *first; struct box *second; };
struct single { struct box *value; };
struct nested { struct pair pair; };
struct single_union { union { struct box *value; } slot; };
__attribute__((noinline,used)) unsigned long pair_call(unsigned long seed, struct pair p) {
 p.first->value = p.first->value * 13 + seed;
 p.second->value ^= p.first->value + 17;
 return p.first->value + p.second->value * 3;
}
__attribute__((noinline,used)) unsigned long single_call(struct single p, unsigned long seed) {
 p.value->value ^= seed; return p.value->value * 7;
}
__attribute__((noinline,used)) unsigned long nested_call(struct nested p, unsigned long seed) {
 p.pair.first->value += seed; p.pair.second->value *= 19;
 return p.pair.first->value ^ p.pair.second->value;
}
__attribute__((noinline,used)) unsigned long union_call(struct single_union p, unsigned long seed) {
 p.slot.value->value += seed * 23; return p.slot.value->value;
}
"""
DRIVER = r"""#include <stdio.h>
struct box {unsigned long value;};struct pair {struct box *first,*second;};
struct single {struct box *value;};struct nested {struct pair pair;};
struct single_union {union {struct box *value;} slot;};
extern unsigned long pair_call(unsigned long,struct pair);
extern unsigned long single_call(struct single,unsigned long);
extern unsigned long nested_call(struct nested,unsigned long);
extern unsigned long union_call(struct single_union,unsigned long);
extern unsigned long __ebpfos_native_abi_pair_call(unsigned long,struct box*,struct box*);
extern unsigned long __ebpfos_native_abi_single_call(struct box*,unsigned long);
extern unsigned long __ebpfos_native_abi_nested_call(struct box*,struct box*,unsigned long);
extern unsigned long __ebpfos_native_abi_union_call(struct box*,unsigned long);
int main(void) {
 unsigned long state=0x843676254321UL;
 for(unsigned i=0;i<8192;++i) {
  state^=state<<13;state^=state>>7;state^=state<<17;
  struct box a={state},b={~state},c=a,d=b;
  struct box *x=i%3?&b:&a,*y=i%3?&d:&c;
  struct pair p={&a,x};struct nested n={{&a,x}};
  unsigned long u=pair_call(state,p),v=__ebpfos_native_abi_pair_call(state,&c,y);
  if(u!=v || a.value!=c.value || b.value!=d.value)return 1;
  struct single s={&a};u=single_call(s,~state);v=__ebpfos_native_abi_single_call(&c,~state);
  if(u!=v || a.value!=c.value || b.value!=d.value)return 2;
  u=nested_call(n,state);v=__ebpfos_native_abi_nested_call(&c,y,state);
  if(u!=v || a.value!=c.value || b.value!=d.value)return 3;
  struct single_union z={{&a}};u=union_call(z,state);v=__ebpfos_native_abi_union_call(&c,state);
  if(u!=v || a.value!=c.value || b.value!=d.value)return 4;
 }
 puts("typed record ABI: 32768 complete result/store pairs, zero differences");return 0;
}
"""
def main():
 p=argparse.ArgumentParser();p.add_argument('--tool',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve();w.mkdir(parents=True,exist_ok=True);commands=[];checks=[]
 def run(label,argv):
  argv=list(map(str,argv));z=subprocess.run(argv,capture_output=True);(w/(label+'.log')).write_bytes(z.stdout+z.stderr);commands.append(dict(label=label,argv=argv,rc=z.returncode));(w/'commands.json').write_text(json.dumps(commands,indent=2));z.check_returncode();return z.stdout
 def export(label,source,names,expected):
  (w/(label+'.c')).write_text(source);run(label+'-source',['clang-18','-O1','-g','-emit-llvm','-c',w/(label+'.c'),'-o',w/(label+'.bc')]);(w/'base.def').write_text(''.join('NATIVE_FUNCTION('+n+', '+n+', 0)\n' for n in names));(w/'requests').write_text('\n'.join(names)+'\n')
  report=json.loads(run(label+'-export',[a.tool.resolve(),w/(label+'.bc'),w/'base.def',w/'requests',w/(label+'-out.bc'),w/(label+'.def')]))
  assert report['exported']==expected,(label,report)
  run(label+'-verify',['opt-18','-passes=verify','-disable-output',w/(label+'-out.bc')])
  for n in names:run(label+'-diff-'+n,['llvm-diff-18',w/(label+'.bc'),w/(label+'-out.bc'),n])
  checks.append(dict(control=label,exports=report['exported'],original_bodies_equal=True));return report
 names=['pair_call','single_call','nested_call','union_call'];export('family',SOURCE,names,4)
 text=run('family-disassemble',['llvm-dis-18',w/'family-out.bc','-o','-']).decode()
 assert 'ptrtoint' not in text and 'inttoptr' not in text
 for name in names:
  entry=text.split('@__ebpfos_native_abi_'+name+'(',1)[1].split('\n}',1)[0]
  assert '@'+name+'(' not in entry, 'physical ABI export must contain the body, not a wrapper'
 (w/'driver.c').write_text(DRIVER);run('family-build',['clang-18','-O2','-static',w/'family-out.bc',w/'driver.c','-o',w/'family'])
 assert b'32768 complete result/store pairs, zero differences' in run('family-host',[w/'family'])
 export('padded','struct box {unsigned long value;};struct padded {struct box *p;unsigned char tag;};__attribute__((used,noinline)) unsigned long bad(struct padded a){return a.p->value+a.tag;}',['bad'],0)
 export('union','struct box {unsigned long value;};union choice {struct box *p;unsigned long bits;};__attribute__((used,noinline)) unsigned long bad(union choice a){return a.p->value;}',['bad'],0)
 export('field-contract','struct box {unsigned long value;};struct single {struct box *p __attribute__((btf_decl_tag("proof-required")));};__attribute__((used,noinline)) unsigned long bad(struct single a){return a.p->value;}',['bad'],0)
 export('pointer-record-result','struct box {unsigned long value;};struct single {struct box *p;};__attribute__((used,noinline)) struct single bad(struct box *p){return (struct single){p};}',['bad'],0)
 export('address-space','struct box {unsigned long value;};struct single {struct box __attribute__((address_space(1))) *p;};__attribute__((used,noinline)) unsigned long bad(struct single a){return a.p->value;}',['bad'],0)
 # Corrupt a complete two-register source description: both registers cannot
 # claim the first field. The real body and pointer argument types stay fixed.
 original=run('input-disassemble',['llvm-dis-18',w/'family.bc','-o','-']).decode();assert 'DW_OP_LLVM_fragment, 64, 64' in original
 (w/'overlap.ll').write_text(original.replace('DW_OP_LLVM_fragment, 64, 64','DW_OP_LLVM_fragment, 0, 64'))
 (w/'base.def').write_text('NATIVE_FUNCTION(pair_call, pair_call, 0)\n');(w/'requests').write_text('pair_call\n')
 report=json.loads(run('overlap-export',[a.tool.resolve(),w/'overlap.ll',w/'base.def',w/'requests',w/'overlap-out.bc',w/'overlap.def']));assert report['exported']==0
 run('overlap-diff',['llvm-diff-18',w/'overlap.ll',w/'overlap-out.bc','pair_call'])
 checks.append(dict(control='overlapping source fields',exports=0,original_bodies_equal=True))
 (w/'summary.json').write_text(json.dumps(dict(controls=checks,host_pairs=32768,differences=0,kvm=False,admission_credit=0),indent=2));print(json.dumps(dict(controls=len(checks),host_pairs=32768,differences=0)))
if __name__=='__main__':main()
