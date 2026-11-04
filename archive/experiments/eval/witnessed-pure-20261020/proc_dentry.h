// SPDX-License-Identifier: GPL-2.0-only
// Complete private source-layout dentries, proc inodes and PIDs.
#pragma once
static bool procDentrySignature(llvm::Function &function) {
 using namespace llvm;
 auto &module=*function.getParent();auto &context=module.getContext();
 auto *dentry=StructType::getTypeByName(context,"struct.dentry");
 auto *proc=StructType::getTypeByName(context,"struct.proc_inode");
 auto *pid=StructType::getTypeByName(context,"struct.pid");
 if(function.getName()!="pid_delete_dentry" || function.arg_size()!=1 ||
    !function.getArg(0)->getType()->isPointerTy() || !function.getReturnType()->isIntegerTy(32) ||
    !dentry || !proc || !pid || dentry->isOpaque() || proc->isOpaque() || pid->isOpaque())return false;
 auto &layout=module.getDataLayout();
 if(layout.getTypeAllocSize(dentry)!=192 || layout.getTypeAllocSize(proc)!=576 ||
    layout.getTypeAllocSize(pid)!=128 || dentry->getNumElements()<=5 || proc->getNumElements()!=9 ||
    pid->getNumElements()<=4 || layout.getStructLayout(dentry)->getElementOffset(5)!=48 ||
    layout.getStructLayout(proc)->getElementOffset(8)!=72 || layout.getStructLayout(pid)->getElementOffset(4)!=48 ||
    !proc->getElementType(0)->isPointerTy() || layout.getTypeAllocSize(proc->getElementType(8))!=504)return false;
 auto *body=ownedForwarder(function);if(!body)body=&function;
 for(auto &block:*body)for(auto &instruction:block){
  if(auto *load=dyn_cast<LoadInst>(&instruction)){if(load->isAtomic() || load->isVolatile())return false;continue;}
  if(auto *call=dyn_cast<CallBase>(&instruction)){if(!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic())return false;continue;}
  if(instruction.mayReadOrWriteMemory())return false;
 }
 return true;
}
static std::map<unsigned,llvm::Value *> procDentryObjects(llvm::Module &module,const std::string &name) {
 using namespace llvm;std::map<unsigned,Value *> objects;
 for(unsigned index=0;index<8;++index){
  Type *type=index<2?static_cast<Type *>(StructType::getTypeByName(module.getContext(),"struct.dentry")):
      index<4?static_cast<Type *>(StructType::getTypeByName(module.getContext(),"struct.proc_inode")):
      index<6?static_cast<Type *>(StructType::getTypeByName(module.getContext(),"struct.pid")):
      static_cast<Type *>(ArrayType::get(Type::getInt8Ty(module.getContext()),16));
  auto *object=new GlobalVariable(module,type,false,GlobalValue::InternalLinkage,
      ConstantAggregateZero::get(type),"wk_owned_proc_dentry_"+std::to_string(index)+"_"+name);
  object->setAlignment(Align(64));objects[index]=object;
 }
 return objects;
}
static std::vector<llvm::Value *> procDentryArguments(llvm::IRBuilder<> &builder,
    llvm::Module &module,std::map<unsigned,llvm::Value *> &objects,llvm::Value *seed) {
 using namespace llvm;auto &context=module.getContext();
 auto *dentry=StructType::getTypeByName(context,"struct.dentry");
 auto *proc=StructType::getTypeByName(context,"struct.proc_inode");
 auto *pid=StructType::getTypeByName(context,"struct.pid");
 for(unsigned index=0;index<2;++index){
  builder.CreateStore(builder.CreateStructGEP(proc,objects[2+index],8),builder.CreateStructGEP(dentry,objects[index],5));
  builder.CreateStore(objects[4+index],builder.CreateStructGEP(proc,objects[2+index],0));
  auto *first=builder.CreateInBoundsGEP(pid,objects[4+index],{builder.getInt32(0),builder.getInt32(4),builder.getInt32(0),builder.getInt32(0)});
  auto *empty=builder.CreateICmpEQ(builder.CreateAnd(seed,builder.getInt32(index?4:1)),builder.getInt32(0));
  // Non-null task-list identities are never dereferenced by this predicate.
  builder.CreateStore(builder.CreateSelect(empty,ConstantPointerNull::get(builder.getPtrTy()),objects[6+index]),first);
 }
 return {builder.CreateSelect(builder.CreateICmpEQ(builder.CreateAnd(seed,builder.getInt32(2)),builder.getInt32(0)),objects[0],objects[1])};
}
