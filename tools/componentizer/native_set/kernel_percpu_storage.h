// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "global_storage_views.h"
#include "cpu_instance_calls.h"
#include "../idioms/percpu_symbol_types.h"
#include "../idioms/percpu_effects.h"
#include "../idioms/percpu_instance_expression.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Transforms/Utils/Local.h"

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
  SmallVector<WeakTrackingVH,16> addresses;
  for(Function &function:module)for(Instruction &instruction:instructions(function))
    if(auto *address=dyn_cast<IntToPtrInst>(&instruction))addresses.push_back(address);
  unsigned changed=0;
  for(auto &candidate:addresses) {
    auto *address=dyn_cast_or_null<IntToPtrInst>(candidate);if(!address)continue;
    auto source=ebpfos::cpuInstanceExpression(*address,offsets);if(!source)continue;
    Value *cpu=nullptr,*templateAddress=source->templateAddress;
    auto cpuIndex=[&]()->Value * {
      if(!cpu)cpu=ebpfos::materializeCpuInstanceIndex(*source,offsets,address);
      return cpu;
    };
    auto eraseAddress=[&](Value *replacement) {
      auto *sum=cast<Instruction>(address->getOperand(0));
      address->replaceAllUsesWith(replacement);address->eraseFromParent();
      RecursivelyDeleteTriviallyDeadInstructions(sum);
    };
    auto field=x86_effects::cpuFieldAddress(templateAddress,1,module.getDataLayout());
    Value *root=nullptr;uint64_t displacement=0;
    if(field && field->indices.empty() && x86_effects::cpuAreaBound(*field->global) &&
        field->global->getMetadata("ebpfos.percpu.symbol")) {
      IRBuilder<> builder(address);builder.SetCurrentDebugLocation(address->getDebugLoc());
      if(auto *selected=originalCpuInstance(builder,*field->global,cpuIndex(),image)) {
        // Preserve the subobject's original offset, the producer's NULL and
        // every checked-use failure path. Matching images without this
        // binding retain the existing stock helper below.
        auto *replacement=builder.CreateGEP(builder.getInt8Ty(),selected,
            builder.getInt64(field->first),"kernel.cpu.field");
        eraseAddress(replacement);++changed;continue;
      }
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
    auto *selected=builder.CreateCall(signature,helper,{root,builder.CreateZExtOrTrunc(cpuIndex(),builder.getInt32Ty())},"kernel.cpu");
    // Stock bpf_per_cpu_ptr is nullable. Leave that fact intact; the common
    // checked-use rule supplies a source/error check before any dereference.
    Value *replacement=builder.CreateGEP(builder.getInt8Ty(),selected,
        builder.getInt64(displacement),"kernel.cpu.field");
    eraseAddress(replacement);++changed;
  }
  return changed;
}
} // namespace ebpfos::native_set
