#!/usr/bin/env python3
"""Check address-only restoration and atomic refusals on a real packet body."""
import argparse,csv,json,shlex,subprocess
from pathlib import Path
MUTATOR=r'''
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/DIBuilder.h>
#include <llvm/IR/IRBuilder.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Analysis/ValueTracking.h>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic d;auto m=parseIRFile(argv[1],d,c);if(!m)return 3;
 auto *f=m->getFunction(argv[2]);StringRef mode(argv[3]);if(!f)return 4;
 IntToPtrInst *address=nullptr;
 for(auto &i:instructions(f))if(auto *p=dyn_cast<IntToPtrInst>(&i))
  if(auto *call=dyn_cast<CallInst>(p->getOperand(0));call && call->arg_size() &&
     call->getArgOperand(0)->getType()->isPointerTy() &&
     getUnderlyingObject(call->getArgOperand(0))==f->getArg(f->arg_size()-1))address=p;
 if(!address)return 5;
 IRBuilder<> b(address->getNextNode());auto *sink=new GlobalVariable(*m,b.getInt64Ty(),false,GlobalValue::ExternalLinkage,nullptr,"control_sink");
 auto keep=[&](Value *v){if(v->getType()->isIntegerTy(1))v=b.CreateZExt(v,b.getInt64Ty());b.CreateStore(v,sink)->setVolatile(true);};
 if(mode=="read")b.CreateLoad(b.getInt64Ty(),address)->setVolatile(true);
 else if(mode=="write")b.CreateStore(b.getInt64(9),address)->setVolatile(true);
 else if(mode=="escape")keep(b.CreatePtrToInt(address,b.getInt64Ty()));
 else if(mode=="call")b.CreateCall(m->getOrInsertFunction("control_call",FunctionType::get(b.getVoidTy(),{b.getPtrTy()},false)),{address});
 else if(mode=="offset")keep(b.CreatePtrToInt(b.CreateGEP(b.getInt8Ty(),address,b.getInt64(1)),b.getInt64Ty()));
 else if(mode=="arithmetic")keep(b.CreateAdd(b.CreatePtrToInt(address,b.getInt64Ty()),b.getInt64(1)));
 else if(mode=="order")keep(b.CreateICmpULT(address,sink));
 else if(mode=="eq")keep(b.CreateICmpEQ(address,sink));
 else if(mode=="ne")keep(b.CreateICmpNE(address,sink));
 else if(mode=="unused")address->replaceAllUsesWith(ConstantPointerNull::get(b.getPtrTy()));
 else if(mode=="packet-flag"){
  auto v=f->getFnAttribute("ebpfos.scalar-tail").getValueAsString().str();auto at=v.find("i64");if(at==std::string::npos)return 6;v.insert(at+3,"s");f->addFnAttr("ebpfos.scalar-tail",v);
 }
 else if(mode=="layout32"){
  auto v=m->getDataLayoutStr();auto at=v.find("p:64:64");if(at==std::string::npos)return 10;v.replace(at,7,"p:32:32");m->setDataLayout(v);
 }
 else if(mode!="original"){
  auto *node=f->getMetadata("ebpfos.source.value-abi");auto *logical=cast<DISubroutineType>(node->getOperand(0));
  auto *pointer=cast<DIDerivedType>(logical->getTypeArray()[1]);auto *record=cast<DICompositeType>(pointer->getBaseType());
  DIBuilder debug(*m,true);DIType *replacement=pointer;
  if(mode=="name"||mode=="kind"||mode=="size")replacement=debug.createPointerType(debug.createForwardDecl(mode=="kind"?dwarf::DW_TAG_union_type:dwarf::DW_TAG_structure_type,
   mode=="name"?record->getName().str()+"_other":record->getName(),record->getScope(),record->getFile(),record->getLine(),0,mode=="size"?64:0),64);
  else if(mode=="width")replacement=debug.createPointerType(record,32);
  else if(mode=="const")replacement=debug.createPointerType(debug.createQualifiedType(dwarf::DW_TAG_const_type,record),64);
  else if(mode=="space")replacement=debug.createPointerType(record,64,0,1);
  else if(mode=="alias")replacement=debug.createTypedef(pointer,"opaque_alias",record->getFile(),record->getLine(),record->getScope());
  else return 7;
  SmallVector<Metadata *,5> values;for(auto *type:logical->getTypeArray())values.push_back(type);values[1]=replacement;
  f->setMetadata("ebpfos.source.value-abi",MDNode::get(c,debug.createSubroutineType(debug.getOrCreateTypeArray(values))));debug.finalize();
 }
 if(sink->use_empty())sink->eraseFromParent();if(verifyModule(*m,&errs()))return 8;
 std::error_code e;raw_fd_ostream out(argv[4],e);if(e)return 9;WriteBitcodeToFile(*m,out);return 0;
}
'''
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for n in ['tool','checker','input','image','out']:p.add_argument('--'+n,type=Path,required=True)
 p.add_argument('--function',required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
 src=a.out/'mutator.cpp';src.write_text(MUTATOR);flags=shlex.split(subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--system-libs','--libs','all'],text=True));cmd=['clang++-18',src,*flags,'-std=c++17','-O2','-o',a.out/'mutator'];q=subprocess.run(list(map(str,cmd)),capture_output=True);(a.out/'build.json').write_text(json.dumps(dict(argv=list(map(str,cmd)),rc=q.returncode,stderr=q.stderr.decode())));assert not q.returncode,q.stderr.decode()
 cases=['original','eq','ne','unused','alias','read','write','escape','call','offset','arithmetic','order','name','kind','size','width','const','space','packet-flag','layout32'];positive={'original','eq','ne','unused','alias'};rows=[];members=a.out/'members';members.write_text(a.function+'\n')
 for case in cases:
  d=a.out/case;d.mkdir(exist_ok=True);unit=d/'input.bc';subprocess.run(list(map(str,[a.out/'mutator',a.input,a.function,case,unit])),check=True)
  cmd=list(map(str,[a.tool,unit,a.image,members,d/'output.bc',d/'report.json']));q=subprocess.run(cmd,capture_output=True);(d/'command.json').write_text(json.dumps(dict(argv=cmd,rc=q.returncode,stderr=q.stderr.decode())))
  if case=='layout32':
   assert q.returncode and b'BTF and LLVM pointer storage sizes differ' in q.stderr
   assert not (d/'output.bc').exists()
   rows.append(dict(case=case,restored=False,status='incompatible_pointer_storage',opaque_address_formals='',refusal_keeps_module=True,IR_verified=True,executed=False))
   continue
  assert not q.returncode,q.stderr.decode();report=json.loads((d/'report.json').read_text());root=next(x for x in report if x['function']==a.function);accepted=root['status']=='registers_restored';assert accepted==(case in positive),(case,root)
  subprocess.run(['opt-18','-passes=verify',str(d/'output.bc'),'-disable-output'],check=True)
  unchanged=''
  if not accepted:
   q=subprocess.run(['llvm-diff-18',str(unit),str(d/'output.bc')],capture_output=True);assert not q.returncode,(case,q.stderr.decode());unchanged=True
  else:
   cmd=list(map(str,[a.checker,d/'output.bc',a.image,members,d/'abi.json']));q=subprocess.run(cmd,capture_output=True);assert not q.returncode,(case,q.stderr.decode(),(d/'abi.json').read_text())
  rows.append(dict(case=case,restored=accepted,status=root['status'],opaque_address_formals=root.get('opaque_identity_formals',''),refusal_keeps_module=unchanged,IR_verified=True,executed=False))
 with(a.out/'checks.csv').open('w',newline='')as f:c=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');c.writeheader();c.writerows(rows)
 print('Opaque address controls',len(rows),flush=True)
if __name__=='__main__':main()
