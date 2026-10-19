// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_entry_convention.h"
#include "scalar_result_layout.h"
#include "scalar_result_arguments.h"
#include "scalar_input_layout.h"
#include "scalar_shift_domain.h"
#include <llvm/ADT/STLFunctionalExtras.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Analysis/InstructionSimplify.h>
#include <llvm/IR/CFG.h>
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/Module.h>
#include <llvm/Support/KnownBits.h>
#include <set>
#include <map>
#include <string>

namespace ebpfos::native_set {
// LLVM's scalar byte permutation is total on defined integer inputs. This
// establishes no native memory or context effect; all argument-producing
// instructions still pass the ordinary audit below.
inline bool scalarBoundaryByteSwap(const llvm::Instruction &instruction) {
  const auto *call=llvm::dyn_cast<llvm::CallInst>(&instruction);
  const auto *callee=call?call->getCalledFunction():nullptr;
  return callee && callee->getIntrinsicID()==llvm::Intrinsic::bswap &&
      call->getCallingConv()==llvm::CallingConv::C &&
      !call->hasOperandBundles() && call->arg_size()==1 &&
      call->getFunctionType()==callee->getFunctionType() &&
      (call->getType()->isIntegerTy(16) || call->getType()->isIntegerTy(32) ||
       call->getType()->isIntegerTy(64)) &&
      call->getArgOperand(0)->getType()==call->getType() &&
      !call->mayHaveSideEffects();
}
inline bool scalarBoundaryUnusedPointer(llvm::Argument &argument) {
  return argument.getType()->isPointerTy() && !argument.getType()->getPointerAddressSpace() &&
      llvm::all_of(argument.users(),[](llvm::User *user){return llvm::isa<llvm::DbgInfoIntrinsic>(user);});
}
// A missing declaration is recoverable without guessing an ambient context
// only for a finite integer computation over checked scalar input domains.
// Inferred shift bounds are published as ordinary kfunc argument contracts;
// they are requirements on callers, never facts granted to an unchecked call.
// Normal kfunc checks retain each input's type, extent and lifetime. This does not bless
// memory(none) calls: inspect every instruction, poison-producing flag and
// source annotation, then let the ordinary ABI exporter and verifier check
// the actual interface. No source body is rewritten here.
inline std::string scalarBoundaryRefusal(llvm::Function &f, bool recordResult = false,
    llvm::function_ref<bool(llvm::Type *,llvm::DIType *)> sourceValue = {},
    const ScalarShiftBounds &shiftBounds = {}) {
  using namespace llvm;
  auto scalar=[](Type *t) { return t->isIntegerTy(1) || t->isIntegerTy(8) || t->isIntegerTy(16) || t->isIntegerTy(32) || t->isIntegerTy(64); };
  if(f.isDeclaration() || f.isVarArg() || f.hasFnAttribute(Attribute::NoReturn) || f.arg_size()>5 ||
     !(recordResult ? isa<StructType>(f.getReturnType()) && f.arg_size()<=4 : scalar(f.getReturnType())))
    return "not a scalar register interface";
  if(f.getSection().starts_with(".init") || f.getSection().starts_with(".exit") ||
     f.getSection().starts_with(".meminit") || f.getSection().starts_with(".memexit") ||
     f.getSection().starts_with(".discard"))return "source body has an expiring lifetime";
  auto *scope=f.getSubprogram();
  auto *signature=scope?scope->getType():nullptr;
  std::map<Argument *,uint64_t> inputs;
  if(signature && signature->getTypeArray().size()==f.arg_size()+1)
    for(auto &a:f.args())if(a.getType()->isPointerTy() && !a.getType()->getPointerAddressSpace())
      if(uint64_t bytes=scalarInputBytes(dyn_cast_or_null<DIType>(signature->getTypeArray()[a.getArgNo()+1])))
        inputs[&a]=bytes;
  auto attrs=[](AttributeSet set,bool unusedPointer=false,bool input=false) {
    for(Attribute a:set)
      if(a.isStringAttribute() || !(a.hasAttribute(Attribute::NoUndef) ||
          a.hasAttribute(Attribute::SExt) || a.hasAttribute(Attribute::ZExt) ||
          a.hasAttribute(Attribute::Returned) ||
          (unusedPointer && (a.hasAttribute(Attribute::NoCapture) ||
                             a.hasAttribute(Attribute::ReadNone))) ||
          (input && (a.hasAttribute(Attribute::NoCapture) ||
                     a.hasAttribute(Attribute::ReadOnly)))))return false;
    return true;
  };
  if(!attrs(f.getAttributes().getRetAttrs()))return "result contract needs a declaration";
  for(auto &a:f.args())
    if(!(scalar(a.getType()) || scalarBoundaryUnusedPointer(a) || inputs.count(&a)) ||
        !attrs(f.getAttributes().getParamAttrs(a.getArgNo()),scalarBoundaryUnusedPointer(a),inputs.count(&a)))
      return "argument contract needs a declaration";
  if(!scope || !scope->getAnnotations().empty())return "source context needs a declaration";
  bool splitArguments=false;
  if(recordResult && signature && signature->getTypeArray().size()!=f.arg_size()+1) {
    SmallVector<DILocalVariable *,4> variables(f.arg_size(),nullptr);
    SmallVector<DIType *,4> descriptions(f.arg_size(),nullptr);
    SmallVector<unsigned,4> origins(f.arg_size(),0);std::set<unsigned> split;
    splitArguments=scalarResultArgumentDescriptions(f,signature->getTypeArray(),
        variables,descriptions,origins,split) && !split.empty();
  }
  if(!signature || (signature->getTypeArray().size()!=f.arg_size()+1 && !splitArguments))
    return "source scalar prototype is incomplete";
  auto sourceScalar=[&](Type *physical,Metadata *metadata) {
    auto *type=dyn_cast_or_null<DIType>(metadata);
    if(!NativeEntryConvention::sourceRegister(physical,type) &&
        !(sourceValue && sourceValue(physical,type)))return false;
    std::set<DIType *> seen;
    while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
      if(!seen.insert(type).second || !derived->getAnnotations().empty())return false;
      type=derived->getBaseType();
    }
    auto *record=dyn_cast_or_null<DICompositeType>(type);
    return !record || record->getAnnotations().empty();
  };
  if(recordResult ? !scalarResultRecord(dyn_cast_or_null<DIType>(signature->getTypeArray()[0]),
          f.getReturnType(), f.getParent()->getDataLayout()) :
      !sourceScalar(f.getReturnType(),signature->getTypeArray()[0]))
    return "source result needs a declaration";
  for(auto &a:f.args())
    if(!splitArguments && !sourceScalar(a.getType(),signature->getTypeArray()[a.getArgNo()+1]))
      return "source argument needs a declaration";
  auto variable=[&](DILocalVariable *v) {
    // Source parameter names can carry stock kfunc contracts (__ign, __sz,
    // __nullable, ...). Inference cannot silently authorize those effects.
    // Generated __ign names are added only after the unused-formal proof.
    return v->getAnnotations().empty() &&
        !(v->getArg() && v->getScope()==scope && v->getName().contains("__"));
  };
  for(auto *node:scope->getRetainedNodes())
    if(auto *v=dyn_cast<DILocalVariable>(node);v && !variable(v))
      return "source argument needs a declaration";
  std::set<BasicBlock *> visiting,done;
  auto finite=[&](BasicBlock *b,auto &&self)->bool {
    if(visiting.count(b))return false;
    if(done.count(b))return true;
    visiting.insert(b);
    for(auto *next:successors(b))if(!self(next,self))return false;
    visiting.erase(b);done.insert(b);return true;
  };
  if(!finite(&f.getEntryBlock(),finite) || done.size()!=f.size())return "cyclic or unreachable control flow";
  const auto &dl=f.getParent()->getDataLayout();
  auto inputAccess=[&](Value *pointer,uint64_t bytes) {
    int64_t offset=0;
    auto *base=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(pointer,offset,dl));
    auto found=inputs.find(base);
    return found!=inputs.end() && offset>=0 && uint64_t(offset)<=found->second &&
        bytes<=found->second-uint64_t(offset);
  };
  SimplifyQuery query(dl);
  // An insertvalue may start from poison only when every escaping word is
  // overwritten. Prove each word through all PHI/select alternatives; never
  // turn a partial record into a defined native result.
  std::map<std::pair<Value *,unsigned>,bool> definedWords;
  std::set<std::pair<Value *,unsigned>> activeWords;
  auto wordDefined=[&](Value *value,unsigned word,auto &&self)->bool {
    auto key=std::make_pair(value,word);
    if(auto prior=definedWords.find(key);prior!=definedWords.end())return prior->second;
    if(!activeWords.insert(key).second)return false;
    bool defined=false;
    if(auto *insert=dyn_cast<InsertValueInst>(value)) {
      defined=insert->getNumIndices()==1 &&
          (*insert->idx_begin()==word || self(insert->getAggregateOperand(),word,self));
    } else if(auto *phi=dyn_cast<PHINode>(value)) {
      defined=true;
      for(auto &incoming:phi->incoming_values())defined &= self(incoming,word,self);
    } else if(auto *select=dyn_cast<SelectInst>(value)) {
      defined=self(select->getTrueValue(),word,self) && self(select->getFalseValue(),word,self);
    } else if(auto *constant=dyn_cast<Constant>(value)) {
      defined=isa_and_nonnull<ConstantInt>(constant->getAggregateElement(word));
    }
    activeWords.erase(key);definedWords[key]=defined;
    return defined;
  };
  for(auto &b:f)for(auto &i:b) {
    for(auto *location=i.getDebugLoc().get();location;location=location->getInlinedAt())
      if(auto *parent=location->getScope()->getSubprogram();parent && !parent->getAnnotations().empty())
        return "inlined source context needs a declaration";
    if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&i)) {
      if(!variable(debug->getVariable()))return "source argument needs a declaration";
      continue;
    }
    if(isa<DbgInfoIntrinsic>(i))continue;
    for(auto &record:i.getDbgValueRange())
      if(!variable(record.getVariable()))return "source argument needs a declaration";
    bool byteSwap=scalarBoundaryByteSwap(i);
    for(unsigned index=0;index<i.getNumOperands();++index) {
      if(byteSwap && index==cast<CallInst>(i).getCalledOperandUse().getOperandNo())continue;
      const Value *u=i.getOperand(index);
      bool base=recordResult && isa<InsertValueInst>(i) && index==0;
      bool recordConstant=recordResult && u->getType()==f.getReturnType() &&
          isa<Constant>(u) && !isa<UndefValue>(u) && !isa<PoisonValue>(u);
      if(!(isa<ConstantInt>(u) || isa<Argument>(u) || isa<Instruction>(u) || isa<BasicBlock>(u) ||
           recordConstant || (base && (isa<PoisonValue>(u) || isa<UndefValue>(u)))))
        return "noninteger or undefined operand";
    }
    if(auto *ret=dyn_cast<ReturnInst>(&i);ret && recordResult) {
      for(unsigned word=0;word<2;++word)
        if(!wordDefined(ret->getReturnValue(),word,wordDefined))return "undefined scalar result word";
    }
    if(isa<ReturnInst>(i) || isa<BranchInst>(i) || isa<SwitchInst>(i))continue;
    if(auto *address=dyn_cast<GetElementPtrInst>(&i)) {
      if(!inputAccess(address,0))return "input address exceeds its fixed scalar object";
      continue;
    }
    if(auto *load=dyn_cast<LoadInst>(&i)) {
      if(!scalar(load->getType()) || load->getType()->isIntegerTy(1) ||
          load->isVolatile() || load->isAtomic() || load->getMetadata(LLVMContext::MD_range) ||
          load->getMetadata(LLVMContext::MD_invariant_load) ||
          f.doesNotAccessMemory() ||
          !inputAccess(load->getPointerOperand(),dl.getTypeStoreSize(load->getType())))
        return "read requires an explicit memory or execution-context contract";
      continue;
    }
    if(recordResult && i.getType()==f.getReturnType()) {
      if(auto *insert=dyn_cast<InsertValueInst>(&i)) {
        if(insert->getNumIndices()!=1 || *insert->idx_begin()>=2 ||
            !insert->getInsertedValueOperand()->getType()->isIntegerTy(64))
          return "unsupported scalar result construction";
        continue;
      }
      if(isa<PHINode>(i) || isa<SelectInst>(i))continue;
    }
    if(auto *extract=dyn_cast<ExtractValueInst>(&i);extract && recordResult &&
        extract->getAggregateOperand()->getType()==f.getReturnType()) {
      if(extract->getNumIndices()!=1 || *extract->idx_begin()>=2 ||
          !wordDefined(extract->getAggregateOperand(),*extract->idx_begin(),wordDefined))
        return "undefined scalar result word";
      continue;
    }
    if(!i.getType()->isIntegerTy() || i.getType()->getIntegerBitWidth()>64)
      return "memory, pointer or aggregate operation";
    if(auto *extend=dyn_cast<ZExtInst>(&i)) {
      unsigned width=extend->getSrcTy()->getIntegerBitWidth();
      if(extend->hasNonNeg() && !computeKnownBits(extend->getOperand(0),dl).isNonNegative() &&
          !scalarShiftBounded(extend->getOperand(0),uint64_t(1)<<(width-1),shiftBounds))
        return "unproved nonnegative integer contract";
      continue;
    }
    if(byteSwap || isa<PHINode>(i) || isa<SelectInst>(i) || isa<ICmpInst>(i) ||
       isa<TruncInst>(i) || isa<SExtInst>(i) || isa<FreezeInst>(i))continue;
    auto *op=dyn_cast<BinaryOperator>(&i);
    if(!op)return "call or unsupported integer operation";
    const Value *a=op->getOperand(0),*c=op->getOperand(1);
    switch(op->getOpcode()) {
    case Instruction::And: case Instruction::Xor: break;
    case Instruction::Or:
      if(cast<PossiblyDisjointInst>(op)->isDisjoint() &&
         !(computeKnownBits(a,dl).Zero | computeKnownBits(c,dl).Zero).isAllOnes())
        return "unproved disjoint integer operands";
      break;
    case Instruction::Add:
      if((op->hasNoUnsignedWrap() && computeOverflowForUnsignedAdd(a,c,query)!=OverflowResult::NeverOverflows) ||
         (op->hasNoSignedWrap() && computeOverflowForSignedAdd(a,c,query)!=OverflowResult::NeverOverflows))
        return "unproved integer overflow contract";
      break;
    case Instruction::Sub:
      if((op->hasNoUnsignedWrap() && computeOverflowForUnsignedSub(a,c,query)!=OverflowResult::NeverOverflows) ||
         (op->hasNoSignedWrap() && computeOverflowForSignedSub(a,c,query)!=OverflowResult::NeverOverflows))
        return "unproved integer overflow contract";
      break;
    case Instruction::Mul:
      if((op->hasNoUnsignedWrap() && computeOverflowForUnsignedMul(a,c,query)!=OverflowResult::NeverOverflows) ||
         (op->hasNoSignedWrap() && computeOverflowForSignedMul(a,c,query)!=OverflowResult::NeverOverflows))
        return "unproved integer overflow contract";
      break;
    case Instruction::Shl: case Instruction::LShr: case Instruction::AShr: {
      auto *shift=dyn_cast<ConstantInt>(c);
      if(shift ? shift->getValue().uge(op->getType()->getIntegerBitWidth()) :
          !scalarShiftBounded(c,op->getType()->getIntegerBitWidth(),shiftBounds))
        return "unproved shift domain";
      if(op->getOpcode()==Instruction::Shl && (op->hasNoUnsignedWrap() || op->hasNoSignedWrap()))
        return "shift overflow contract needs a declaration";
      if(op->getOpcode()!=Instruction::Shl && op->isExact() &&
         (!shift || computeKnownBits(a,dl).countMinTrailingZeros()<shift->getZExtValue()))
        return "unproved exact shift contract";
      break;
    }
    default:return "potentially trapping integer operation";
    }
  }
  return {};
}
}
