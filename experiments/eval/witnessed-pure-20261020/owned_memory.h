// SPDX-License-Identifier: GPL-2.0-only
// Bounded, owned read-only test inputs. This does not change Linux bodies.
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IntrinsicInst.h"
#include <map>
struct OwnedInput { unsigned bytes=0, alignment=1; };
static std::string ownedInputs(llvm::Function &function,std::map<unsigned,OwnedInput> &inputs) {
 using namespace llvm;
 if(function.doesNotAccessMemory())return "pure body; measured by separate pure protocol";
 for(auto &block:function)for(auto &instruction:block) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(auto *load=dyn_cast<LoadInst>(&instruction)) {
   if(load->isVolatile() || load->isAtomic() || load->getMetadata(LLVMContext::MD_range) || !load->getType()->isIntegerTy() || load->getType()->getIntegerBitWidth()>64)return "needs volatile or atomic or pointer-bearing input protocol";
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,function.getParent()->getDataLayout());
   auto *argument=dyn_cast<Argument>(base);
   auto bytes=function.getParent()->getDataLayout().getTypeStoreSize(load->getType()).getFixedValue();
   if(!argument || argument->getType()->getPointerAddressSpace()!=0 || offset<0 || offset%load->getAlign().value()!=0 || uint64_t(offset)+bytes>128)return "needs dynamic or global or larger input protocol";
   auto &input=inputs[argument->getArgNo()];input.bytes=std::max(input.bytes,unsigned(offset+bytes));input.alignment=std::max(input.alignment,unsigned(load->getAlign().value()));
  }else if(instruction.mayReadOrWriteMemory() || isa<CallBase>(instruction))return "needs effects or calls or execution-context protocol";
 }
 if(inputs.empty())return "no bounded read-only input found";
 for(auto &argument:function.args())if(argument.getType()->isPointerTy()) {
  auto required=argument.getDereferenceableBytes();
  if(inputs.count(argument.getArgNo()))required=std::max(required,argument.getDereferenceableOrNullBytes());
  if(required>128)return "pointer argument requires larger allocation";
  if(required || argument.hasNonNullAttr() || inputs.count(argument.getArgNo())) {
   auto &input=inputs[argument.getArgNo()];input.bytes=std::max(input.bytes,std::max(1U,unsigned(required)));
   if(auto alignment=argument.getParamAlign())input.alignment=std::max(input.alignment,unsigned(alignment->value()));
  }
 }
 unsigned total=0;for(auto &input:inputs)total+=input.second.bytes;
 if(total>256)return "owned input exceeds fixture stack allowance";
 return "";
}
