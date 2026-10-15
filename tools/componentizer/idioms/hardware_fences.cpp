// SPDX-License-Identifier: GPL-2.0-only
// Full x86 source barriers, then verifier-visible BPF full-order exchanges.
#include "../plan/asm_lifter.h"
#include "native_varargs.h"
#include "../native_set/forward_varargs.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Scalar/SROA.h"
using namespace llvm;
namespace {
struct NativeVarargs : PassInfoMixin<NativeVarargs> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    unsigned changed=ebpfos::lowerNativeVarargs(module);
    if(const char *definition=std::getenv("EBPFOS_NATIVE_SET")) {
      auto forwarded=ebpfos::native_set::forwardVariadicCalls(module,ebpfos::native_set::read(definition));
      changed+=forwarded.getInteger("forwarded_calls").value_or(0);
      errs()<<json::Value(std::move(forwarded))<<'\n';
    }
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
void synchronizationEffects(Module &module, SmallPtrSetImpl<Function *> &sync) {
  bool changed;
  do {
    changed = false;
    bool indirect = llvm::any_of(sync, [](Function *f) { return f->hasAddressTaken(); });
    for (Function &function : module) {
      if (sync.contains(&function)) {
        function.removeFnAttr(Attribute::NoSync);
        // The late compiler barriers conservatively clobber memory.
        function.setMemoryEffects(MemoryEffects::unknown());
      }
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallBase>(&instruction);
        if (!call || call->isInlineAsm()) continue;
        auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
        if ((callee && sync.contains(callee)) || (!callee && indirect)) {
          call->removeFnAttr(Attribute::NoSync);
          call->setMemoryEffects(MemoryEffects::unknown());
          changed |= sync.insert(&function).second;
        }
      }
    }
  } while (changed);
}
bool fullBarrierAssembly(const InlineAsm &assembly) {
  if (!assembly.hasSideEffects() || assembly.canThrow() ||
      assembly.getDialect() != InlineAsm::AD_ATT) return false;
  bool memory = false;
  for (const auto &constraint : assembly.ParseConstraints()) {
    if (constraint.Type != InlineAsm::isClobber || constraint.isIndirect ||
        constraint.isMultipleAlternative || constraint.Codes.size() != 1) return false;
    StringRef code = constraint.Codes.front();
    if (code != "{memory}" && code != "{cc}" && code != "{flags}" &&
        code != "{dirflag}" && code != "{fpsr}") return false;
    memory |= code == "{memory}";
  }
  if (!memory) return false;
  std::string expanded;
  if (!asm_lifter::expand(assembly.getAsmString(), {}, expanded)) return false;
  SmallVector<MCInst> code;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!asm_lifter::parse(expanded, code, registers, opcodes, {}, true)) return false;
  bool fence = code.size() == 1 && !code[0].getFlags() &&
      opcodes->getName(code[0].getOpcode()) == "MFENCE" && !code[0].getNumOperands();
  // LLVM 18 carries LOCK as the instruction flag 0x10.
  if (!fence && code.size() == 1 && code[0].getFlags() == 0x10) {
    const MCInst &add = code[0];
    auto reg = [&](unsigned index, StringRef name) {
      auto &value = add.getOperand(index);
      return value.isReg() && StringRef(registers->getName(value.getReg())) == name;
    };
    auto zeroReg = [&](unsigned index) {
      auto &value = add.getOperand(index);
      return value.isReg() && !value.getReg();
    };
    auto imm = [&](unsigned index, int64_t expected) {
      auto &value = add.getOperand(index);
      return value.isImm() && value.getImm() == expected;
    };
    // Linux's scratch-stack full barrier. It changes no bits and exports no
    // flags/address. Other locked memory operations retain their real access.
    fence = add.getNumOperands() == 6 &&
        (opcodes->getName(add.getOpcode()) == "ADD32mi8" ||
         opcodes->getName(add.getOpcode()) == "ADD32mi") &&
        reg(0, "RSP") && imm(1, 1) && zeroReg(2) && imm(3, -4) &&
        zeroReg(4) && imm(5, 0);
  }
  return fence;
}
bool fullBarrier(CallInst &call, DenseMap<const InlineAsm *, bool> &templates) {
  auto *assembly = dyn_cast<InlineAsm>(call.getCalledOperand());
  if (!assembly || !call.getType()->isVoidTy() || call.arg_size() ||
      call.isMustTailCall() || call.getNumOperandBundles()) return false;
  auto found = templates.find(assembly);
  if (found == templates.end())
    found = templates.try_emplace(assembly, fullBarrierAssembly(*assembly)).first;
  if (!found->second) return false;
  IRBuilder<> builder(&call);
  builder.SetCurrentDebugLocation(call.getDebugLoc());
  builder.CreateFence(AtomicOrdering::SequentiallyConsistent);
  call.getFunction()->removeFnAttr(Attribute::NoSync);
  call.eraseFromParent();
  return true;
}
struct HardwareFences : PassInfoMixin<HardwareFences> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    if (Triple(module.getTargetTriple()).getArch() != Triple::x86_64)
      return PreservedAnalyses::all();
    SmallVector<CallInst *> calls;
    unsigned functions = 0;
    for (Function &function : module) {
      functions += !function.isDeclaration();
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction))
          if (call->isInlineAsm()) calls.push_back(call);
    }
    unsigned count = 0;
    DenseMap<const InlineAsm *, bool> templates;
    SmallPtrSet<Function *, 16> sync;
    for (CallInst *call : calls) {
      Function *function = call->getFunction();
      std::string name = call->getFunction()->getName().str();
      if (fullBarrier(*call, templates)) {
        sync.insert(function);
        ++count;
        errs() << "hardware_full_fence " << name << '\n';
      }
    }
    synchronizationEffects(module, sync);
    errs() << "hardware_full_fences lowered=" << count
           << " decoded_templates=" << templates.size()
           << " functions_scanned=" << functions << '\n';
    return count ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
