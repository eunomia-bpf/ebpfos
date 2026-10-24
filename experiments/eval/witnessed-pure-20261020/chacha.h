// SPDX-License-Identifier: GPL-2.0-only
// Measurement-owned state; the original ChaCha instructions stay unchanged.
static bool chachaSignature(const llvm::Function &f) {
 return f.getName()=="chacha_permute" && !f.isVarArg() && f.arg_size()==2 &&
  f.getReturnType()->isVoidTy() && f.getFunctionType()->getParamType(0)->isPointerTy() &&
  f.getFunctionType()->getParamType(1)->isIntegerTy(32);
}
static std::vector<llvm::Value *> chachaArguments(llvm::IRBuilder<> &b,
 llvm::Value *state,llvm::Value *seed) {
 for(unsigned i=0;i<16;++i) {
  auto *word=b.CreateXor(seed,b.getInt32(0x9e3779b9U*(i+1)));
  b.CreateStore(word,b.CreateGEP(b.getInt32Ty(),state,b.getInt32(i)));
 }
 auto *choice=b.CreateAnd(seed,b.getInt32(3));llvm::Value *rounds=b.getInt32(0);
 const unsigned counts[]={0,8,12,20};
 for(unsigned i=1;i<4;++i)rounds=b.CreateSelect(b.CreateICmpEQ(choice,b.getInt32(i)),b.getInt32(counts[i]),rounds);
 return {state,rounds};
}
static llvm::Value *chachaObserved(llvm::IRBuilder<> &b,llvm::Value *state) {
 llvm::Value *hash=b.getInt64(0);
 for(unsigned i=0;i<16;++i) {
  auto *word=b.CreateLoad(b.getInt32Ty(),b.CreateGEP(b.getInt32Ty(),state,b.getInt32(i)));
  hash=b.CreateXor(b.CreateMul(hash,b.getInt64(1099511628211ULL)),b.CreateZExt(word,b.getInt64Ty()));
 }
 return hash;
}
