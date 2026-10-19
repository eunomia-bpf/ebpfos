// SPDX-License-Identifier: GPL-2.0-only
// Exercise LLVM's actual compatibility rule; no source/IR-text matching.
#include "closure_asm_pass.cpp"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/TargetParser/Triple.h"
using namespace llvm;

static void require(bool condition, StringRef message) {
  if (!condition) report_fatal_error(message);
}

int main() {
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseAssemblyString(R"IR(
    target triple = "bpf"
    define ptr @source(ptr %p) #0 {
      %v = load volatile ptr, ptr %p, align 8
      ret ptr %v
    }
    define ptr @fixture(ptr %p) #1 {
      %v = call ptr @source(ptr %p)
      ret ptr %v
    }
    define i32 @other() #2 { ret i32 9 }
    attributes #0 = { noredzone null_pointer_is_valid "no-builtin-wcslen" }
    attributes #1 = { noinline null_pointer_is_valid }
    attributes #2 = { "no-builtin-memcmp" }
  )IR", diagnostic, context);
  require(bool(module), "fixture parsing failed");
  auto *source = module->getFunction("source");
  auto *fixture = module->getFunction("fixture");
  TargetLibraryInfoImpl library(Triple(module->getTargetTriple()));
  auto compatible = [&]() {
    return TargetLibraryInfo(library, fixture).areInlineCompatible(
        TargetLibraryInfo(library, source), false);
  };
  require(!compatible(), "control failed to reproduce library mismatch");
  SmallVector<Instruction *, 8> originalInstructions;
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function))
      originalInstructions.push_back(&instruction);
  ModuleAnalysisManager manager;
  ClosureAsm().run(*module, manager);
  require(!source->hasFnAttribute(Attribute::NoRedZone),
          "x86 codegen attribute remains on BPF clone");
  require(source->hasFnAttribute(Attribute::NullPointerIsValid),
          "source null semantics lost");
  ClosureInlineContext pass;
  pass.run(*module, manager);
  require(compatible(), "LLVM still rejects library assumptions");
  for (Function &function : *module) {
    require(function.hasFnAttribute("no-builtin-wcslen") &&
            function.hasFnAttribute("no-builtin-memcmp"),
            "source library restriction lost");
  }
  require(fixture->hasFnAttribute(Attribute::NoInline),
          "explicit caller noinline removed");
  require(!source->hasFnAttribute(Attribute::AlwaysInline),
          "ordinary optimization was replaced by forced inlining");
  require(cast<LoadInst>(&source->getEntryBlock().front())->isVolatile(),
          "source volatile load changed");
  SmallVector<Instruction *, 8> currentInstructions;
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function))
      currentInstructions.push_back(&instruction);
  require(originalInstructions == currentInstructions,
          "context normalization rewrote source instructions");
  require(pass.run(*module, manager).areAllPreserved(),
          "context pass is not idempotent");
  // A component containing a fully disabled builtin context must keep it.
  module->getFunction("other")->addFnAttr("no-builtins");
  pass.run(*module, manager);
  require(compatible(), "full source builtin exclusion is not compatible");
  for (Function &function : *module)
    require(function.hasFnAttribute("no-builtins"),
            "full source builtin restriction lost");
  require(!verifyModule(*module, &errs()), "invalid normalized LLVM module");
  // The production binder runs before this diagnostic. Preserve its actual
  // proof-call bytes while still processing a source compiler barrier. The
  // empty barrier stays as inline assembly to retain compiler ordering.
  Module bound("bound source instruction", context);
  auto *entry = Function::Create(FunctionType::get(Type::getInt64Ty(context),
      false), GlobalValue::ExternalLinkage, "entry", bound);
  IRBuilder<> builder(BasicBlock::Create(context, "entry", entry));
  auto *operation = cast<CallInst>(koperation_data::emitKoperation(
      builder, 91, 0, {}, 64));
  auto *assembly = cast<InlineAsm>(operation->getCalledOperand());
  std::string bytes = assembly->getAsmString();
  auto *barrierType = FunctionType::get(builder.getVoidTy(), false);
  builder.CreateCall(barrierType, InlineAsm::get(barrierType, "", "~{memory}", true));
  builder.CreateRet(operation);
  ClosureAsm().run(bound, manager);
  unsigned remainingAssembly = 0;
  for (Instruction &instruction : instructions(entry))
    if (auto *call = dyn_cast<CallBase>(&instruction))
      remainingAssembly += call->isInlineAsm();
  require(remainingAssembly == 2 && operation->getParent() &&
          ebpfos::koperationFunction(*operation) == 91 &&
          cast<InlineAsm>(operation->getCalledOperand())->getAsmString() == bytes,
          "bound proof call or source compiler barrier changed");
  require(!verifyModule(bound, &errs()), "invalid bound instruction module");
  outs() << "PASS actual LLVM compatibility, source instructions/volatile/null "
            "semantics, explicit noinline, conservative restrictions, idempotence, "
            "bound instruction preservation\n";
}
