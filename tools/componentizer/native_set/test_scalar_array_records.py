#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""One fixed scalar-array register ABI family, with conservative refusals."""
import argparse,json,subprocess
from pathlib import Path
SOURCE=r'''
typedef unsigned long word;
typedef struct { word member[1]; } word_array;
typedef struct { unsigned member[2]; } pair_array;
struct box { word value; };
__attribute__((noinline,used)) word_array array_original(word_array input,struct box *out) {
 word v=(input.member[0]^out->value)*0x9e3779b97f4a7c15UL;
 out->value=v+17;return (word_array){{v^(v>>29)}};
}
__attribute__((noinline,used)) pair_array pair_original(word input,struct box *out) {
 word v=input;
 v=(v^out->value)*0x123456789abcdefUL;out->value=v+31;
 return (pair_array){{(unsigned)(v>>7),(unsigned)(v>>35)}};
}
word oracle_array(word v,struct box*out){return array_original((word_array){{v}},out).member[0];}
word oracle_pair(word v,struct box*out){pair_array r=pair_original(v,out);return r.member[0]|((word)r.member[1]<<32);}
'''
DRIVER=r'''
#include <stdint.h>
#include <stdio.h>
typedef unsigned long word;struct box{word value;};
extern word oracle_array(word,struct box*),oracle_pair(word,struct box*);
extern word __ebpfos_native_abi_array_original(word,struct box*),__ebpfos_native_abi_pair_original(word,struct box*);
int main(void){word s=0x123456789abcdefUL;for(unsigned i=0;i<4096;i++){
 s^=s<<13;s^=s>>7;s^=s<<17;struct box a={s^0xff00aa55UL},b=a;
 if(oracle_array(s,&a)!=__ebpfos_native_abi_array_original(s,&b)||a.value!=b.value)return 1;
 a.value=b.value=s*17;if(oracle_pair(~s,&a)!=__ebpfos_native_abi_pair_original(~s,&b)||a.value!=b.value)return 2;
 }puts("scalar_array_register_pairs=8192 mismatches=0");return 0;}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--exporter',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out;w.mkdir(exist_ok=True,parents=True);commands=[];controls=[]
 def run(label,argv):
  x=subprocess.run(list(map(str,argv)),capture_output=True);commands.append(dict(label=label,argv=list(map(str,argv)),rc=x.returncode));(w/(label+'.log')).write_bytes(x.stdout+x.stderr);(w/'commands.json').write_text(json.dumps(commands,indent=2));x.check_returncode();return x.stdout.decode()
 (w/'source.c').write_text(SOURCE);run('source',['clang-18','-O1','-g','-emit-llvm','-c',w/'source.c','-o',w/'source.bc']);ir=run('source-ir',['llvm-dis-18',w/'source.bc','-o','-']);base='NATIVE_FUNCTION(array_original, array_original, 0)\nNATIVE_FUNCTION(pair_original, pair_original, 0)\n';(w/'names').write_text('array_original\npair_original\n')
 def check(label,text=ir,definition=base,expected=0):
  (w/'input.ll').write_text(text);(w/'base.def').write_text(definition);data=json.loads(run(label,[a.exporter,w/'input.ll',w/'base.def',w/'names',w/(label+'.bc'),w/(label+'.def')]));assert data['exported']==expected,(label,data);run(label+'-verify',['opt-18','-passes=verify','-disable-output',w/(label+'.bc')]);controls.append(dict(control=label,exports=data['exported']))
 check('fixed-arrays',expected=2)
 for name in ['array_original','pair_original']:run(name+'-unchanged',['llvm-diff-18',w/'source.bc',w/'fixed-arrays.bc',name])
 (w/'driver.c').write_text(DRIVER);run('family-build',['clang-18','-O2','-static',w/'fixed-arrays.bc',w/'driver.c','-o',w/'family']);run('host-family',[w/'family'])
 # Preserve the same source register descriptions; corrupt only array evidence.
 assert 'DISubrange(count: 1)' in ir and 'DISubrange(count: 2)' in ir
 check('missing-count',ir.replace('DISubrange(count: 1)','DISubrange()').replace('DISubrange(count: 2)','DISubrange()'))
 check('wrong-count',ir.replace('DISubrange(count: 1)','DISubrange(count: 3)').replace('DISubrange(count: 2)','DISubrange(count: 3)'))
 check('unknown-count',ir.replace('DISubrange(count: 1)','DISubrange(count: -1)').replace('DISubrange(count: 2)','DISubrange(count: -1)'))
 check('nonzero-lower',ir.replace('DISubrange(count: 1)','DISubrange(count: 1, lowerBound: 1)').replace('DISubrange(count: 2)','DISubrange(count: 2, lowerBound: 1)'))
 check('explicit-stride',ir.replace('DISubrange(count: 1)','DISubrange(count: 1, stride: 8)').replace('DISubrange(count: 2)','DISubrange(count: 2, stride: 4)'))
 check('contracted-array-argument',definition=base+'NATIVE_ARG(array_original, 0, "arg:nonnull")\n',expected=1)
 annotation='\n!99990 = !{!"btf_type_tag", !"unknown-contract"}\n!99991 = !{!99990}\n'
 tagged='\n'.join(l[:-1]+', annotations: !99991)' if 'DICompositeType(tag: DW_TAG_array_type,' in l else l for l in ir.splitlines())+annotation
 check('annotated-array',tagged)
 element_tagged='\n'.join(l[:-1]+', annotations: !99991)' if 'DIDerivedType(tag: DW_TAG_typedef, name: "word",' in l else l for l in ir.splitlines())+annotation
 check('annotated-element',element_tagged,expected=1)
 vector='\n'.join(l[:-1]+', flags: DIFlagVector)' if 'DICompositeType(tag: DW_TAG_array_type,' in l else l for l in ir.splitlines())
 check('vector-array',vector)
 (w/'boolean.c').write_text(SOURCE.replace('word member[1]','_Bool member[1]'))
 run('boolean-source',['clang-18','-O1','-g','-emit-llvm','-c',w/'boolean.c','-o',w/'boolean.bc'])
 check('boolean-array',run('boolean-ir',['llvm-dis-18',w/'boolean.bc','-o','-']),expected=1)
 # A same-sized array of pointers has no scalar representation.
 pointer=SOURCE.replace('word member[1]','word *member[1]').replace('input.member[0]^out->value','(word)input.member[0]^out->value').replace('(word_array){{v^(v>>29)}}','(word_array){{(word*)(v^(v>>29))}}').replace('(word_array){{v}}','(word_array){{(word*)v}}').replace('return array_original((word_array){{(word*)v}},out).member[0];','return (word)array_original((word_array){{(word*)v}},out).member[0];')
 (w/'pointer.c').write_text(pointer);run('pointer-source',['clang-18','-O1','-g','-emit-llvm','-c',w/'pointer.c','-o',w/'pointer.bc']);check('pointer-array',run('pointer-ir',['llvm-dis-18',w/'pointer.bc','-o','-']),expected=1)
 (w/'controls.json').write_text(json.dumps(controls,indent=2));print(json.dumps(dict(controls=len(controls),host_pairs=8192)))
if __name__=='__main__':main()
