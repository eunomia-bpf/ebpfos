// SPDX-License-Identifier: GPL-2.0-only
// Private, complete inode objects with empty operation tables; no callback tokens.
#pragma once
static bool inodeFlagsSignature(llvm::Function &function) {
 using namespace llvm;
 auto *inode=StructType::getTypeByName(function.getContext(),"struct.inode");
 auto *ops=StructType::getTypeByName(function.getContext(),"struct.inode_operations");
 if(function.getName()!="d_flags_for_inode" || function.arg_size()!=1 ||
    !function.getReturnType()->isIntegerTy(32) || !function.getArg(0)->getType()->isPointerTy() ||
    !inode || inode->isOpaque() || inode->getNumElements()<=5 || !ops || ops->isOpaque() || ops->getNumElements()<2)return false;
 auto *layout=function.getParent()->getDataLayout().getStructLayout(inode);
 if(layout->getSizeInBytes()>2048 || function.getParent()->getDataLayout().getTypeAllocSize(ops).getFixedValue()>512)return false;
 if(layout->getElementOffset(0)!=0 || layout->getElementOffset(1)!=2 ||
    layout->getElementOffset(2)!=4 || layout->getElementOffset(5)!=16 ||
    !inode->getElementType(0)->isIntegerTy(16) || !inode->getElementType(1)->isIntegerTy(16) ||
    !inode->getElementType(2)->isIntegerTy(32) || !inode->getElementType(5)->isPointerTy())return false;
 auto *body=ownedForwarder(function);if(!body)body=&function;
 for(auto &block:*body)for(auto &instruction:block) {
  if(auto *load=dyn_cast<LoadInst>(&instruction)){if(load->isVolatile() || load->isAtomic())return false;continue;}
  if(auto *store=dyn_cast<StoreInst>(&instruction)) {
   auto *gep=dyn_cast<GetElementPtrInst>(store->getPointerOperand());
   if(store->isVolatile() || store->isAtomic() || !store->getValueOperand()->getType()->isIntegerTy(16) ||
      !gep || gep->getSourceElementType()!=inode || gep->getPointerOperand()!=body->getArg(0) ||
      gep->getNumIndices()!=2)return false;
   auto *zero=dyn_cast<ConstantInt>(gep->getOperand(1)),*field=dyn_cast<ConstantInt>(gep->getOperand(2));
   if(!zero || !zero->isZero() || !field || field->getZExtValue()!=1)return false;
   continue;
  }
  if(auto *call=dyn_cast<CallBase>(&instruction)){if(!call->getCalledFunction() || !call->getCalledFunction()->isIntrinsic())return false;continue;}
  if(instruction.mayReadOrWriteMemory())return false;
 }
 return true;
}
static std::vector<llvm::Value *> inodeFlagsArguments(llvm::IRBuilder<> &builder,
    llvm::Module &module,llvm::Value *inode,llvm::Value *ops,llvm::Value *seed) {
 using namespace llvm;
 auto *type=StructType::getTypeByName(module.getContext(),"struct.inode");
 const unsigned modes[]={0100000,0040000,0010000,0020000,0060000,0140000,0100644,0040755};
 auto *choice=builder.CreateAnd(seed,builder.getInt32(7));Value *mode=builder.getInt16(modes[0]);
 for(unsigned i=1;i<8;++i)mode=builder.CreateSelect(builder.CreateICmpEQ(choice,builder.getInt32(i)),builder.getInt16(modes[i]),mode);
 builder.CreateStore(mode,builder.CreateStructGEP(type,inode,0));
 // IOP_NOFOLLOW may already cache the absent get_link; IOP_LOOKUP stays clear.
 auto *flags=builder.CreateTrunc(builder.CreateAnd(builder.CreateLShr(seed,1),builder.getInt32(4)),builder.getInt16Ty());
 builder.CreateStore(flags,builder.CreateStructGEP(type,inode,1));
 builder.CreateStore(builder.CreateAnd(builder.CreateLShr(seed,3),builder.getInt32(2048)),builder.CreateStructGEP(type,inode,2));
 builder.CreateStore(ops,builder.CreateStructGEP(type,inode,5));
 return {inode};
}
