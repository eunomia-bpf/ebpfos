#!/usr/bin/env python3
"""Mutate a real unused-address entry; no fixture is loaded or executed."""
from pathlib import Path
import argparse,csv,json,shlex,subprocess
GENERATOR=r'''
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/IntrinsicInst.h>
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
 auto *f=m->getFunction(argv[2]);StringRef mode(argv[3]);if(!f||!f->arg_size()||!f->getArg(0)->getType()->isIntegerTy(64))return 4;
 auto *saved=f->getMetadata("ebpfos.source.value-abi");auto *logical=saved?dyn_cast<DISubroutineType>(saved->getOperand(0)):nullptr;if(!logical)return 5;
 auto *pointer=dyn_cast<DIDerivedType>(strip(logical->getTypeArray()[1]));auto *record=pointer?dyn_cast<DICompositeType>(strip(pointer->getBaseType())):nullptr;if(!record||record->isForwardDecl())return 6;
 if(mode=="word_use"||mode=="read"||mode=="write"||mode=="return_word"){
  IRBuilder<> b(&*f->getEntryBlock().getFirstInsertionPt());
  if(mode=="word_use")b.CreateAdd(f->getArg(0),b.getInt64(1),"control.use");
  if(mode=="read")b.CreateLoad(b.getInt64Ty(),b.CreateIntToPtr(f->getArg(0),b.getPtrTy()))->setVolatile(true);
  if(mode=="write")b.CreateStore(b.getInt64(1),b.CreateIntToPtr(f->getArg(0),b.getPtrTy()))->setVolatile(true);
  if(mode=="return_word")for(auto &block:*f)if(auto *r=dyn_cast<ReturnInst>(block.getTerminator()))r->setOperand(0,f->getArg(0));
 }
 if(mode=="physical_pointer"||mode=="physical_word32"){
  SmallVector<Type*,8> params;for(auto &a:f->args())params.push_back(a.getType());params[0]=mode=="physical_pointer"?static_cast<Type*>(PointerType::get(c,0)):Type::getInt32Ty(c);
  std::string name=f->getName().str();f->setName(name+".prior");auto *next=Function::Create(FunctionType::get(f->getReturnType(),params,false),f->getLinkage(),name,*m);next->setAttributes(f->getAttributes());next->setCallingConv(f->getCallingConv());
  ValueToValueMapTy map;for(unsigned i=0;i<f->arg_size();++i)map[f->getArg(i)]=next->getArg(i);SmallVector<ReturnInst*,4> returns;CloneFunctionInto(next,f,map,CloneFunctionChangeType::LocalChangesOnly,returns);f->eraseFromParent();f=next;
 }
 DIBuilder debug(*m,true);DIType *replacement=logical->getTypeArray()[1];
 if(mode=="wrong_nominal"||mode=="wrong_kind"||mode=="wrong_extent"||mode=="missing_member"||mode=="wrong_member_offset"){
  std::string name=record->getName().str()+(mode=="wrong_nominal"?"_wrong":"");auto size=mode=="wrong_extent"?64:record->getSizeInBits();SmallVector<Metadata*,32> members;
  for(auto *element:record->getElements())members.push_back(element);
  if(mode=="missing_member")members.pop_back();
  if(mode=="wrong_member_offset"){
   auto *first=cast<DIDerivedType>(members[0]);members[0]=debug.createMemberType(record,first->getName(),first->getFile(),first->getLine(),first->getSizeInBits(),first->getAlignInBits(),first->getOffsetInBits()+64,first->getFlags(),first->getBaseType());
  }
  auto elements=debug.getOrCreateArray(members);
  auto *other=mode=="wrong_kind"?debug.createUnionType(record->getScope(),name,record->getFile(),record->getLine(),size,64,DINode::FlagZero,elements):debug.createStructType(record->getScope(),name,record->getFile(),record->getLine(),size,64,DINode::FlagZero,nullptr,elements);
  replacement=debug.createPointerType(other,64);
 }
 if(mode=="pointer_width")replacement=debug.createPointerType(pointer->getBaseType(),32);
 if(mode=="address_space")replacement=debug.createPointerType(pointer->getBaseType(),64,0,1);
 if(mode=="add_const")replacement=debug.createPointerType(debug.createQualifiedType(dwarf::DW_TAG_const_type,record),64);
 if(mode=="pointer_typedef")replacement=debug.createTypedef(pointer,"pointer_alias",record->getFile(),record->getLine(),record->getScope());
 if(mode=="pointee_typedef")replacement=debug.createPointerType(debug.createTypedef(record,"record_alias",record->getFile(),record->getLine(),record->getScope()),64);
 SmallVector<Metadata*,8> signature;for(auto *t:logical->getTypeArray())signature.push_back(t);signature[1]=replacement;f->setMetadata("ebpfos.source.value-abi",MDNode::get(c,debug.createSubroutineType(debug.getOrCreateTypeArray(signature))));debug.finalize();
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['before','after','input','image','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--function',required=True);a=p.parse_args();a.out.mkdir(exist_ok=True);source=a.out/'controls.cpp';source.write_text(GENERATOR)
 flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True));cmd=list(map(str,['clang++-18','-O1',*flags,'-std=c++17',source,'-o',a.out/'controls']));q=subprocess.run(cmd,capture_output=True);(a.out/'build.json').write_text(json.dumps(dict(argv=cmd,rc=q.returncode,stderr=q.stderr.decode())));assert not q.returncode,q.stderr.decode()
 modes=['original','word_use','read','write','return_word','wrong_nominal','wrong_kind','wrong_extent','missing_member','wrong_member_offset','pointer_width','address_space','add_const','pointer_typedef','pointee_typedef','physical_pointer','physical_word32'];positive={'original','pointer_typedef','pointee_typedef'};members=a.out/'members';members.write_text(a.function+'\n');rows=[]
 for mode in modes:
  unit=a.out/(mode+'.bc');subprocess.run(list(map(str,[a.out/'controls',a.input,a.function,mode,unit])),check=True)
  for arm,tool in [('before',a.before),('after',a.after)]:
   report=a.out/(mode+'-'+arm+'.json');cmd=list(map(str,[tool,unit,a.image,members,report]));q=subprocess.run(cmd,capture_output=True);(a.out/(mode+'-'+arm+'-command.json')).write_text(json.dumps(dict(argv=cmd,rc=q.returncode,stderr=q.stderr.decode())))
   expected=0 if arm=='after'and mode in positive else 6;assert q.returncode==expected,(mode,arm,q.returncode,q.stderr.decode())
   rows.append(dict(control=mode,arm=arm,expected=expected,rc=q.returncode,passed=True,executed=False))
 with(a.out/'controls.csv').open('w')as f:w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)
 print(len(rows),'paired controls pass')
if __name__=='__main__':main()
