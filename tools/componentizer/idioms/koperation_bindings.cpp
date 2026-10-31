// SPDX-License-Identifier: GPL-2.0-only
// Resolve instruction descriptors, never native Linux function imports.
#include "koperation_descriptors.h"
#include "../plan/koperation_data.h"
#include "percpu_sources.h"
#include "percpu_symbol_types.h"
#include "percpu_current_offset.h"
#include "percpu_local_effects.h"
#include "percpu_local_bits.h"
#include "percpu_local_bits_data.h"
#include "frame_addresses.h"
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
          address.getInt64(selection.displacement),"source.cpu.field");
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
  bool complete;
  explicit Bind(bool complete = false) : complete(complete) {}
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_TYPE_BTF");
    if (!path || !*path) report_fatal_error("EBPFOS_TYPE_BTF required for KOperation bindings");
    ebpfos::BTF image(path);
    if (!image.data) report_fatal_error(Twine(image.error));
    std::map<std::string,unsigned> retained;
    if (complete) if (auto *table=module.getNamedMetadata("ebpfos.koperation.bindings"))
      for (auto *row:table->operands()) {
        auto *name=row->getNumOperands()==2 ? dyn_cast<MDString>(row->getOperand(0)):nullptr;
        auto *id=row->getNumOperands()==2 ? mdconst::dyn_extract<ConstantInt>(row->getOperand(1)):nullptr;
        if (!name || !id || id->getValue().getActiveBits()>32)
          report_fatal_error("invalid retained KOperation binding");
        auto matches=image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_"+name->getString().str());
        if (matches.size()!=1 || matches[0]!=id->getZExtValue() ||
            (retained.count(name->getString().str()) && retained[name->getString().str()]!=matches[0]))
          report_fatal_error("retained KOperation binding requires matching execution image");
        retained[name->getString().str()]=matches[0];
      }
    if (!complete) {
    unsigned configuredCpus = x86_effects::cpuInstances(module);
    auto *cpus = module.getOrInsertNamedMetadata("ebpfos.cpu.instances");
    cpus->clearOperands();
    auto offsets = image.find(BTF_KIND_VAR, "__per_cpu_offset");
    if (offsets.size() == 1) {
      const auto *type = image.type(image.strip(image.type(offsets.front())->type));
      if (type && btf_is_array(type)) {
        const auto *bound = btf_array(type);
        if (bound->nelems && koperation_data::matchesDescriptorType(image, bound->type, "u64"))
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
    }
    unsigned bound=koperation_data::bindDescriptors(module,image,std::move(retained));
    errs() << "KOperation bindings: " << bound << " matching image descriptors\n";
    if (complete) {
      // Linking can supply a descriptor absent from the source image. Finish
      // these existing raw-address intrinsics before ELF instruction selection;
      // CPU storage producers below still require their original source proof.
      x86_effects::lowerFrameAddresses(module);
      return PreservedAnalyses::none();
    }
    x86_effects::bindCpuSymbols(module,path,/*pointerSlots=*/true);
    ebpfos::native_set::bindSourceCpuPointerReads(module,path);
    selectCpuObjects(module);
    x86_effects::lowerGsLocalArithmetic(module);
    x86_effects::lowerLocalBits(module);
    x86_effects::lowerFrameAddresses(module);
    return PreservedAnalyses::none();
  }
};

struct LocalBitsData : PassInfoMixin<LocalBitsData> {
  PreservedAnalyses run(Module &, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_KOP_OUTPUT");
    if (!path || !*path) report_fatal_error("EBPFOS_KOP_OUTPUT required");
    x86_effects::emitLocalBitsData(path);
    return PreservedAnalyses::all();
  }
};
struct FrameAddressData : PassInfoMixin<FrameAddressData> {
  PreservedAnalyses run(Module &, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_KOP_OUTPUT");
    if (!path || !*path) report_fatal_error("EBPFOS_KOP_OUTPUT required");
    x86_effects::emitFrameAddressData(path);
    return PreservedAnalyses::all();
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
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-koperation-bindings", "1",
      [](PassBuilder &builder) {
        builder.registerPipelineParsingCallback([](StringRef name,
            ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
          if (name == "u-local-bitwise-data") {
            passes.addPass(LocalBitsData()); return true;
          }
          if (name == "u-frame-address-data") {
            passes.addPass(FrameAddressData()); return true;
          }
          if (name == "ebpfos-percpu-storage") {
            passes.addPass(CpuStorage()); return true;
          }
          if (name == "ebpfos-complete-koperation-bindings") {
            passes.addPass(Bind(true)); return true;
          }
          if (name != "ebpfos-koperation-bindings") return false;
          passes.addPass(Bind()); return true;
        });
      }};
}
