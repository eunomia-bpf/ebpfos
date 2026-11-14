// SPDX-License-Identifier: GPL-2.0-only
// Interpret x86 metadata-only sections before the instruction lifter runs.
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Metadata.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"
#include <cstdlib>
#include <string>

using namespace llvm;

namespace {

// .smp_locks names an x86 boot-time patch site; the lock instruction remains
// executable. .discard.* carries objtool/annotation data, not instructions.
static bool metadataSection(StringRef statement) {
  statement = statement.trim();
  if (!statement.consume_front(".pushsection")) return false;
  statement = statement.ltrim();
  return statement.starts_with(".smp_locks") ||
         statement.starts_with(".discard.");
}

static std::string withoutMetadataSections(StringRef assembly) {
  // Linux patches these instructions at boot. Keep every associated section
  // and label for the existing NativeSequence transport, including aux data.
  if (assembly.contains(".altinstructions")) return assembly.str();
  if (!assembly.contains(".smp_locks") && !assembly.contains(".discard."))
    return assembly.str();
  std::string out;
  SmallVector<bool, 4> sectionStack;
  bool discard = false;
  size_t cursor = 0;
  while (cursor < assembly.size()) {
    size_t end = assembly.find_first_of(";\n", cursor);
    if (end == StringRef::npos) end = assembly.size();
    StringRef piece = assembly.slice(cursor, end);
    char separator = end < assembly.size() ? assembly[end] : '\0';
    StringRef statement = piece.trim();
    // A label before a same-line annotation still belongs to the text.
    size_t colon = statement.find(':');
    bool keptLabel = colon != StringRef::npos &&
        statement.take_front(colon).trim().find_first_not_of(
            "0123456789") == StringRef::npos;
    if (keptLabel) {
      if (!discard) {
        out += piece.take_front(piece.find(':') + 1).str();
        out += ' ';
      }
      statement = statement.drop_front(colon + 1).trim();
    }
    if (metadataSection(statement)) {
      sectionStack.push_back(discard);
      discard = true;
    } else if (statement.starts_with(".pushsection")) {
      sectionStack.push_back(discard);
      if (!discard) { out += piece.str(); if (separator) out += separator; }
    } else if (statement.starts_with(".popsection") && !sectionStack.empty()) {
      bool wasDiscard = discard;
      discard = sectionStack.pop_back_val();
      if (!wasDiscard) { out += piece.str(); if (separator) out += separator; }
    } else if (!discard) {
      // Preserve the executable text verbatim, including separators.
      out += keptLabel ? statement.str() : piece.str();
      if (separator) out += separator;
    }
    cursor = end + (separator != '\0');
  }
  // An unmatched section must remain untouched; dropping it could change
  // following module assembly and is therefore not a valid interpretation.
  return sectionStack.empty() ? out : assembly.str();
}

struct SectionConventions : PassInfoMixin<SectionConventions> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    bool changed = false;
    unsigned exceptionLoads = 0;
    bool early = std::getenv("U_SECTION_EARLY") != nullptr;
    std::string moduleAsm = early ? module.getModuleInlineAsm() :
        withoutMetadataSections(module.getModuleInlineAsm());
    if (moduleAsm != module.getModuleInlineAsm()) {
      module.setModuleInlineAsm(moduleAsm);
      changed = true;
    }
    for (Function &function : module)
      for (BasicBlock &block : function)
        for (Instruction &instruction : make_early_inc_range(block)) {
          auto *call = dyn_cast<CallBase>(&instruction);
          if (!call) continue;
          auto *old = dyn_cast<InlineAsm>(call->getCalledOperand());
          if (!old) continue;
          if (early) continue;
          std::string body = withoutMetadataSections(old->getAsmString());
          if (body == old->getAsmString()) continue;
          // Preserve the original annotation key for existing source idioms.
          call->setMetadata("u.original.asm", MDNode::get(
              module.getContext(), MDString::get(module.getContext(),
                                                  old->getAsmString())));
          call->setCalledOperand(InlineAsm::get(
              old->getFunctionType(), body, old->getConstraintString(),
              old->hasSideEffects(), old->isAlignStack(), old->getDialect(),
              old->canThrow()));
          changed = true;
        }
    if (early) errs() << "U_SECTION_EX_LOWERED=" << exceptionLoads << '\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "u-section-conventions", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &manager,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "u-section-conventions") return false;
                  manager.addPass(SectionConventions());
                  return true;
                });
          }};
}
