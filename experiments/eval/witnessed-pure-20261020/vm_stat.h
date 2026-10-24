// SPDX-License-Identifier: GPL-2.0-only
// A complete private mm layout; only its four accounting fields are exercised.
#pragma once
static const unsigned vmStatFields[]={24,27,28,29};
static bool vmStatSignature(llvm::Function &function) {
 using namespace llvm;
 auto *type=StructType::getTypeByName(function.getContext(),"struct.anon.9");
 if(function.getName()!="vm_stat_account" || function.arg_size()!=3 ||
    !function.getReturnType()->isVoidTy() || !function.getArg(0)->getType()->isPointerTy() ||
    !function.getArg(1)->getType()->isIntegerTy(64) || !function.getArg(2)->getType()->isIntegerTy(64) ||
    !type || type->isOpaque() || type->getNumElements()<=29)return false;
 auto *layout=function.getParent()->getDataLayout().getStructLayout(type);
 if(layout->getSizeInBytes()!=1216)return false;
 const unsigned offsets[]={296,320,328,336};
 for(unsigned i=0;i<4;++i)if(layout->getElementOffset(vmStatFields[i])!=offsets[i] || !type->getElementType(vmStatFields[i])->isIntegerTy(64))return false;
 auto *body=ownedForwarder(function);if(!body)body=&function;
 for(auto &block:*body)for(auto &instruction:block) {
  llvm::Value *pointer=nullptr;bool atomic=false;
  if(auto *load=dyn_cast<LoadInst>(&instruction)){pointer=load->getPointerOperand();atomic=load->isAtomic();}
  else if(auto *store=dyn_cast<StoreInst>(&instruction)){pointer=store->getPointerOperand();atomic=store->isAtomic();}
  if(pointer){
   auto *gep=dyn_cast<GetElementPtrInst>(pointer);
   if(atomic || !gep || gep->getSourceElementType()!=type || gep->getPointerOperand()!=body->getArg(0) || gep->getNumIndices()!=2)return false;
   auto *zero=dyn_cast<ConstantInt>(gep->getOperand(1)),*field=dyn_cast<ConstantInt>(gep->getOperand(2));
   if(!zero || !zero->isZero() || !field)return false;
   bool known=false;for(unsigned index:vmStatFields)known|=field->getZExtValue()==index;
   if(!known)return false;continue;
  }
  if(auto *call=dyn_cast<CallBase>(&instruction)){if(!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic())return false;continue;}
  if(instruction.mayReadOrWriteMemory())return false;
 }
 return true;
}
static std::vector<llvm::Value *> vmStatArguments(llvm::IRBuilder<> &builder,
    llvm::Module &module,llvm::Value *object,llvm::Value *seed) {
 using namespace llvm;
 auto *type=StructType::getTypeByName(module.getContext(),"struct.anon.9");
 const unsigned shifts[]={0,18,8,3},masks[]={65535,1023,1023,255},bases[]={1048576,8192,4096,2048};
 for(unsigned i=0;i<4;++i){auto *value=builder.CreateZExt(builder.CreateAnd(builder.CreateLShr(seed,shifts[i]),builder.getInt32(masks[i])),builder.getInt64Ty());builder.CreateStore(builder.CreateAdd(value,builder.getInt64(bases[i])),builder.CreateStructGEP(type,object,vmStatFields[i]));}
 const uint64_t flags[]={0,1,2,3,4,5,6,7,8,9,10,11,12,13,259,263};
 auto *choice=builder.CreateAnd(seed,builder.getInt32(15));Value *flag=builder.getInt64(flags[0]);
 for(unsigned i=1;i<16;++i)flag=builder.CreateSelect(builder.CreateICmpEQ(choice,builder.getInt32(i)),builder.getInt64(flags[i]),flag);
 const int64_t pages[]={-256,-1,0,1,2,16,64,256};
 auto *pageChoice=builder.CreateAnd(builder.CreateLShr(seed,4),builder.getInt32(7));Value *delta=builder.getInt64(pages[0]);
 for(unsigned i=1;i<8;++i)delta=builder.CreateSelect(builder.CreateICmpEQ(pageChoice,builder.getInt32(i)),builder.getInt64(pages[i]),delta);
 return {object,flag,delta};
}
