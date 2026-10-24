// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "bounded_writer_offsets.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Operator.h"

namespace ebpfos {
// Enumerate source-proven finite data addresses, or immutable pointer cells.
// No address is recovered from integer bits. The existing result encoder
// independently checks each actual data symbol and its caller transport.
struct FiniteDataAddresses {
  llvm::Value *index=nullptr;
  int64_t first=0;
  llvm::SmallVector<llvm::Constant *,16> values;
};
inline std::optional<FiniteDataAddresses> finiteDataAddresses(llvm::Instruction &instruction,bool readAddress=false) {
  using namespace llvm;
  auto &layout=instruction.getModule()->getDataLayout();
  if(!instruction.getType()->isPointerTy() || instruction.getType()->getPointerAddressSpace() ||
      layout.getPointerSizeInBits(0)!=64 || layout.getIndexSizeInBits(0)!=64 ||
      layout.isNonIntegralAddressSpace(0))return {};
  auto *load=dyn_cast<LoadInst>(&instruction);
  bool read=load || readAddress;
  if(load && (load->isAtomic() || load->isVolatile() || load->getPointerAddressSpace()))return {};
  if(!load && !isa<GetElementPtrInst>(instruction))return {};
  Value *base=load?load->getPointerOperand():&instruction;
  MapVector<Value *,APInt> variables;APInt constant(64,0);unsigned depth=0;
  while(auto *gep=dyn_cast<GEPOperator>(base)) {
    MapVector<Value *,APInt> terms;APInt offset(64,0);
    if(++depth>32 || gep->getPointerAddressSpace() || !gep->collectOffset(layout,64,terms,offset))return {};
    constant+=offset;
    for(auto &[index,scale]:terms) {
      auto [found,inserted]=variables.try_emplace(index,APInt(64,0));found->second+=scale;
    }
    base=gep->getPointerOperand();
  }
  auto *global=dyn_cast<GlobalVariable>(base);
  if(!global || !global->hasDefinitiveInitializer() || global->isExternallyInitialized() ||
      global->isInterposable() || global->isThreadLocal() || global->getAddressSpace() ||
      global->getMetadata("ebpfos.percpu.symbol") || global->getSection().contains(".data..percpu") ||
      !global->getValueType()->isSized() || (read && !global->isConstant()))return {};
  auto size=layout.getTypeAllocSize(global->getValueType());if(size.isScalable())return {};
  for(auto iterator=variables.begin();iterator!=variables.end();) {
    if(iterator->second.isZero())iterator=variables.erase(iterator);else ++iterator;
  }
  if(variables.size()>1)return {};
  FiniteDataAddresses plan;int64_t last=0,scale=0;
  if(!variables.empty()) {
    auto [index,stride]=*variables.begin();
    if(!index->getType()->isIntegerTy() || index->getType()->getIntegerBitWidth()>64)return {};
    auto range=writerIndexRange(index,instruction);if(range.isEmptySet() || range.isFullSet())return {};
    plan.index=index;plan.first=range.getSignedMin().getSExtValue();last=range.getSignedMax().getSExtValue();scale=stride.getSExtValue();
  }
  int64_t span=0;if(__builtin_sub_overflow(last,plan.first,&span) || span<0 || span>=512)return {};
  for(int64_t n=0;n<=span;++n) {
    int64_t index=plan.first+n,product=0,offset=0;
    if(__builtin_mul_overflow(index,scale,&product) ||
        __builtin_add_overflow(constant.getSExtValue(),product,&offset) || offset<0 ||
        uint64_t(offset)>size.getFixedValue())return {};
    // One-past is a valid address, but never a valid pointer-sized load.
    if(read && (size.getFixedValue()<8 || uint64_t(offset)>size.getFixedValue()-8))return {};
    Constant *value=ConstantExpr::getInBoundsGetElementPtr(Type::getInt8Ty(instruction.getContext()),global,
        ConstantInt::get(Type::getInt64Ty(instruction.getContext()),offset));
    if(read)value=ConstantFoldLoadFromConstPtr(value,instruction.getType(),layout);
    if(!value || isa<UndefValue>(value) || isa<PoisonValue>(value))return {};
    plan.values.push_back(value);
  }
  return plan;
}

// ELF data does not materialize source pointer initializers into BPF map
// pointers. Project immutable cells from their actual LLVM initializers,
// including a load whose address is joined after independently guarded GEPs.
// Mutable, atomic, volatile and unknown-address loads retain their source IR.
inline unsigned projectImmutableDataPointerLoads(llvm::Function &function) {
  using namespace llvm;
  auto &layout=function.getParent()->getDataLayout();
  SmallVector<LoadInst *,8> loads;
  for(Instruction &i:instructions(function))if(auto *load=dyn_cast<LoadInst>(&i))
    if(load->getType()->isPointerTy() && !load->getType()->getPointerAddressSpace() &&
       !load->getPointerAddressSpace() && !load->isAtomic() && !load->isVolatile())loads.push_back(load);
  unsigned changed=0;
  for(LoadInst *load:loads) {
    struct Node {SmallVector<Value *,4> inputs;std::optional<FiniteDataAddresses> leaf;};
    DenseMap<Value *,Node> plans;SmallPtrSet<Value *,32> active;
    auto data=[&](Constant *value) {
      if(isa<ConstantPointerNull>(value))return true;
      if(!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return false;
      APInt offset(64,0);auto *global=dyn_cast<GlobalVariable>(value->stripAndAccumulateConstantOffsets(layout,offset,false));
      return global && !global->isThreadLocal() && !global->getAddressSpace() &&
          !global->getMetadata("ebpfos.percpu.symbol") && !global->getSection().contains(".data..percpu") &&
          global->getValueType()->isSized() && !offset.isNegative() &&
          !layout.getTypeAllocSize(global->getValueType()).isScalable() &&
          offset.ule(layout.getTypeAllocSize(global->getValueType()).getFixedValue());
    };
    auto build=[&](auto &&self,Value *address)->bool {
      if(plans.count(address))return true;
      if(active.size()>=32 || !active.insert(address).second)return false;
      Node node;bool valid=false;
      if(auto *gep=dyn_cast<GetElementPtrInst>(address)) {
        node.leaf=finiteDataAddresses(*gep,true);valid=bool(node.leaf);
      } else if(auto *constant=dyn_cast<Constant>(address)) {
        APInt offset(64,0);auto *global=dyn_cast<GlobalVariable>(constant->stripAndAccumulateConstantOffsets(layout,offset,false));
        if(global && global->isConstant() && global->hasDefinitiveInitializer() &&
            !global->isExternallyInitialized() && !global->isInterposable() &&
            !global->getAddressSpace() && !global->isThreadLocal() &&
            !global->getMetadata("ebpfos.percpu.symbol") && !global->getSection().contains(".data..percpu")) {
          auto *value=ConstantFoldLoadFromConstPtr(constant,load->getType(),layout);
          if(value && !isa<UndefValue>(value) && !isa<PoisonValue>(value)) {
            node.leaf=FiniteDataAddresses{};node.leaf->values.push_back(value);valid=true;
          }
        }
      } else if(auto *phi=dyn_cast<PHINode>(address)) {
        append_range(node.inputs,phi->incoming_values());valid=!node.inputs.empty();
      } else if(auto *select=dyn_cast<SelectInst>(address)) {
        node.inputs={select->getTrueValue(),select->getFalseValue()};valid=true;
      }
      if(node.leaf)for(Constant *value:node.leaf->values)valid&=data(value);
      for(Value *input:node.inputs)valid&=self(self,input);
      active.erase(address);if(valid)plans[address]=std::move(node);return valid;
    };
    if(!build(build,load->getPointerOperand()))continue;
    DenseMap<Value *,Value *> emitted;
    auto emit=[&](auto &&self,Value *address)->Value * {
      if(auto found=emitted.find(address);found!=emitted.end())return found->second;
      auto &node=plans.find(address)->second;
      if(node.leaf) {
        auto &leaf=*node.leaf;Value *result=leaf.values[0];
        auto *before=dyn_cast<Instruction>(address);IRBuilder<> b(before?before:load);
        for(unsigned n=1;n<leaf.values.size();++n)
          result=b.CreateSelect(b.CreateICmpEQ(leaf.index,ConstantInt::get(leaf.index->getType(),leaf.first+n)),leaf.values[n],result,"immutable.data");
        return emitted[address]=result;
      }
      if(auto *phi=dyn_cast<PHINode>(address)) {
        auto *value=PHINode::Create(load->getType(),phi->getNumIncomingValues(),"immutable.data",phi);
        emitted[address]=value;
        for(unsigned n=0;n<node.inputs.size();++n)value->addIncoming(self(self,node.inputs[n]),phi->getIncomingBlock(n));
        return value;
      }
      auto *select=cast<SelectInst>(address);IRBuilder<> b(select);
      return emitted[address]=b.CreateSelect(select->getCondition(),self(self,node.inputs[0]),self(self,node.inputs[1]),"immutable.data");
    };
    load->replaceAllUsesWith(emit(emit,load->getPointerOperand()));load->eraseFromParent();++changed;
  }
  return changed;
}
} // namespace ebpfos
