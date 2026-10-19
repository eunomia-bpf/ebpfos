#!/usr/bin/env python3
"""One unused nested-pointer register ABI family; never a verifier model."""
import argparse,gzip,json,shlex,subprocess
from pathlib import Path

GENERATOR=r'''
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/Verifier.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Transforms/Utils/Cloning.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);if(!m)return 3;
 auto *old=m->getFunction("root");unsigned variant=std::stoul(argv[2]);
 auto *logical=old->getSubprogram()->getType();auto types=logical->getTypeArray();
 auto *outer=cast<DIDerivedType>(types[1]);auto *inner=cast<DIDerivedType>(outer->getBaseType());
 auto *record=cast<DICompositeType>(inner->getBaseType());
 old->setName("prior");auto *word=Type::getInt64Ty(c);
 auto *f=Function::Create(FunctionType::get(word,{word,word},false),old->getLinkage(),"root",m.get());
 for(auto attribute:old->getAttributes().getFnAttrs())f->addFnAttr(attribute);
 ValueToValueMapTy map;map[old->getArg(0)]=f->getArg(0);map[old->getArg(1)]=f->getArg(1);
 SmallVector<ReturnInst *,4> returns;CloneFunctionInto(f,old,map,CloneFunctionChangeType::LocalChangesOnly,returns);
 // CloneFunctionInto also copies the old pointer parameter attributes.
 SmallVector<AttributeSet,2> attributes{AttributeSet(),f->getAttributes().getParamAttrs(1)};
 f->setAttributes(AttributeList::get(c,f->getAttributes().getFnAttrs(),f->getAttributes().getRetAttrs(),attributes));
 old->eraseFromParent();DIBuilder debug(*m,true);DIType *source=outer;
 if(variant==1){IRBuilder<> b(&*f->getEntryBlock().getFirstInsertionPt());b.CreateAdd(f->getArg(0),b.getInt64(1));}
 if(variant==2){auto *other=debug.createForwardDecl(dwarf::DW_TAG_structure_type,"other",record->getScope(),record->getFile(),1,0,0);source=debug.createPointerType(debug.createPointerType(other,64),64);}
 if(variant==3)source=debug.createPointerType(debug.createPointerType(debug.createQualifiedType(dwarf::DW_TAG_const_type,record),64),64);
 if(variant==4)source=debug.createPointerType(debug.createPointerType(record,64,0,1),64);
 if(variant==5)source=debug.createPointerType(debug.createPointerType(record,32),64);
 if(variant==6)source=debug.createPointerType(debug.createPointerType(inner,64),64);
 if(variant==7)source=debug.createPointerType(debug.createTypedef(inner,"pointer_alias",record->getFile(),1,record->getScope()),64);
 if(variant==8)source=debug.createPointerType(inner,32);
 if(variant==9){IRBuilder<> b(&*f->getEntryBlock().getFirstInsertionPt());auto *p=b.CreateIntToPtr(f->getArg(0),PointerType::get(c,0));b.CreateLoad(word,p);}
 SmallVector<Metadata *,4> descriptions;for(auto *type:types)descriptions.push_back(type);descriptions[1]=source;
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray(descriptions));
 f->setMetadata("ebpfos.source.value-abi",MDNode::get(c,signature));debug.finalize();
 if(verifyModule(*m,&errs()))return 4;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 5;WriteBitcodeToFile(*m,out);
}
'''

def main():
 p=argparse.ArgumentParser(description=__doc__)
 for name in ['tool','before','pahole','out']:p.add_argument('--'+name,type=Path,required=True)
 a=p.parse_args();o=a.out.resolve();o.mkdir(parents=True,exist_ok=True)
 def run(label,argv,expected=0):
  argv=list(map(str,argv));q=subprocess.run(argv,capture_output=True)
  (o/(label+'.json.gz')).write_bytes(gzip.compress(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode())).encode()))
  assert q.returncode==expected,(label,q.stderr.decode());return q.stdout
 (o/'native.c').write_text('struct hidden {unsigned long value,guard;};unsigned long root(struct hidden **unused,unsigned long x){return x^0xa55a;}int main(void){return 0;}\n')
 (o/'source.c').write_text('struct hidden;unsigned long root(struct hidden **unused,unsigned long x){return x^0xa55a;}\n')
 run('native',['clang-18','-g','-O1','-fno-eliminate-unused-debug-types','-fno-pie','-no-pie',o/'native.c','-o',o/'native'])
 run('native-btf',[a.pahole,'-J',o/'native'])
 run('source',['clang-18','-g','-O1','-emit-llvm','-c',o/'source.c','-o',o/'source.bc'])
 (o/'generate.cpp').write_text(GENERATOR)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','--system-libs'],text=True))
 run('generator',['clang++-18',*flags,'-std=c++17','-O1',o/'generate.cpp','-o',o/'generate'])
 (o/'members').write_text('root\n');controls=[]
 names=['unused_chain','used_word','different_record','inner_const','inner_address_space','inner_width','extra_pointer','inner_typedef','outer_width','dereference']
 for variant,name in enumerate(names):
  unit=o/(name+'.bc');run(name+'-generate',[o/'generate',o/'source.bc',variant,unit]);before=unit.read_bytes()
  for arm,tool in [('before',a.before),('after',a.tool)]:
   accepted=arm=='after'and variant in {0,7};report=o/(name+'-'+arm+'.json')
   run(name+'-'+arm,[tool,unit,o/'native',o/'members',report],0 if accepted else 6)
   result=json.loads(report.read_text());assert result['compatible']==int(accepted)
   controls.append(dict(control=name,arm=arm,accepted=int(accepted),status=result['functions'][0]['status']))
  assert unit.read_bytes()==before,'audit changed executable input'
 (o/'driver.c').write_text('''struct hidden;extern unsigned long root(struct hidden **,unsigned long);
int main(void){unsigned long objects[16],guard[2]={0x1234,0x5678};
for(unsigned long x=0;x<4096;x++){struct hidden *p=x%3?(struct hidden*)&objects[x%16]:0;struct hidden *old=p;
if(root(&p,x)!=(x^0xa55a)||p!=old||guard[0]!=0x1234||guard[1]!=0x5678)return 1;}return 0;}
''')
 run('native-object',['clang-18','-O2','-c',o/'native.c','-Dmain=unused_main','-o',o/'native.o'])
 for arm,obj in [('native',o/'native.o'),('scalar',o/'unused_chain.bc')]:
  run(arm+'-object',['clang-18','-O2','-c',obj,'-o',o/(arm+'-root.o')])if obj.suffix=='.bc'else None
  run(arm+'-family-build',['clang-18','-static','-O2',o/(arm+'-root.o')if obj.suffix=='.bc'else obj,o/'driver.c','-o',o/(arm+'-family')])
  run(arm+'-family',[o/(arm+'-family')])
 (o/'summary.json.gz').write_bytes(gzip.compress(json.dumps(dict(controls=controls,host_pairs=4096,different=0)).encode()))
 print('unused pointer chain:20 paired audit controls;4096 native/scalar host ABI pairs match')

if __name__=='__main__':main()
