// SPDX-License-Identifier: GPL-2.0-only
// A complete private32-byte allocator metadata record; no live allocator.
static bool pcpu_blockSignature(const llvm::Function &f) {
 return f.getName()=="pcpu_block_update" && !f.isVarArg() && f.arg_size()==3 &&
 f.getReturnType()->isVoidTy() && f.getFunctionType()->getParamType(0)->isPointerTy() &&
 f.getFunctionType()->getParamType(1)->isIntegerTy(32) && f.getFunctionType()->getParamType(2)->isIntegerTy(32);
}
static bool pcpu_blockAssembly(const llvm::CallBase &call) {
 auto *a=llvm::dyn_cast<llvm::InlineAsm>(call.getCalledOperand());
 return a && !a->hasSideEffects() && call.doesNotAccessMemory() &&
 a->getAsmString()=="tzcnt $1,$0" && a->getConstraintString()=="=r,r,~{dirflag},~{fpsr},~{flags}";
}
static std::vector<llvm::Value *> pcpu_blockArguments(llvm::IRBuilder<> &b,llvm::Value *state,llvm::Value *seed) {
 const unsigned record[]={32,64,64,256,0,0,64,1024};
 for(unsigned i=0;i<8;++i)b.CreateStore(b.getInt32(record[i]),b.CreateGEP(b.getInt32Ty(),state,b.getInt32(i)));
 const unsigned starts[]={0,128,512,384,960,128,128,0};
 const unsigned ends[]={32,192,576,512,1024,144,160,1024};
 auto *choice=b.CreateAnd(seed,b.getInt32(7));llvm::Value *start=b.getInt32(starts[0]),*end=b.getInt32(ends[0]);
 for(unsigned i=1;i<8;++i){auto *same=b.CreateICmpEQ(choice,b.getInt32(i));start=b.CreateSelect(same,b.getInt32(starts[i]),start);end=b.CreateSelect(same,b.getInt32(ends[i]),end);}
 return {state,start,end};
}
static llvm::Value *pcpu_blockObserved(llvm::IRBuilder<> &b,llvm::Value *state) {
 llvm::Value *hash=b.getInt64(0);
 for(unsigned i=0;i<8;++i){auto *word=b.CreateLoad(b.getInt32Ty(),b.CreateGEP(b.getInt32Ty(),state,b.getInt32(i)));hash=b.CreateXor(b.CreateMul(hash,b.getInt64(1099511628211ULL)),b.CreateZExt(word,b.getInt64Ty()));}
 return hash;
}
