// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "cpu_instance_names.h"
#include "call_witness.h"
#include "../idioms/percpu_area_types.h"
#include "../idioms/image_nonnull_arguments.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos::native_set {
// Linux's scoped cleanup can test (template + __per_cpu_offset[cpu]) == NULL
// after its dereferences have already been replaced by a checked producer.
// LLVM spells that test as offset == -ptrtoint(template). Reuse the same
// original object's producer result, never interpret address bits as a new
// capability. The caller must prove the offset array immutable and bound.
inline unsigned reuseCpuInstanceNullComparisons(llvm::Module &module,
    const ebpfos::BTF &image,llvm::GlobalVariable &offsets,unsigned count) {
  using namespace llvm;
  auto area=ebpfos::cpuAreaView(image);if(!area || !count)return 0;
  auto *record=image.type(area->type);
  auto cpuValue=[](Value *value)->Value * {
    if(auto *cast=dyn_cast<CastInst>(value))
      if((cast->getOpcode()==Instruction::SExt || cast->getOpcode()==Instruction::ZExt) &&
          cast->getSrcTy()->isIntegerTy() && cast->getSrcTy()->getIntegerBitWidth()<=32)
        value=cast->getOperand(0);
    return value->getType()->isIntegerTy() && value->getType()->getIntegerBitWidth()<=32 ? value:nullptr;
  };
  unsigned changed=0;
  for(Function &function:module)if(!function.isDeclaration()) {
    DominatorTree tree(function);SmallVector<ICmpInst *,8> comparisons;
    for(Instruction &instruction:instructions(function))
      if(auto *compare=dyn_cast<ICmpInst>(&instruction);compare && compare->isEquality() &&
          compare->getOperand(0)->getType()->isIntegerTy(64))comparisons.push_back(compare);
    for(auto *compare:comparisons) {
      LoadInst *load=nullptr;Value *negative=nullptr,*address=nullptr;
      for(unsigned side=0;side<2;++side) {
        auto *candidate=dyn_cast<LoadInst>(compare->getOperand(side));
        auto *sub=dyn_cast<Operator>(compare->getOperand(1-side));
        auto *zero=sub && sub->getOpcode()==Instruction::Sub ? dyn_cast<ConstantInt>(sub->getOperand(0)):nullptr;
        auto *bits=zero && zero->isZero() ? dyn_cast<Operator>(sub->getOperand(1)):nullptr;
        if(candidate && bits && bits->getOpcode()==Instruction::PtrToInt) {
          load=candidate;negative=cast<Value>(sub);address=bits->getOperand(0);break;
        }
      }
      if(!load || load->isVolatile() || load->isAtomic() ||
          !address->getType()->isPointerTy() || address->getType()->getPointerAddressSpace())continue;
      auto *slot=dyn_cast<GEPOperator>(load->getPointerOperand());
      auto *array=slot ? dyn_cast<ArrayType>(slot->getSourceElementType()):nullptr;
      if(!slot || slot->getPointerOperand()!=&offsets || !array ||
          !array->getElementType()->isIntegerTy(64) || array->getNumElements()!=count ||
          slot->getNumIndices()!=2)continue;
      auto index=slot->idx_begin();auto *zero=dyn_cast<ConstantInt>(index->get());
      if(!zero || !zero->isZero())continue;
      auto *cpu=cpuValue((++index)->get());if(!cpu)continue;
      int64_t displacement=0;
      auto *root=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(
          address,displacement,module.getDataLayout()));
      if(!root || root->getName()!="__percpu_area" || root->getSection()!=".ksyms" ||
          root->hasInitializer() || root->getAddressSpace() || root->isThreadLocal() || displacement<0)continue;
      auto *identity=root->getMetadata("ebpfos.percpu.symbol");
      auto *extent=root->getMetadata("ebpfos.percpu.area.root");
      auto integer=[](MDNode *node,unsigned n)->ConstantInt * {
        return node && n<node->getNumOperands() ? mdconst::dyn_extract_or_null<ConstantInt>(node->getOperand(n)):nullptr;
      };
      auto *variable=integer(identity,0),*type=integer(identity,1),*size=integer(extent,0);
      if(!identity || identity->getNumOperands()!=2 || !extent || extent->getNumOperands()!=1 ||
          !variable || !variable->equalsInt(area->variable) || !type || !type->equalsInt(area->type) ||
          !size || !size->equalsInt(area->size))continue;
      unsigned covering=0,memberType=0;StringRef symbol;
      for(unsigned n=0;n<btf_vlen(record);++n) {
        auto member=btf_members(record)[n];uint64_t start=btf_member_bit_offset(record,n);
        auto bytes=btf__resolve_size(image.data,member.type);
        if(bytes<=0 || uint64_t(displacement)<start/8 || uint64_t(displacement)-start/8>=uint64_t(bytes))continue;
        ++covering;
        if(btf_member_bitfield_size(record,n) || start%8 || uint64_t(displacement)!=start/8 ||
            start/8>=area->size || uint64_t(bytes)>area->size-start/8)continue;
        memberType=member.type;symbol=btf__name_by_offset(image.data,member.name_off);
      }
      auto *member=image.type(image.strip(memberType,false));
      if(covering!=1 || symbol.empty() || !member || !btf_is_struct(member) || !member->size)continue;
      std::string name=cpuInstanceName(symbol);auto ids=image.find(BTF_KIND_FUNC,name);
      if(ids.size()!=1)continue;
      unsigned prototype=image.type(ids.front())->type;auto *signature=image.type(prototype);
      auto *result=signature ? image.type(image.strip(signature->type,false)):nullptr;
      if(!signature || !btf_is_func_proto(signature) || btf_vlen(signature)!=1 || !result ||
          !btf_is_ptr(result) || image.strip(result->type,false)!=image.strip(memberType,false))continue;
      auto *parameter=image.type(image.strip(btf_params(signature)[0].type,false));
      if(!parameter || !btf_is_int(parameter) || parameter->size!=4 ||
          btf_int_bits(parameter)!=32 || btf_int_offset(parameter) || btf_int_encoding(parameter))continue;
      CallInst *selected=nullptr;
      for(Instruction &instruction:instructions(function)) {
        auto *call=dyn_cast<CallInst>(&instruction);if(!call || !tree.dominates(call,compare))continue;
        auto *witness=checkedNativeCall(*call);
        if(!witness || call->arg_size()!=1 || call->getCalledFunction()->getName()!=name ||
            !call->getType()->isPointerTy() || call->getType()->getPointerAddressSpace() ||
            !call->getArgOperand(0)->getType()->isIntegerTy(32) || cpuValue(call->getArgOperand(0))!=cpu)continue;
        auto *functionId=integer(const_cast<MDNode *>(witness),2),*prototypeId=integer(const_cast<MDNode *>(witness),3);
        if(!functionId || !functionId->equalsInt(ids.front()) || !prototypeId || !prototypeId->equalsInt(prototype))continue;
        // A NULL producer may mean an invalid CPU, even when a source array
        // index happens to fit its physical extent. Reuse only on an existing
        // non-NULL branch: then the producer selected the actual source slot.
        // Optimization-only nonnull attributes do not establish that edge.
        if(!ebpfos::image_nonnull_detail::sourceNonnullByBranch(call,*compare,tree))continue;
        selected=call;break;
      }
      if(!selected)continue;
      compare->setOperand(0,selected);
      compare->setOperand(1,ConstantPointerNull::get(cast<PointerType>(selected->getType())));
      // Only the replaced operands' dead ordinary chains are removed. Other
      // users, volatile/atomic operations, calls and cleanup edges remain.
      if(auto *instruction=dyn_cast<Instruction>(negative))RecursivelyDeleteTriviallyDeadInstructions(instruction);
      RecursivelyDeleteTriviallyDeadInstructions(load);++changed;
    }
  }
  return changed;
}
}