struct BPFFences : PassInfoMixin<BPFFences> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &analyses) {
    SmallPtrSet<Function *, 16> listFunctions;
    unsigned lists = ebpfos::lowerVaListCopies(module, listFunctions);
    if (lists) {
      // Promote local list fields to SSA before SelectionDAG can combine two
      // adjacent 32-bit copies back into an opaque 64-bit stack spill.
      auto &functions = analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
      for (Function *function : listFunctions) {
        SROAPass(SROAOptions::ModifyCFG).run(*function, functions);
        functions.invalidate(*function, PreservedAnalyses::none());
      }
    }
    SmallVector<FenceInst *> fences;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *fence = dyn_cast<FenceInst>(&instruction))
          if (fence->getOrdering() == AtomicOrdering::SequentiallyConsistent &&
              fence->getSyncScopeID() == SyncScope::System) fences.push_back(fence);
    SmallPtrSet<Function *, 16> sync;
    DenseMap<Function *, AllocaInst *> scratch;
    DenseMap<Function *, unsigned> counts;
    for (FenceInst *fence : fences) {
      Function &function = *fence->getFunction();
      auto *&word = scratch[&function];
      if (!word) {
        IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
        word = entry.CreateAlloca(entry.getInt32Ty(), nullptr, "fence.scratch");
        word->setAlignment(Align(4));
        entry.CreateStore(entry.getInt32(0), word)->setAlignment(Align(4));
      }
      IRBuilder<> builder(fence);
      builder.SetCurrentDebugLocation(fence->getDebugLoc());
      auto *barrier = InlineAsm::get(FunctionType::get(builder.getVoidTy(), false),
                                    "", "~{memory}", true);
      // Keep the full compiler clobber through instruction selection, as well
      // as the native full-order exchange. Run this pass after IR optimization.
      builder.CreateCall(barrier);
      // XCHG remains the fetching, full-order BPF operation even if its result
      // dies. ADD with a dead result can become a relaxed non-fetching opcode.
      builder.CreateAtomicRMW(AtomicRMWInst::Xchg, word, builder.getInt32(0),
                              Align(4), AtomicOrdering::SequentiallyConsistent);
      builder.CreateCall(barrier);
      sync.insert(&function);
      ++counts[&function];
      fence->eraseFromParent();
    }
    synchronizationEffects(module, sync);
    for (Function &function : module)
      if (counts.count(&function))
        errs() << "bpf_full_fence_function " << function.getName()
               << " sites=" << counts[&function] << " scratch_bytes=4\n";
    errs() << "bpf_full_fences lowered=" << fences.size()
           << " functions=" << scratch.size()
           << " scratch_bytes=" << 4 * scratch.size() << '\n';
    return fences.empty() && !lists ? PreservedAnalyses::all() : PreservedAnalyses::none();
  }
};
} // namespace
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "hardware-fences", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name,
          ModulePassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
        if (name == "ebpfos-hardware-fences") {
          manager.addPass(NativeVarargs());
          manager.addPass(HardwareFences());
        }
        else if (name == "ebpfos-native-varargs") manager.addPass(NativeVarargs());
        else if (name == "ebpfos-bpf-fences") manager.addPass(BPFFences());
        else return false;
        return true;
      });
    }};
}
