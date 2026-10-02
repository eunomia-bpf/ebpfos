// SPDX-License-Identifier: GPL-2.0
/* Lower x86 cycle-counter imports before retargeting the linked IR to BPF. */
#include "llvm/ADT/STLExtras.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"

using namespace llvm;

static int tscKind(const InlineAsm &assembly, const CallBase &call) {
  if (!assembly.hasSideEffects() || call.arg_size() ||
      !isa<CallInst>(call) || !call.getType()->isStructTy() ||
      call.getType()->getStructNumElements() != 2 ||
      !call.getType()->getStructElementType(0)->isIntegerTy(64) ||
      !call.getType()->getStructElementType(1)->isIntegerTy(64))
    return -1;
  StringRef asmText = assembly.getAsmString();
  StringRef constraints = assembly.getConstraintString();
  if (asmText == "rdtsc" &&
      constraints == "={ax},={dx},~{dirflag},~{fpsr},~{flags}")
    return 0;
  if (constraints == "={ax},={dx},~{ecx},~{dirflag},~{fpsr},~{flags}" &&
      asmText.starts_with("# ALT: oldinstr\n771:\n\t# ALT: oldinstr") &&
      asmText.contains("\n\trdtsc\n") &&
      asmText.contains("\n\tlfence; rdtsc\n") &&
      asmText.contains("\n\trdtscp\n") &&
      asmText.contains(".altinstructions"))
    return 1;
  return -1;
}

static int alternativeMoveFeature(const InlineAsm &assembly, const CallBase &call) {
  if (!assembly.hasSideEffects() || !isa<CallInst>(call) ||
      call.arg_size() != 3 || !call.getType()->isIntegerTy(64) ||
      !call.getArgOperand(0)->getType()->isIntegerTy(32) ||
      !call.getArgOperand(1)->getType()->isIntegerTy(64) ||
      !call.getArgOperand(2)->getType()->isIntegerTy(64) ||
      assembly.getConstraintString() !=
          "=r,i,i,i,~{dirflag},~{fpsr},~{flags}")
    return -1;
  StringRef text = assembly.getAsmString();
  if (!text.starts_with("# ALT: oldinstr\n771:\n\tmovq $2,$0\n") ||
      !text.contains("# ALT: replacement\n774:\n\tmovq $3,$0\n") ||
      !text.contains(".altinstructions"))
    return -1;
  size_t marker = text.find(".4byte (");
  if (marker == StringRef::npos) return -1;
  StringRef rest = text.drop_front(marker + 8);
  size_t end = rest.find(')');
  if (end == StringRef::npos) return -1;
  StringRef expression = rest.take_front(end).trim();
  auto [word, bit] = expression.split('+');
  auto [wordNumber, width] = word.trim().split('*');
  unsigned w, b, stride;
  if (wordNumber.trim().getAsInteger(10, w) ||
      width.trim().getAsInteger(10, stride) || stride != 32 ||
      bit.trim().getAsInteger(10, b) || b >= 32 || w > 255)
    return -1;
  return static_cast<int>(w * 32 + b);
}

namespace {
static void describeImports(Module &module) {
  NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("machine imports require BTF debug metadata");
  DIBuilder debug(module, true);
  DIFile *file = unit->getFile();
  DIType *u32 = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  DIType *u64 = debug.createBasicType("unsigned long long", 64,
                                       dwarf::DW_ATE_unsigned);
  auto describe = [&](StringRef name, ArrayRef<Metadata *> types) {
    Function *function = module.getFunction(name);
    if (!function || function->getSubprogram()) return;
    auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
    function->setSubprogram(debug.createFunction(
        file, name, name, file, 0, type, 0, DINode::FlagPrototyped,
        DISubprogram::SPFlagOptimized));
  };
  describe("bpf_ebpfos_effect_tsc", {u64, u32});
  describe("bpf_ebpfos_effect_cpu_feature", {u32, u32});
  debug.finalize();
}

struct MachineImports : PassInfoMixin<MachineImports> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : make_early_inc_range(block)) {
          auto *call = dyn_cast<CallBase>(&instruction);
          auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
          if (!assembly) continue;
          int feature = alternativeMoveFeature(*assembly, *call);
          if (feature >= 0) {
            IRBuilder<> builder(call);
            FunctionCallee effect = module.getOrInsertFunction(
                "bpf_ebpfos_effect_cpu_feature",
                FunctionType::get(builder.getInt32Ty(), {builder.getInt32Ty()}, false));
            cast<Function>(effect.getCallee())->setSection(".ksyms");
            Value *enabled = builder.CreateCall(effect, {builder.getInt32(feature)});
            Value *result = builder.CreateSelect(
                builder.CreateICmpNE(enabled, builder.getInt32(0)),
                call->getArgOperand(2), call->getArgOperand(1));
            call->replaceAllUsesWith(result);
            call->eraseFromParent();
            changed = true;
            continue;
          }
          int ordered = tscKind(*assembly, *call);
          if (ordered < 0) continue;
          IRBuilder<> builder(call);
          FunctionCallee effect = module.getOrInsertFunction(
              "bpf_ebpfos_effect_tsc",
              FunctionType::get(builder.getInt64Ty(), {builder.getInt32Ty()}, false));
          cast<Function>(effect.getCallee())->setSection(".ksyms");
          Value *cycles = builder.CreateCall(effect, {builder.getInt32(ordered)});
          Value *low = builder.CreateZExt(
              builder.CreateTrunc(cycles, builder.getInt32Ty()), builder.getInt64Ty());
          Value *high = builder.CreateLShr(cycles, builder.getInt64(32));
          Value *result = builder.CreateInsertValue(PoisonValue::get(call->getType()), low, 0);
          result = builder.CreateInsertValue(result, high, 1);
          call->replaceAllUsesWith(result);
          call->eraseFromParent();
          changed = true;
        }
    if (changed) describeImports(module);
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-machine-imports", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "u-machine-imports") return false;
                  passes.addPass(MachineImports());
                  return true;
                });
          }};
}
