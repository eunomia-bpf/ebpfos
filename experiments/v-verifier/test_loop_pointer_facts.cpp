// SPDX-License-Identifier: GPL-2.0-only
#include "../../tools/componentizer/btf_container_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
int main(int argc,char **argv) {
 if(StringRef(argv[2])=="tag-next") {
  ebpfos::BTF image(argv[1]);auto ids=image.find(BTF_KIND_STRUCT,"node");
  if(ids.size()!=1)return 2;
  int tag=btf__add_type_tag(image.data,"rcu",ids[0]);if(tag<0)return 2;
  int pointer=btf__add_ptr(image.data,tag);if(pointer<0)return 2;
  auto *record=const_cast<btf_type *>(image.type(ids[0]));unsigned changed=0;
  for(unsigned i=0;i<btf_vlen(record);++i) {
   auto *field=const_cast<btf_member *>(btf_members(record))+i;
   if(StringRef(btf__name_by_offset(image.data,field->name_off))=="next") {field->type=pointer;++changed;}
  }
  __u32 size;const void *data=btf__raw_data(image.data,&size);
  std::error_code ec;raw_fd_ostream out(argv[3],ec);
  if(changed!=1 || ec || !data)return 2;out.write(static_cast<const char *>(data),size);return 0;
 }
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module)return 2;
 if(StringRef(argv[2])=="atomic") {
  auto *function=module->getFunction("loop_read");if(!function)return 2;
  ImageTypes types(argv[4],module->getDataLayout());unsigned changed=0;
  for(Instruction &i:instructions(function))if(auto *load=dyn_cast<LoadInst>(&i))
   if(load->getType()->isPointerTy())if(auto raw=rawAddress(types,load->getPointerOperand()))
    if(isa<PHINode>(raw->root)) {load->setAtomic(AtomicOrdering::Acquire);++changed;}
  if(changed!=1 || verifyModule(*module,&errs()))return 1;
  std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 2;WriteBitcodeToFile(*module,out);return 0;
 }
 ImageTypes types(argv[2],module->getDataLayout());bool candidate=StringRef(argv[3])=="candidate";
 unsigned casts=0,provedFunctions=0;
 for(Function &function:*module) {
  if(function.isDeclaration())continue;
  bool positive=function.getName()=="loop_read" || function.getName()=="nullable_read" || function.getName()=="branch_read";
  bool proved=false;
  for(Instruction &i:instructions(function)) {
   if(auto *phi=dyn_cast<PHINode>(&i))if(phi->getType()->isPointerTy()) {
    auto *fact=phi->getMetadata("ebpfos.btf.pointee");
    errs()<<"phi "<<function.getName()<<" expected="<<positive<<" candidate="<<candidate<<" fact=";if(fact)fact->print(errs());else errs()<<"none";errs()<<'\n';
    if(positive && candidate) {
     if(!fact)return 1;auto *id=mdconst::dyn_extract<ConstantInt>(fact->getOperand(0));
     auto *offset=mdconst::dyn_extract<ConstantInt>(fact->getOperand(1));
     if(!id || !offset || !offset->isZero() || types.image.name(id->getZExtValue())!="node")return 1;
     proved=true;
    } else if(fact)return 1;
   }
   if(auto *call=dyn_cast<CallInst>(&i))if(auto *callee=call->getCalledFunction())
    if(callee->getName()=="bpf_rdonly_cast") {
     if(!candidate || !positive)return 1;++casts;
     auto *id=dyn_cast<ConstantInt>(call->getArgOperand(1));
     if(!id || types.image.name(id->getZExtValue())!="parent")return 1;
    }
   if(auto *compare=dyn_cast<ICmpInst>(&i))
    for(Value *operand:compare->operands())if(auto *call=dyn_cast<CallInst>(operand))
     if(auto *callee=call->getCalledFunction())if(callee->getName()=="bpf_rdonly_cast")return 1;
  }
  if(proved)++provedFunctions;
 }
 return candidate ? (provedFunctions==3 && casts==3?0:1) : (casts==0?0:1);
}
