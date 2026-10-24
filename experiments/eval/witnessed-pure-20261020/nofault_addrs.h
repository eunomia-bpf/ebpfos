// SPDX-License-Identifier: GPL-2.0-only
// Address values are never dereferenced; the original boot CPU initializer stays zero.
#pragma once
static bool nofaultSignature(llvm::Function &function) {
 using namespace llvm;auto &module=*function.getParent();auto *cpu=module.getGlobalVariable("boot_cpu_data",true);
 if(function.getName()!="copy_from_kernel_nofault_allowed" || function.arg_size()!=2 || !function.getReturnType()->isIntegerTy(1) ||
    !function.getArg(0)->getType()->isPointerTy() || !function.getArg(1)->getType()->isIntegerTy(64) ||
    !cpu || !cpu->hasInitializer() || !cpu->getInitializer()->isNullValue())return false;
 for(auto *user:function.getArg(0)->users())if(!isa<PtrToIntInst>(user)&&!isa<DbgInfoIntrinsic>(user))return false;
 for(auto &block:function)for(auto &instruction:block){
  if(isa<LoadInst>(instruction))continue;
  if(auto *call=dyn_cast<CallBase>(&instruction)){
   if(call->getCalledFunction()&&call->getCalledFunction()->isIntrinsic())continue;
   auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());
   if(assembly && assembly->getConstraintString()=="=r,i,i,i,~{dirflag},~{fpsr},~{flags}" && assembly->getAsmString().find("movq $2,$0")!=std::string::npos)continue;
   return false;
  }
  if(instruction.mayReadOrWriteMemory())return false;
 }
 return true;
}
static std::vector<llvm::Value *> nofaultArguments(llvm::IRBuilder<> &b,llvm::Module &module,llvm::Value *seed) {
 using namespace llvm;const uint64_t addresses[]={0,1,0x1000,0x7fffffffefffULL,0x7ffffffff000ULL,0x7fffffffffffULL,0x800000000000ULL,0x800000000001ULL,
  0xffffffffffffULL,0x1000000000000ULL,0xffffffffffefffULL,0xfffffffffff000ULL,0xffffffffffffffULL,0x100000000000000ULL,0x100000000000001ULL,0x7fffffffffffffffULL,
  0x8000000000000000ULL,0xfeffffffffffffffULL,0xff00000000000000ULL,0xff7fffffffffffffULL,0xff80000000000000ULL,0xffff000000000000ULL,0xffff7fffffffffffULL,0xffff800000000000ULL,
  0xffffffffff5fffffULL,0xffffffffff600000ULL,0xffffffffff600001ULL,0xffffffffff600fffULL,0xffffffffff601000ULL,0xffffffffffffffffULL,0xffffffff80000000ULL,0xffffffff00000000ULL};
 auto *table=module.getGlobalVariable("wk_nofault_addresses",true);
 if(!table){auto *data=ConstantDataArray::get(module.getContext(),ArrayRef<uint64_t>(addresses));table=new GlobalVariable(module,data->getType(),true,GlobalValue::InternalLinkage,data,"wk_nofault_addresses");table->setAlignment(Align(8));}
 auto *index=b.CreateAnd(seed,b.getInt32(31));auto *address=b.CreateLoad(b.getInt64Ty(),b.CreateInBoundsGEP(table->getValueType(),table,{b.getInt32(0),index}));
 return {b.CreateIntToPtr(address,b.getPtrTy()),b.CreateZExt(b.CreateAnd(b.CreateLShr(seed,5),b.getInt32(31)),b.getInt64Ty())};
}
