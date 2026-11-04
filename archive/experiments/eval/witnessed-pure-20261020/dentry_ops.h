// SPDX-License-Identifier: GPL-2.0-only
// Complete, immutable empty operations table; callback-bearing cases excluded.
static bool dentryOpsSignature(const llvm::Function &f) {
 auto *type=llvm::StructType::getTypeByName(f.getContext(),"struct.dentry_operations");
 return f.getName()=="d_op_flags" && type && !type->isOpaque() && !f.isVarArg() &&
  f.arg_size()==1 && f.getReturnType()->isIntegerTy(32) &&
  f.getFunctionType()->getParamType(0)->isPointerTy();
}
static std::vector<llvm::Value *> dentryOpsArguments(llvm::IRBuilder<> &b,
 llvm::Value *object,llvm::Value *seed) {
 auto *none=llvm::ConstantPointerNull::get(b.getPtrTy());
 return {b.CreateSelect(b.CreateICmpEQ(b.CreateAnd(seed,b.getInt32(1)),b.getInt32(0)),none,object)};
}
