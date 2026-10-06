// SPDX-License-Identifier: GPL-2.0-only
#include "../../tools/componentizer/btf_container_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 if(StringRef(argv[1])=="tag-next") {
  ebpfos::BTF image(argv[2]);auto ids=image.find(BTF_KIND_STRUCT,"node");if(ids.size()!=1)return 2;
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
 ImageTypes types(argv[2],module->getDataLayout());bool candidate=StringRef(argv[3])=="candidate";
 unsigned casts=0,proved=0,dynamicLoads=0;
 for(Function &function:*module) {
  if(function.isDeclaration())continue;
  bool positive=function.getName()=="offset_read" || function.getName()=="scaled_read";
  bool finite=function.getName()=="finite_read";
  bool loopProved=false;
  for(Instruction &i:instructions(function)) {
   if(auto *load=dyn_cast<LoadInst>(&i))if(auto *gep=dyn_cast<GetElementPtrInst>(load->getPointerOperand())) {
    APInt offset(types.layout.getIndexSizeInBits(0),0);
    if(load->getType()->isPointerTy() && !gep->accumulateConstantOffset(types.layout,offset)) {
     if(positive || finite) {
      ++dynamicLoads;auto *fact=load->getMetadata("ebpfos.btf.pointee");
      if(bool(fact)!=candidate)return 1;
      if(fact) {
       auto *id=mdconst::dyn_extract<ConstantInt>(fact->getOperand(0));
       auto *delta=mdconst::dyn_extract<ConstantInt>(fact->getOperand(1));
       if(!id || !delta || !delta->isZero() || types.image.name(id->getZExtValue())!="node")return 1;
      }
     }
     else if(load->getMetadata("ebpfos.btf.pointee"))return 1;
    }
   }
   if(auto *phi=dyn_cast<PHINode>(&i))if(phi->getType()->isPointerTy()) {
    auto *fact=phi->getMetadata("ebpfos.btf.pointee");
    errs()<<"phi "<<function.getName()<<" positive="<<positive<<" candidate="<<candidate<<" fact="<<bool(fact)<<'\n';
    if(bool(fact)!=(positive && candidate))return 1;
    if(fact)loopProved=true;
   }
   if(auto *call=dyn_cast<CallInst>(&i))if(auto *callee=call->getCalledFunction())
    if(callee->getName()=="bpf_rdonly_cast") {
     if(!candidate || !(positive || finite))return 1;++casts;
     auto *id=dyn_cast<ConstantInt>(call->getArgOperand(1));
     if(!id || types.image.name(id->getZExtValue())!="parent")return 1;
    }
   if(auto *compare=dyn_cast<ICmpInst>(&i))for(Value *operand:compare->operands())
    if(auto *call=dyn_cast<CallInst>(operand))if(auto *callee=call->getCalledFunction())
     if(callee->getName()=="bpf_rdonly_cast")return 1;
  }
  if(loopProved)++proved;
 }
 errs()<<"loads="<<dynamicLoads<<" casts="<<casts<<" proved="<<proved<<'\n';
 if(dynamicLoads!=3 || casts!=(candidate?3u:0u) || proved!=(candidate?2u:0u))return 1;
 // Exercise index PHIs, scaling, signed offsets, overflow and cyclic choices
 // independently of Clang's choice to produce selects in the C fixture.
 auto ids=types.image.find(BTF_KIND_STRUCT,"node");if(ids.size()!=1)return 2;
 auto *signature=FunctionType::get(Type::getVoidTy(context),
     {PointerType::get(context,0),Type::getInt1Ty(context),Type::getInt64Ty(context)},false);
 auto *function=Function::Create(signature,GlobalValue::InternalLinkage,"index_choices",*module);
 auto *entry=BasicBlock::Create(context,"entry",function),*left=BasicBlock::Create(context,"left",function);
 auto *right=BasicBlock::Create(context,"right",function),*join=BasicBlock::Create(context,"join",function);
 IRBuilder<> at(entry);at.CreateCondBr(function->getArg(1),left,right);
 at.SetInsertPoint(left);at.CreateBr(join);at.SetInsertPoint(right);at.CreateBr(join);at.SetInsertPoint(join);
 auto *index=at.CreatePHI(at.getInt64Ty(),2);index->addIncoming(at.getInt64(0),left);index->addIncoming(at.getInt64(8),right);
 auto resolve=[&](Value *value)->std::optional<Address> {
  return value==function->getArg(0)?std::optional<Address>({ids[0],0}):std::nullopt;
 };
 auto check=[&](Type *element,Value *offset,bool expected) {
  Value *address=at.CreateGEP(element,function->getArg(0),offset);
  auto fact=loadedPointer(types,address,at.getPtrTy(),resolve);
  if(bool(fact)!=expected || (fact && *fact!=Address{ids[0],0}))return false;
  return true;
 };
 if(!check(at.getInt8Ty(),index,true) ||
    !check(at.getPtrTy(),at.CreateSelect(function->getArg(1),at.getInt64(0),at.getInt64(1)),true) ||
    !check(at.getInt8Ty(),at.CreateSelect(function->getArg(1),at.getInt64(0),at.getInt64(-8)),false) ||
    !check(at.getPtrTy(),at.CreateSelect(function->getArg(1),at.getInt64(0),at.getInt64(INT64_MAX)),false) ||
    !check(at.getPtrTy(),at.CreateZExt(function->getArg(1),at.getInt64Ty()),true) ||
    !check(at.getInt8Ty(),at.CreateSExt(function->getArg(1),at.getInt64Ty()),false) ||
    !check(at.getInt8Ty(),at.CreateTrunc(at.CreateSelect(function->getArg(1),
        at.getInt64(0),at.getInt64(4294967304)),at.getInt32Ty()),true) ||
    !check(at.getInt8Ty(),function->getArg(2),false))return 1;
 auto *cycle=BasicBlock::Create(context,"cycle",function),*exit=BasicBlock::Create(context,"exit",function);
 at.CreateBr(cycle);at.SetInsertPoint(cycle);auto *recursive=at.CreatePHI(at.getInt64Ty(),2);
 recursive->addIncoming(at.getInt64(0),join);recursive->addIncoming(recursive,cycle);
 if(!check(at.getInt8Ty(),recursive,false))return 1;
 at.CreateCondBr(function->getArg(1),cycle,exit);at.SetInsertPoint(exit);at.CreateRetVoid();
 return verifyModule(*module,&errs())?1:0;
}
