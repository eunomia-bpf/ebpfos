// SPDX-License-Identifier: GPL-2.0-only
// Bind ordinary source CPU storage to the selected image.
#include "../btf_image.h"
#include "percpu_sources.h"
#include "percpu_symbol_types.h"
#include "percpu_current_offset.h"
#include "../native_set/cpu_pointer_reads.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include <cstdlib>

using namespace llvm;
namespace {
// arch_raw_cpu_ptr: select the actual template object instead of converting
// its numeric address plus a scalar delta into fabricated pointer provenance.
// A shared GS delta captures one CPU once. Select the actual section once at
// that source read, then retain all of its original object displacements.
// Any numeric, escaping or unbound use keeps the original expression intact.
unsigned selectSharedCpuObjects(Module &module,StringMap<bool> &decoded) {
  SmallVector<CallInst *,16> sources;
  for(auto &function:module)for(auto &instruction:instructions(function))
    if(auto *call=dyn_cast<CallInst>(&instruction);call && !call->hasOneUse() &&
        x86_effects::currentCpuOffset(call,module,decoded))sources.push_back(call);
  unsigned count=0;
  for(auto *source:sources) {
    struct Selection { IntToPtrInst *address; BinaryOperator *sum;
      GlobalVariable *global; uint64_t displacement; };
    SmallVector<Selection,4> selections;
    bool valid=true;unsigned variable=0,type=0,extent=0;
    for(User *user:source->users()) {
      auto *sum=dyn_cast<BinaryOperator>(user);
      if(!sum || sum->getOpcode()!=Instruction::Add || !sum->hasOneUse()) {valid=false;break;}
      auto *address=dyn_cast<IntToPtrInst>(*sum->user_begin());
      Value *other=sum->getOperand(sum->getOperand(0)==source ? 1 : 0);
      auto *cast=dyn_cast<Operator>(other);
      if(!address || address->getType()->getPointerAddressSpace() || !cast ||
          cast->getOpcode()!=Instruction::PtrToInt || !isa<Constant>(cast->getOperand(0))) {
        valid=false;break;
      }
      auto field=x86_effects::cpuFieldAddress(cast->getOperand(0),1,module.getDataLayout());
      if(!field || !field->indices.empty() || !x86_effects::cpuAreaBound(*field->global) ||
          !field->global->getMetadata("ebpfos.percpu.symbol")) {valid=false;break;}
      unsigned next=x86_effects::cpuAreaNumber(*field->global,0);
      unsigned nextType=x86_effects::cpuAreaNumber(*field->global,1);
      unsigned nextExtent=x86_effects::cpuAreaNumber(*field->global,3);
      if(variable && (variable!=next || type!=nextType || extent!=nextExtent)) {valid=false;break;}
      variable=next;type=nextType;extent=nextExtent;
      selections.push_back({address,sum,field->global,
          x86_effects::cpuAreaNumber(*field->global,2)+field->first});
    }
    if(!valid || selections.size()<2)continue;
    auto *root=x86_effects::cpuTemplate(*selections.front().global);if(!root)continue;
    IRBuilder<> capture(source);capture.SetCurrentDebugLocation(source->getDebugLoc());
    auto *signature=FunctionType::get(capture.getPtrTy(),{capture.getPtrTy()},false);
    auto *helper=ConstantExpr::getIntToPtr(capture.getInt64(154),capture.getPtrTy());
    Value *selected=capture.CreateCall(signature,helper,{root},"source.cpu");
    for(auto selection:selections) {
      x86_effects::exposeCpuSymbol(*selection.global);
      IRBuilder<> address(selection.address);
      address.SetCurrentDebugLocation(selection.address->getDebugLoc());
      Value *field=address.CreateGEP(address.getInt8Ty(),selected,
          address.CreateAdd(x86_effects::cpuAreaDisplacement(*selection.global),
              address.getInt64(selection.displacement-x86_effects::cpuAreaNumber(*selection.global,2))),
          "source.cpu.field");
      selection.address->replaceAllUsesWith(field);selection.address->eraseFromParent();
      selection.sum->eraseFromParent();++count;
    }
    source->eraseFromParent();
  }
  return count;
}

unsigned selectCpuObjects(Module &module) {
  StringMap<bool> decoded;
  unsigned count=selectSharedCpuObjects(module,decoded);
  SmallVector<IntToPtrInst *,16> addresses;
  for (auto &function:module)for (auto &instruction:instructions(function))
    if (auto *address=dyn_cast<IntToPtrInst>(&instruction))addresses.push_back(address);
  for (auto *address:addresses) {
    auto *sum=dyn_cast<BinaryOperator>(address->getOperand(0));
    if (!sum || sum->getOpcode()!=Instruction::Add)continue;
    Value *source=nullptr;CallInst *offset=nullptr;
    for (auto &operand:sum->operands()) {
      if (auto *cast=dyn_cast<Operator>(operand);cast && cast->getOpcode()==Instruction::PtrToInt)
        source=cast->getOperand(0);
      if (auto *selected=x86_effects::currentCpuOffset(operand,module,decoded))offset=selected;
    }
    // The source captures one CPU at the GS read, including when the
    // calculated address is used after migration. A later helper call would
    // silently reselect another CPU. Fuse only a single template calculation
    // at that original selection point; shared deltas stay unresolved.
    if (!source || !offset || !isa<Constant>(source) ||
        !offset->hasOneUse())continue;
    // A scoped cleanup may also observe whether the calculated address is
    // zero. These equality tests describe the same captured pointer. Numeric
    // observations, ordered comparisons and other conversions keep the
    // original offset; none can acquire pointer authority from its bits.
    SmallVector<ICmpInst *,4> nullTests;
    bool closed=true;
    for (User *user:sum->users()) {
      if (user==address)continue;
      auto *test=dyn_cast<ICmpInst>(user);
      if (!test || !test->isEquality()) {closed=false;break;}
      auto *zero=dyn_cast<ConstantInt>(test->getOperand(
          test->getOperand(0)==sum ? 1 : 0));
      if (!zero || !zero->isZero()) {closed=false;break;}
      nullTests.push_back(test);
    }
    if (!closed)continue;
    IRBuilder<> builder(offset);builder.SetCurrentDebugLocation(offset->getDebugLoc());
    auto *selected=x86_effects::cpuStorageAddress(builder,source,8,x86_effects::CpuAccess::Read);
    if (!selected)continue;
    for (auto *test:nullTests) {
      test->setOperand(0,selected);
      test->setOperand(1,ConstantPointerNull::get(cast<PointerType>(selected->getType())));
    }
    address->replaceAllUsesWith(selected);address->eraseFromParent();
    // The checked helper replaces this exact GS read, including its source
    // volatility. Erasing it here prevents a second CPU selection/read.
    sum->eraseFromParent();
    offset->eraseFromParent();
    ++count;
  }
  errs()<<"Per-CPU typed selections: "<<count<<'\n';return count;
}

struct Bind : PassInfoMixin<Bind> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_TYPE_BTF");
    if (!path || !*path) report_fatal_error("EBPFOS_TYPE_BTF required for source CPU storage");
    ebpfos::BTF image(path);
    if (!image.data) report_fatal_error(Twine(image.error));
    unsigned configuredCpus = x86_effects::cpuInstances(module);
    auto *cpus = module.getOrInsertNamedMetadata("ebpfos.cpu.instances");
    cpus->clearOperands();
    auto offsets = image.find(BTF_KIND_VAR, "__per_cpu_offset");
    if (offsets.size() == 1) {
      const auto *type = image.type(image.strip(image.type(offsets.front())->type));
      if (type && btf_is_array(type)) {
        const auto *bound = btf_array(type);
        if (bound->nelems)
          cpus->addOperand(MDNode::get(module.getContext(), ConstantAsMetadata::get(
              ConstantInt::get(Type::getInt32Ty(module.getContext()), bound->nelems))));
      }
    } else if (offsets.empty()) {
      // Some matching builds omit this VAR's BTF. Its configured array
      // extent is also present in the input IR declaration; use that type,
      // never a guessed CPU maximum or a mask on a runtime CPU number.
      if (configuredCpus) cpus->addOperand(MDNode::get(module.getContext(), ConstantAsMetadata::get(
          ConstantInt::get(Type::getInt32Ty(module.getContext()), configuredCpus))));
    }
    x86_effects::bindCpuSymbols(module,path,/*pointerSlots=*/true);
    ebpfos::native_set::bindSourceCpuPointerReads(module,path);
    selectCpuObjects(module);
    return PreservedAnalyses::none();
  }
};

struct CpuStorage : PassInfoMixin<CpuStorage> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    x86_effects::analyzeCpuStorage(module);
    return PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-source-cpu-bindings", "1",
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback([](StringRef name,
            ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
          if (name == "ebpfos-percpu-storage") {
            passes.addPass(CpuStorage()); return true;
          }
          if (name != "ebpfos-source-cpu-bindings") return false;
          passes.addPass(Bind()); return true;
        });
      }};
}
