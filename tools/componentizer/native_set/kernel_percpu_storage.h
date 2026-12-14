// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "global_storage_views.h"
#include "../idioms/percpu_symbol_types.h"
#include "../idioms/percpu_effects.h"
#include "../idioms/percpu_instance_expression.h"
#include "../idioms/percpu_pointer_type.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Transforms/Utils/Local.h"

namespace ebpfos::native_set {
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
      root=x86_effects::cpuTemplate(*field->global);if(!root)continue;
      x86_effects::exposeCpuSymbol(*field->global);
      displacement=x86_effects::cpuAreaNumber(*field->global,2)+field->first;
    } else if(auto *loaded=dyn_cast<LoadInst>(templateAddress)) {
      auto *global=dyn_cast<GlobalVariable>(loaded->getPointerOperand()->stripPointerCasts());
      if(!global || !boundGlobals.contains(global))continue;
      auto ids=image.storageVariables(global->getName());if(ids.size()!=1)continue;
      // The bound VAR can describe the pointer directly or through a storage view.
      unsigned storage=image.type(ids.front())->type;
      unsigned value=globalStorageValue(image.data,storage);
      if(!kernelCpuPointer(image,value ? value : storage))continue;
      // Retain this exact load (including volatile/atomic ordering). The
      // common helper-argument rule checks NULL before selection; ordinary
      // pointer provenance and per-CPU lifetime remain verifier obligations.
      root=loaded;
    } else continue;
    // The source can test the address word before casting it on the
    // nonzero edge. Bind that test and the cast to one selection. Leave
    // arithmetic, comparisons to other addresses and shared sums alone.
    auto *sum=cast<Instruction>(address->getOperand(0));
    if(sum->hasNUses(2)) {
      using namespace llvm::PatternMatch;
      auto *cmp=sum->getNextNonDebugInstruction();
      ICmpInst::Predicate predicate;
      if(match(cmp,m_c_ICmp(predicate,m_Specific(sum),m_Zero())) &&
          ICmpInst::isEquality(predicate)) {
        address->moveBefore(cmp);
        IRBuilder<> test(cmp);
        cmp->replaceAllUsesWith(test.CreateICmp(predicate,address,
            Constant::getNullValue(address->getType())));
        cmp->eraseFromParent();
      }
    }
    IRBuilder<> builder(address);builder.SetCurrentDebugLocation(address->getDebugLoc());
    auto *signature=FunctionType::get(builder.getPtrTy(),{builder.getPtrTy(),builder.getInt32Ty()},false);
    auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(153),PointerType::getUnqual(signature));
    auto *selected=builder.CreateCall(signature,helper,{root,builder.CreateZExtOrTrunc(cpuIndex(),builder.getInt32Ty())},"kernel.cpu");
    // The helper selects the enclosing area, not the source symbol. Preserve
    // existing null tests on that selection: adding the symbol displacement
    // to a null result would turn it into a non-null address.
    if(field)for(Use &use:make_early_inc_range(address->uses())) {
      auto *cmp=dyn_cast<ICmpInst>(use.getUser());
      if(cmp && cmp->isEquality() &&
          isa<ConstantPointerNull>(cmp->getOperand(1-use.getOperandNo())))
        use.set(selected);
    }
    // Stock bpf_per_cpu_ptr remains nullable; the verifier checks every use.
    Value *replacement=builder.CreateGEP(builder.getInt8Ty(),selected,
        field ? builder.CreateAdd(x86_effects::cpuAreaDisplacement(*field->global),
            builder.getInt64(displacement-x86_effects::cpuAreaNumber(*field->global,2))) :
            builder.getInt64(displacement),"kernel.cpu.field");
    eraseAddress(replacement);++changed;
  }
  return changed;
}
} // namespace ebpfos::native_set
