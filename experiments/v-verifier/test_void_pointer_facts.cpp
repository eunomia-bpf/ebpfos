// SPDX-License-Identifier: GPL-2.0-only
// Check facts with LLVM/libbpf APIs, never by matching printed IR.
#include "../../tools/componentizer/btf_container_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module)return 2;ImageTypes types(argv[2],module->getDataLayout());
 bool candidate=StringRef(argv[3])=="candidate";unsigned origins=0,casts=0;
 for(auto name:{"field_alias","return_alias"}) {
  auto *function=module->getFunction(name);if(!function || function->isDeclaration())return 1;
  for(Instruction &instruction:instructions(function)) {
   bool origin=isa<LoadInst>(instruction)&&instruction.getType()->isPointerTy();
   if(auto *call=dyn_cast<CallInst>(&instruction)) {
    auto *callee=call->getCalledFunction();
    if(callee && callee->getName()=="native_child")origin=true;
    if(callee && callee->getName()=="bpf_rdonly_cast") {
     ++casts;auto *id=dyn_cast<ConstantInt>(call->getArgOperand(1));
     if(!id || types.image.name(id->getZExtValue())!="parent")return 1;
    }
   }
   if(!origin)continue;++origins;
   auto *fact=instruction.getMetadata("ebpfos.btf.pointee");if(!fact)return 1;
   auto *id=mdconst::dyn_extract<ConstantInt>(fact->getOperand(0));
   auto *offset=mdconst::dyn_extract<ConstantInt>(fact->getOperand(1));
   if(!id || !offset || !offset->isZero())return 1;
   if(candidate ? types.image.name(id->getZExtValue())!="child" : !id->isZero())return 1;
  }
 }
 // A genuinely opaque native return does not acquire a record fact.
 auto *unknown=module->getFunction("opaque_return");if(!unknown)return 1;
 for(Instruction &i:instructions(unknown))if(auto *call=dyn_cast<CallInst>(&i)) {
  auto *callee=call->getCalledFunction();if(!callee || callee->getName()!="native_void")continue;
  auto *fact=i.getMetadata("ebpfos.btf.pointee");
  if(fact) {auto *id=mdconst::dyn_extract<ConstantInt>(fact->getOperand(0));if(!id || !id->isZero())return 1;}
 }
 return origins==2 && casts==(candidate?2:0)?0:1;
}
