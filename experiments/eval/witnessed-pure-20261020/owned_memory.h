// SPDX-License-Identifier: GPL-2.0-only
// Bounded, owned read-only test inputs. This does not change Linux bodies.
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InlineAsm.h"
#include <map>
#include <algorithm>
#include <set>
static bool tnumRegisterAssembly(llvm::CallBase &call) {
 auto *assembly=llvm::dyn_cast<llvm::InlineAsm>(call.getCalledOperand());
 // This fixture executes the existing scalar BSR lowering and native BSR.
 // Other assembly still needs its own memory/CPU execution recipe.
 return assembly && !assembly->hasSideEffects() && call.doesNotAccessMemory() &&
  assembly->getAsmString()=="bsrq $1,${0:q}" &&
  assembly->getConstraintString()=="=r,r,0,~{dirflag},~{fpsr},~{flags}";
}
static bool pureFixtureBody(llvm::Function &function) {
 if(function.doesNotAccessMemory())return true;
 // Missing LLVM effect attributes do not imply actual effects. Inspect the
 // selected body without adding attributes or changing its instructions.
 for(auto &block:function)for(auto &instruction:block) {
  if(llvm::isa<llvm::DbgInfoIntrinsic>(instruction))continue;
  if(instruction.mayReadOrWriteMemory() || llvm::isa<llvm::CallBase>(instruction))return false;
 }
 return true;
}
struct OwnedInput { unsigned bytes=0, alignment=1; bool writable=false; std::set<unsigned> readBytes, writtenBytes; };
static llvm::Function *ownedForwarder(llvm::Function &function) {
 using namespace llvm;if(function.size()!=1)return nullptr;CallInst *call=nullptr;ReturnInst *returned=nullptr;
 for(auto &instruction:function.front()) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(auto *candidate=dyn_cast<CallInst>(&instruction)){if(call)return nullptr;call=candidate;}
  else if(auto *candidate=dyn_cast<ReturnInst>(&instruction)){if(returned)return nullptr;returned=candidate;}
  else return nullptr;
 }
 if(!call || !returned || !call->getCalledFunction() || call->getCalledFunction()->isDeclaration() || call->getFunctionType()!=function.getFunctionType())return nullptr;
 for(unsigned index=0;index<function.arg_size();++index)if(call->getArgOperand(index)!=function.getArg(index))return nullptr;
 if(function.getReturnType()->isVoidTy()){if(returned->getReturnValue())return nullptr;}
 else if(returned->getReturnValue()!=call)return nullptr;
 return call->getCalledFunction();
}
static std::string ownedInputs(llvm::Function &function,std::map<unsigned,OwnedInput> &inputs,bool writes=false,std::set<llvm::Function *> *visited=nullptr,bool sparse=false,bool tables=false,bool volatileReads=false,bool mapInputs=false,bool sparseWrites=false) {
 using namespace llvm;
 std::set<Function *> localVisited;if(!visited)visited=&localVisited;
 if(!visited->insert(&function).second)return "needs recursive-call input protocol";
 if(function.doesNotAccessMemory())return "pure body; measured by separate pure protocol";
 if(writes && ownedForwarder(function)) {
  auto reason=ownedInputs(*ownedForwarder(function),inputs,true,visited,sparseWrites?sparse:false,tables,volatileReads,mapInputs,sparseWrites);if(!reason.empty())return reason;
 }else for(auto &block:function)for(auto &instruction:block) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(sparseWrites)if(auto *intrinsic=dyn_cast<IntrinsicInst>(&instruction)) {
   auto id=intrinsic->getIntrinsicID();
   if(id==Intrinsic::umin || id==Intrinsic::umax || id==Intrinsic::smin || id==Intrinsic::smax)continue;
  }
  if(writes && (isa<StoreInst>(instruction) || isa<MemSetInst>(instruction))) {
   Value *pointer=nullptr;uint64_t bytes=0;unsigned alignment=1;
   if(auto *store=dyn_cast<StoreInst>(&instruction)) {
    if(store->isVolatile() || store->isAtomic() || !store->getValueOperand()->getType()->isIntegerTy() || store->getValueOperand()->getType()->getIntegerBitWidth()>64)return "needs volatile or atomic or pointer-bearing output protocol";
    pointer=store->getPointerOperand();bytes=function.getParent()->getDataLayout().getTypeStoreSize(store->getValueOperand()->getType()).getFixedValue();alignment=store->getAlign().value();
   }else {
    auto *set=cast<MemSetInst>(&instruction);auto *length=dyn_cast<ConstantInt>(set->getLength());
    if(set->isVolatile() || !length || length->getValue().getActiveBits()>64)return "needs dynamic or volatile output protocol";
    pointer=set->getDest();bytes=length->getZExtValue();alignment=set->getDestAlign().valueOrOne().value();
   }
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(pointer,offset,function.getParent()->getDataLayout());auto *argument=dyn_cast<Argument>(base);
   if(!argument || argument->getType()->getPointerAddressSpace()!=0 || offset<0 || offset%alignment || bytes>128 || uint64_t(offset)>128-bytes)return "needs dynamic or global or larger output protocol";
   auto &input=inputs[argument->getArgNo()];input.bytes=std::max(input.bytes,unsigned(offset+bytes));input.alignment=std::max(input.alignment,alignment);input.writable=true;
   for(unsigned byte=offset;byte<unsigned(offset)+bytes;++byte)input.writtenBytes.insert(byte);
  }else if(auto *load=dyn_cast<LoadInst>(&instruction)) {
   if((load->isVolatile() && !volatileReads) || load->isAtomic() || load->getMetadata(LLVMContext::MD_range) || !load->getType()->isIntegerTy() || load->getType()->getIntegerBitWidth()>64)return "needs volatile or atomic or pointer-bearing input protocol";
   if(mapInputs)if(auto *global=dyn_cast<GlobalVariable>(getUnderlyingObject(load->getPointerOperand())))if(global->hasInitializer() && isa<ConstantInt>(global->getInitializer()) && global->getValueType()==load->getType() && load->getPointerOperand()->stripPointerCasts()==global)continue;
   // Immutable scalar tables belong to the original source object, not to
   // the mutable input recipe. Keep their instructions and initializers.
   if(tables)if(auto *global=dyn_cast<GlobalVariable>(getUnderlyingObject(load->getPointerOperand()))) {
    auto *array=dyn_cast<ArrayType>(global->getValueType());
    if(global->isConstant() && global->hasInitializer() && array && array->getElementType()->isIntegerTy() && function.getParent()->getDataLayout().getTypeAllocSize(array).getFixedValue()<=4096)continue;
   }
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,function.getParent()->getDataLayout());
   auto *argument=dyn_cast<Argument>(base);
   auto bytes=function.getParent()->getDataLayout().getTypeStoreSize(load->getType()).getFixedValue();
   if(!argument || argument->getType()->getPointerAddressSpace()!=0 || offset<0 || offset%load->getAlign().value()!=0 || uint64_t(offset)+bytes>(mapInputs?16384:sparse?448:128))return "needs dynamic or global or larger input protocol";
   auto &input=inputs[argument->getArgNo()];input.bytes=std::max(input.bytes,unsigned(offset+bytes));input.alignment=std::max(input.alignment,unsigned(load->getAlign().value()));
   for(unsigned byte=offset;byte<unsigned(offset)+bytes;++byte)input.readBytes.insert(byte);
  }else if(instruction.mayReadOrWriteMemory() || isa<CallBase>(instruction))return "needs effects or calls or execution-context protocol";
 }
 if(inputs.empty())return "no bounded read-only input found";
 if(writes && std::none_of(inputs.begin(),inputs.end(),[](const auto &item){return item.second.writable;}))return "no bounded writable input found";
 if(sparseWrites && function.getName()=="bprm_stack_limits") {
  auto *type=StructType::getTypeByName(function.getContext(),"struct.linux_binprm");
  if(!type || type->isOpaque())return "missing linux_binprm input layout";
  inputs[0].bytes=std::max(inputs[0].bytes,unsigned(function.getParent()->getDataLayout().getTypeAllocSize(type).getFixedValue()));
 }
 for(auto &argument:function.args())if(argument.getType()->isPointerTy()) {
  if(sparse && (argument.hasNoAliasAttr() || argument.hasAttribute(Attribute::ByVal) || argument.hasAttribute(Attribute::StructRet) || argument.hasAttribute(Attribute::InAlloca) || argument.hasAttribute(Attribute::ByRef) || argument.hasAttribute(Attribute::Preallocated)))return "shared read-only inputs require ordinary aliasable pointer arguments";
  auto required=argument.getDereferenceableBytes();
  if(inputs.count(argument.getArgNo()))required=std::max(required,argument.getDereferenceableOrNullBytes());
  if(required>(mapInputs?16384:sparse?448:128))return "pointer argument requires larger allocation";
  if(required || argument.hasNonNullAttr() || inputs.count(argument.getArgNo())) {
   auto &input=inputs[argument.getArgNo()];input.bytes=std::max(input.bytes,std::max(1U,unsigned(required)));
   if(auto alignment=argument.getParamAlign())input.alignment=std::max(input.alignment,unsigned(alignment->value()));
  }
 }
 unsigned total=0;for(auto &input:inputs)total=sparse?std::max(total,input.second.bytes):total+input.second.bytes;
 if(total>(mapInputs?16384:sparse?448:256))return "owned input exceeds fixture stack allowance";
 return "";
}
