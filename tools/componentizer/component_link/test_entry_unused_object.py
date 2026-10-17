#!/usr/bin/env python3
"""Exercise unread complete-pointee ABI guards on a real erased-address unit.

LLVM builds host-only mutations; none is loaded or offered as an entry.
"""
import argparse,csv,gzip,json,shlex,subprocess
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
static DIType *strip(DIType *t){while(auto *d=dyn_cast_or_null<DIDerivedType>(t)){
 auto k=d->getTag();if(k!=dwarf::DW_TAG_typedef&&k!=dwarf::DW_TAG_const_type&&k!=dwarf::DW_TAG_volatile_type&&k!=dwarf::DW_TAG_restrict_type)break;t=d->getBaseType();}return t;}
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m)return 3;
 auto *f=m->getFunction(argv[2]);unsigned v=std::stoul(argv[3]);if(!f||f->arg_size()!=1||!f->getArg(0)->getType()->isIntegerTy(64))return 4;
 auto *saved=f->getMetadata("ebpfos.source.value-abi");auto *logical=saved?dyn_cast<DISubroutineType>(saved->getOperand(0)):nullptr;
 if(!logical||logical->getTypeArray().size()!=2)return 5;auto *pointer=dyn_cast<DIDerivedType>(strip(logical->getTypeArray()[1]));auto *record=pointer?dyn_cast<DICompositeType>(strip(pointer->getBaseType())):nullptr;
 if(!pointer||!record||record->isForwardDecl())return 6;
 if(v==1){IRBuilder<> b(&*f->getEntryBlock().getFirstInsertionPt());b.CreateAdd(f->getArg(0),b.getInt64(1),"control.word.use");}
 if(v==9||v==10){
  std::string n=f->getName().str();f->setName(n+".prior");Type *arg=v==9?static_cast<Type*>(Type::getInt32Ty(c)):PointerType::get(c,0);
  auto *next=Function::Create(FunctionType::get(f->getReturnType(),{arg},false),f->getLinkage(),n,*m);next->setAttributes(f->getAttributes());next->setCallingConv(f->getCallingConv());
  ValueToValueMapTy map;map[f->getArg(0)]=next->getArg(0);SmallVector<ReturnInst*,4> returns;CloneFunctionInto(next,f,map,CloneFunctionChangeType::LocalChangesOnly,returns);f->eraseFromParent();f=next;
 }
 DIBuilder debug(*m,true);DIType *replacement=logical->getTypeArray()[1];
 if(v==2||v==3||v==6){
  auto name=v==2?record->getName().str()+"_wrong":record->getName().str();auto size=v==6?64:record->getSizeInBits();
  auto *other=v==3?debug.createUnionType(record->getScope(),name,record->getFile(),record->getLine(),size,64,DINode::FlagZero,record->getElements()):debug.createStructType(record->getScope(),name,record->getFile(),record->getLine(),size,64,DINode::FlagZero,nullptr,record->getElements());
  replacement=debug.createPointerType(debug.createQualifiedType(dwarf::DW_TAG_const_type,other),64);
 }
 if(v==4)replacement=debug.createPointerType(pointer->getBaseType(),32);
 if(v==5)replacement=debug.createPointerType(record,64);
 if(v==7)replacement=debug.createTypedef(pointer,"unused_pointer_alias",record->getFile(),record->getLine(),record->getScope());
 if(v==8)replacement=debug.createPointerType(debug.createQualifiedType(dwarf::DW_TAG_const_type,debug.createTypedef(record,"unused_record_alias",record->getFile(),record->getLine(),record->getScope())),64);
 if(v==11)replacement=debug.createPointerType(pointer->getBaseType(),64,0,1);
 auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({logical->getTypeArray()[0],replacement}));f->setMetadata("ebpfos.source.value-abi",MDNode::get(c,signature));debug.finalize();
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec,sys::fs::OF_None);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','input','image','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--function',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True);source=a.out/'controls.cpp';source.write_text(GENERATOR)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True));args=['clang++-18','-O1',*flags,'-std=c++17',str(source),'-o',str(a.out/'controls')];q=subprocess.run(args,capture_output=True);(a.out/'build.json').write_text(json.dumps(dict(argv=args,rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode())));assert q.returncode==0,q.stderr
 members=a.out/'members';members.write_text(a.function+'\n');result=[]
 names=['unused_complete_object','executable_word_use','wrong_nominal','wrong_record_kind','pointer_width','missing_const','wrong_object_extent','pointer_typedef','pointee_typedef','physical_word_width','physical_pointer','address_space']
 for v,name in enumerate(names):
  unit=a.out/(name+'.bc');subprocess.run(list(map(str,[a.out/'controls',a.input,a.function,v,unit])),check=True)
  for arm,tool in [('before',a.before),('after',a.after)]:
   report=a.out/(name+'-'+arm+'.json');argv=list(map(str,[tool,unit,a.image,members,report]));q=subprocess.run(argv,capture_output=True);(a.out/(name+'-'+arm+'-command.json')).write_text(json.dumps(dict(argv=argv,rc=q.returncode,stdout=q.stdout.decode(),stderr=q.stderr.decode())));expected=0 if arm=='after'and v in[0,7,8]else 6;assert q.returncode==expected,(name,arm,q.returncode,q.stderr.decode());row=json.loads(report.read_text())['functions'][0];result.append(dict(control=name,arm=arm,rc=q.returncode,status=row['status'],expected=expected,passed=True,scope='host-only;never loaded or executed'))
 with(a.out/'controls.csv').open('w')as f:c=csv.DictWriter(f,fieldnames=list(result[0]),lineterminator='\n');c.writeheader();c.writerows(result)
 print(len(result),'paired results pass')
if __name__=='__main__':main()
