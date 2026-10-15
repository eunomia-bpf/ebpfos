// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "global_storage_views.h"
#include "../idioms/percpu_symbol_types.h"
#include "../idioms/percpu_effects.h"
#include "llvm/IR/InstIterator.h"

namespace ebpfos::native_set {
// The stored pointer's actual image type must name a per-CPU template.
// A scalar address, an ordinary pointer or a tag on a deeper pointer is not
// that capability. The helper and verifier still check its loaded value.
inline bool kernelCpuPointer(const ebpfos::BTF &image,unsigned id) {
  auto *pointer=image.type(image.strip(id));
  if(!pointer || !btf_is_ptr(pointer))return false;
  id=pointer->type;
  for(unsigned count=0;id && count<btf__type_cnt(image.data);++count) {
    auto *type=image.type(id);if(!type)return false;
    if(btf_is_type_tag(type)) {
      if(image.name(id)=="percpu")return true;
    } else if(!btf_is_typedef(type) && !btf_is_const(type) &&
        !btf_is_volatile(type) && !btf_is_restrict(type))return false;
    id=type->type;
  }
  return false;
}
// Select the same original CPU instance as Linux's offset-array expression.
// The source array must already be bound to immutable native storage. Neither
// its numeric contents nor a cast can manufacture the selected capability.
inline unsigned selectKernelCpuInstances(llvm::Module &module,
    bool nativeOffsetsAfterInit,const ebpfos::BTF &image,
    const llvm::SmallPtrSetImpl<llvm::GlobalVariable *> &boundGlobals) {
  using namespace llvm;
  if(!nativeOffsetsAfterInit)return 0;
  auto *offsets=module.getGlobalVariable("__per_cpu_offset",true);
  if(!offsets || offsets->getSection()!=".ksyms" || offsets->hasInitializer())return 0;
  SmallVector<IntToPtrInst *,16> addresses;
  for(Function &function:module)for(Instruction &instruction:instructions(function))
    if(auto *address=dyn_cast<IntToPtrInst>(&instruction))addresses.push_back(address);
  unsigned changed=0;
  for(auto *address:addresses) {
    if(address->getType()->getPointerAddressSpace())continue;
    auto *sum=dyn_cast<BinaryOperator>(address->getOperand(0));
    if(!sum || sum->getOpcode()!=Instruction::Add || !sum->getType()->isIntegerTy(64))continue;
    LoadInst *load=nullptr;Value *templateAddress=nullptr;
    for(unsigned side=0;side<2;++side) {
      auto *candidate=dyn_cast<LoadInst>(sum->getOperand(side));
      auto *cast=dyn_cast<Operator>(sum->getOperand(1-side));
      if(candidate && cast && cast->getOpcode()==Instruction::PtrToInt) {
        load=candidate;templateAddress=cast->getOperand(0);break;
      }
    }
    if(!load || load->isVolatile() || load->isAtomic() || !load->getType()->isIntegerTy(64))continue;
    auto *slot=dyn_cast<GEPOperator>(load->getPointerOperand());
    auto *array=slot ? dyn_cast<ArrayType>(slot->getSourceElementType()):nullptr;
    if(!slot || slot->getPointerOperand()!=offsets || !array ||
        !array->getElementType()->isIntegerTy(64) || slot->getNumIndices()!=2)continue;
    auto first=slot->idx_begin();auto *zero=dyn_cast<ConstantInt>(first->get());
    if(!zero || !zero->isZero())continue;
    Value *cpu=(++first)->get();
    // The stock helper's CPU formal is u32. Preserve the original bits;
    // never silently truncate an arbitrary 64-bit source index.
    if(auto *extension=dyn_cast<CastInst>(cpu))
      if((extension->getOpcode()==Instruction::SExt || extension->getOpcode()==Instruction::ZExt) &&
          extension->getSrcTy()->isIntegerTy() && extension->getSrcTy()->getIntegerBitWidth()<=32)
        cpu=extension->getOperand(0);
    if(!cpu->getType()->isIntegerTy())continue;
    if(cpu->getType()->getIntegerBitWidth()>32 &&
        (cpu->getType()->getIntegerBitWidth()>64 ||
         computeKnownBits(cpu,module.getDataLayout()).getMaxValue().getActiveBits()>32))continue;
    auto field=x86_effects::cpuFieldAddress(templateAddress,1,module.getDataLayout());
    Value *root=nullptr;uint64_t displacement=0;
    if(field && field->indices.empty() && x86_effects::cpuAreaBound(*field->global) &&
        field->global->getMetadata("ebpfos.percpu.symbol")) {
      root=x86_effects::cpuTemplate(*field->global);if(!root)continue;
      x86_effects::exposeCpuSymbol(*field->global);
      displacement=x86_effects::cpuAreaNumber(*field->global,2)+field->first;
    } else if(auto *loaded=dyn_cast<LoadInst>(templateAddress)) {
      auto *global=dyn_cast<GlobalVariable>(loaded->getPointerOperand()->stripPointerCasts());
      if(!global || !boundGlobals.contains(global))continue;
      auto ids=image.find(BTF_KIND_VAR,global->getName());if(ids.size()!=1)continue;
      unsigned value=globalStorageValue(image.data,image.type(ids.front())->type);
      if(!value || !kernelCpuPointer(image,value))continue;
      // Retain this exact load (including volatile/atomic ordering). The
      // common helper-argument rule checks NULL before selection; ordinary
      // pointer provenance and per-CPU lifetime remain verifier obligations.
      root=loaded;
    } else continue;
    IRBuilder<> builder(address);builder.SetCurrentDebugLocation(address->getDebugLoc());
    auto *signature=FunctionType::get(builder.getPtrTy(),{builder.getPtrTy(),builder.getInt32Ty()},false);
    auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(153),PointerType::getUnqual(signature));
    auto *selected=builder.CreateCall(signature,helper,{root,builder.CreateZExtOrTrunc(cpu,builder.getInt32Ty())},"kernel.cpu");
    // Stock bpf_per_cpu_ptr is nullable. Leave that fact intact; the common
    // checked-use rule supplies a source/error check before any dereference.
    Value *replacement=builder.CreateGEP(builder.getInt8Ty(),selected,
        builder.getInt64(displacement),"kernel.cpu.field");
    address->replaceAllUsesWith(replacement);address->eraseFromParent();++changed;
  }
  return changed;
}
} // namespace ebpfos::native_set
