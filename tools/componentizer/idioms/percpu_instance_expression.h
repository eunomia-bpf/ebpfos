// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IR/PatternMatch.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Support/KnownBits.h"
#include <optional>

namespace ebpfos {
// Recognize Linux's source CPU-instance expression without changing it.
// Its consumers must independently bind the offset array and template to
// matching native storage. This shape supplies no pointer or index proof.
struct CpuInstanceExpression { llvm::Value *templateAddress,*cpu,*offset; };
inline llvm::Value *cpuOffsetLoadIndex(llvm::Value *value,
                                     llvm::GlobalVariable *offsets) {
  using namespace llvm;
  auto *load=dyn_cast<LoadInst>(value);
  if(!load || load->isVolatile() || load->isAtomic() || !load->getType()->isIntegerTy(64))return nullptr;
  auto *slot=dyn_cast<GEPOperator>(load->getPointerOperand());
  auto *array=slot ? dyn_cast<ArrayType>(slot->getSourceElementType()):nullptr;
  if(!slot || slot->getPointerOperand()!=offsets || !array ||
      !array->getElementType()->isIntegerTy(64) || slot->getNumIndices()!=2)return nullptr;
  auto first=slot->idx_begin();auto *zero=dyn_cast<ConstantInt>(first->get());
  if(!zero || !zero->isZero())return nullptr;
  Value *cpu=(++first)->get();
  // Code motion can leave a separate sign extension on each incoming edge.
  // Only the common narrow operand is available at the join. Never reuse a
  // predecessor's extension or choose among different CPU numbers.
  if(auto *phi=dyn_cast<PHINode>(cpu);phi && phi->getNumIncomingValues()) {
    auto *firstExt=dyn_cast<SExtInst>(phi->getIncomingValue(0));
    if(firstExt && firstExt->getSrcTy()->isIntegerTy(32) &&
       all_of(phi->incoming_values(),[&](Value *incoming) {
         auto *ext=dyn_cast<SExtInst>(incoming);
         return ext && ext->getOperand(0)==firstExt->getOperand(0);
       }))return firstExt->getOperand(0);
  }
  if(auto *extension=dyn_cast<CastInst>(cpu))
    if((extension->getOpcode()==Instruction::SExt || extension->getOpcode()==Instruction::ZExt) &&
        extension->getSrcTy()->isIntegerTy() && extension->getSrcTy()->getIntegerBitWidth()<=32)
      cpu=extension->getOperand(0);
  if(!cpu->getType()->isIntegerTy())return nullptr;
  unsigned width=cpu->getType()->getIntegerBitWidth();
  if(width>64)return nullptr;
  auto activeBits=[&](Value *index) {
    return computeKnownBits(index,load->getModule()->getDataLayout()).getMaxValue().getActiveBits();
  };
  if(width>32 && activeBits(cpu)>32) {
    // Known-bits analysis limits recursion through a PHI. A bitmap scan
    // and its fallback slot can each fit even when the join loses that fact.
    // Keep the PHI itself so the original edge still chooses the index.
    using namespace llvm::PatternMatch;
    auto *join=dyn_cast<PHINode>(cpu);
    unsigned bits=32;
    // A shift pair can sign-extend the low word after the join. Prove
    // every edge fits below the sign bit and retain the original shifts.
    Value *input;
    if(match(cpu,m_AShr(m_Shl(m_Value(input),m_SpecificInt(width-32)),m_SpecificInt(width-32)))) {
      join=dyn_cast<PHINode>(input);
      bits=31;
    }
    if(!join || !join->getNumIncomingValues() ||
       !all_of(join->incoming_values(),[&](Value *v){return activeBits(v)<=bits;}))
      return nullptr;
  }
  return cpu;
}
inline std::optional<CpuInstanceExpression> cpuInstanceExpression(
    llvm::IntToPtrInst &address,llvm::GlobalVariable *offsets) {
  using namespace llvm;
  if(!offsets || address.getType()->getPointerAddressSpace())return {};
  auto *sum=dyn_cast<BinaryOperator>(address.getOperand(0));
  if(!sum || sum->getOpcode()!=Instruction::Add || !sum->getType()->isIntegerTy(64))return {};
  Value *offset=nullptr,*templateAddress=nullptr;
  for(unsigned side=0;side<2;++side) {
    auto *cast=dyn_cast<Operator>(sum->getOperand(1-side));
    if(cast && cast->getOpcode()==Instruction::PtrToInt) {
      offset=sum->getOperand(side);templateAddress=cast->getOperand(0);break;
    }
  }
  if(!offset)return {};
  SmallPtrSet<Value *,32> active,complete;
  Value *common=nullptr;bool different=false;
  auto closed=[&](auto &&self,Value *value)->bool {
    if(complete.contains(value))return true;
    if(active.size()+complete.size()>=64 || !active.insert(value).second)return false;
    bool valid=false;
    if(auto *cpu=cpuOffsetLoadIndex(value,offsets)) {
      if(common && common!=cpu)different=true;
      common=cpu;valid=true;
    } else if(auto *phi=dyn_cast<PHINode>(value)) {
      valid=phi->getType()->isIntegerTy(64) && phi->getNumIncomingValues()!=0;
      for(auto &incoming:phi->incoming_values())valid &= self(self,incoming);
    } else if(auto *choice=dyn_cast<SelectInst>(value)) {
      valid=choice->getType()->isIntegerTy(64) &&
          self(self,choice->getTrueValue()) && self(self,choice->getFalseValue());
    }
    active.erase(value);if(valid)complete.insert(value);return valid;
  };
  if(!closed(closed,offset))return {};
  return CpuInstanceExpression{templateAddress,different?nullptr:common,offset};
}
// Consumers call this only after proving that the actual native offset table
// is read-only after initialization and that the template is bound. Preserve
// the source edges/condition, selecting CPU indices rather than address bits.
// The read-only matcher above never mutates IR (field authority uses it too).
inline llvm::Value *materializeCpuInstanceIndex(const CpuInstanceExpression &source,
    llvm::GlobalVariable *offsets,llvm::Instruction *before) {
  using namespace llvm;
  if(source.cpu)return source.cpu;
  DenseMap<Value *,Value *> translated;
  auto index=[&](auto &&self,Value *value)->Value * {
    if(auto found=translated.find(value);found!=translated.end())return found->second;
    if(auto *cpu=cpuOffsetLoadIndex(value,offsets)) {
      IRBuilder<> builder(cast<Instruction>(value));
      return translated[value]=builder.CreateZExtOrTrunc(cpu,builder.getInt32Ty(),"source.cpu.index");
    }
    if(auto *phi=dyn_cast<PHINode>(value)) {
      auto *copy=PHINode::Create(Type::getInt32Ty(before->getContext()),phi->getNumIncomingValues(),"source.cpu.index",phi);
      copy->setDebugLoc(phi->getDebugLoc());translated[value]=copy;
      for(unsigned n=0;n<phi->getNumIncomingValues();++n)
        copy->addIncoming(self(self,phi->getIncomingValue(n)),phi->getIncomingBlock(n));
      return copy;
    }
    auto *choice=cast<SelectInst>(value);IRBuilder<> builder(choice);
    builder.SetCurrentDebugLocation(choice->getDebugLoc());
    return translated[value]=builder.CreateSelect(choice->getCondition(),
        self(self,choice->getTrueValue()),self(self,choice->getFalseValue()),"source.cpu.index");
  };
  return index(index,source.offset);
}
} // namespace ebpfos
