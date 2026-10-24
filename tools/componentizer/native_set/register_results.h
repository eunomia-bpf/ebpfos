// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Bind an existing assembler-register call to a declared C-callable boundary.
// The original Linux macro performs the RAX/RDX call; no instruction is lifted.
#include "declarations.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/ADT/SmallPtrSet.h"
#include <functional>
namespace ebpfos::native_set {
// The register macro exposes a C int through a tied pointer constraint.
// Accept only observations of those defined low 32 bits, including SSA joins.
inline bool status32Consumers(llvm::Value &status,std::vector<unsigned> initialPath={}) {
 using namespace llvm;
 SmallPtrSet<Value *,16> visited;
 std::function<bool(Value *)> integerUses=[&](Value *value) {
  if (!visited.insert(value).second) return true;
  for (User *use:value->users()) {
   if (isa<DbgInfoIntrinsic>(use)) continue;
   if (auto *truncate=dyn_cast<TruncInst>(use);truncate &&
       truncate->getType()->getIntegerBitWidth()<=32) continue;
   if (auto *mask=dyn_cast<BinaryOperator>(use);mask && mask->getOpcode()==Instruction::And) {
    auto *constant=dyn_cast<ConstantInt>(mask->getOperand(0));
    if (!constant) constant=dyn_cast<ConstantInt>(mask->getOperand(1));
    if (constant && constant->getValue().getActiveBits()<=32) continue;
   }
   // LLVM also represents (long)(int)status as shl 32 / ashr 32.
   // The left shift already discards every undefined upper status bit;
   // later consumers can only observe the retained low bits. Overflow
   // flags would instead observe those discarded bits through poison.
   if (auto *shift=dyn_cast<BinaryOperator>(use);shift &&
       shift->getOpcode()==Instruction::Shl && shift->getOperand(0)==value &&
       !shift->hasNoUnsignedWrap() && !shift->hasNoSignedWrap()) {
    auto *amount=dyn_cast<ConstantInt>(shift->getOperand(1));
    unsigned bits=shift->getType()->getIntegerBitWidth();
    if (amount && amount->getValue().ult(bits) &&
        bits-amount->getZExtValue()<=32) continue;
   }
   if ((isa<PHINode>(use) || isa<SelectInst>(use) || isa<FreezeInst>(use)) &&
       integerUses(cast<Value>(use))) continue;
   return false;
  }
  return true;
 };
 // Clang can reassemble a projected status and stack result, then transport
 // that aggregate through SSA joins. Track the exact status leaf; a whole
 // aggregate escape still observes its undefined upper bits and refuses.
 using Path=std::vector<unsigned>;
 std::map<Value *,std::set<Path>> transported;
 auto prefix=[](const Path &a,const Path &b) {
  return a.size()<=b.size() && std::equal(a.begin(),a.end(),b.begin());
 };
 std::function<bool(Value *,Path)> uses=[&](Value *value,Path path) {
  if (!transported[value].insert(path).second)return true;
  for (User *use:value->users()) {
   if (isa<DbgInfoIntrinsic>(use))continue;
   if (auto *insert=dyn_cast<InsertValueInst>(use)) {
    Path indices(insert->idx_begin(),insert->idx_end());
    if (insert->getInsertedValueOperand()==value) {
     indices.insert(indices.end(),path.begin(),path.end());
     if (!uses(insert,std::move(indices)))return false;
    } else if (!prefix(indices,path) && !uses(insert,path))return false;
    continue;
   }
   if (auto *extract=dyn_cast<ExtractValueInst>(use)) {
    Path indices(extract->idx_begin(),extract->idx_end());
    if (prefix(indices,path)) {
     if (!uses(extract,Path(path.begin()+indices.size(),path.end())))return false;
    } else if (prefix(path,indices))return false;
    continue;
   }
   if (isa<PHINode>(use) || isa<FreezeInst>(use) ||
       (isa<SelectInst>(use) && cast<SelectInst>(use)->getCondition()!=value)) {
    if (!uses(cast<Value>(use),path))return false;
    continue;
   }
   if (!path.empty())return false;
   if (auto *compare=dyn_cast<ICmpInst>(use);compare && compare->isEquality() &&
       (isa<ConstantPointerNull>(compare->getOperand(0)) ||
        isa<ConstantPointerNull>(compare->getOperand(1))))continue;
   auto *integer=dyn_cast<PtrToIntInst>(use);
   if (!integer || (integer->getType()->getIntegerBitWidth()>32 && !integerUses(integer)))return false;
  }
  return true;
 };
 return uses(&status,std::move(initialPath));
}
inline bool registerStatus32(llvm::CallInst &call) {
 // A raw macro result can pass through tuple PHIs/selects before extraction.
 // Track just its status field through the same checked SSA transport used
 // for projected calls. The stack field keeps its independent identity proof.
 return status32Consumers(call,{0});
}
inline unsigned bindUserReadResults(llvm::Module &module,const List &list) {
 using namespace llvm;
 SmallVector<CallInst *,16> calls;
 for (Function &caller:module) for (Instruction &i:instructions(caller))
  if (auto *call=dyn_cast<CallInst>(&i)) calls.push_back(call);
 unsigned count=0;
 for (auto *call:calls) {
  auto *source=call->getCalledFunction();
  if (!source || !source->hasFnAttribute("ebpfos.asm.register-abi") ||
      !source->hasFnAttribute("ebpfos.asm.stack-identity") ||
      source->isVarArg() || call->isMustTailCall() || call->getNumOperandBundles() ||
      call->arg_size()!=1 || !call->getArgOperand(0)->getType()->isPointerTy() ||
      call->getArgOperand(0)->getType()->getPointerAddressSpace()!=0) continue;
  StringRef name=source->getName();
  if (name.consume_front("__ebpfos_asm_role_")) {
   // The existing source-domain specializer's one-user-address key.
   if (!name.consume_back("_u_")) continue;
  }
  if (!name.consume_front("__get_user_")) continue;
  unsigned width=0;
  if (name.getAsInteger(10,width) || (width!=1 && width!=2 && width!=4 && width!=8)) continue;
  auto *tuple=dyn_cast<StructType>(call->getType());
  if (!tuple || tuple->isPacked() || tuple->getNumElements()!=2 ||
      !tuple->getElementType(0)->isPointerTy() ||
      tuple->getElementType(0)->getPointerAddressSpace()!=0 ||
      !tuple->getElementType(1)->isIntegerTy(width*8)) continue;
  if (!registerStatus32(*call)) continue;
  std::string native="ebpfos_native_get_user_"+std::to_string(width);
  auto entry=list.sources.find(native);
  if (entry==list.sources.end() || entry->second!=native) continue;
  auto &context=module.getContext();auto *pointer=PointerType::get(context,0);
  auto *signature=FunctionType::get(Type::getInt32Ty(context),{pointer,pointer},false);
  auto *target=module.getFunction(native);
  if (target && (target->getFunctionType()!=signature || !target->isDeclaration()))
   report_fatal_error(Twine("native user-read boundary has an incompatible ABI: ")+native);
  if (!target) target=Function::Create(signature,GlobalValue::ExternalLinkage,native,module);
  IRBuilder<> allocation(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
  auto *value=allocation.CreateAlloca(tuple->getElementType(1),nullptr,"user.read.value");
  value->setAlignment(Align(width));
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto *status=builder.CreateCall(target,{call->getArgOperand(0),value},"user.read.status");
  auto *loaded=builder.CreateLoad(tuple->getElementType(1),value,"user.read.result");
  // The source asm projects EAX through its tied pointer operand. Only its
  // low 32 status bits are defined by the original C output constraint.
  auto *address=builder.CreateIntToPtr(builder.CreateZExt(status,Type::getInt64Ty(context)),tuple->getElementType(0));
  Value *result=builder.CreateInsertValue(PoisonValue::get(tuple),address,0);
  result=builder.CreateInsertValue(result,loaded,1);
  call->replaceAllUsesWith(result);call->eraseFromParent();++count;
 }
 return count;
}
} // namespace ebpfos::native_set
