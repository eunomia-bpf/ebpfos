// SPDX-License-Identifier: GPL-2.0-only
#include LOADED_WORD_HEADER
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;

int main(int argc, char **argv) {
  if (argc != 3) return 2;
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[1], error, context);
  if (!module) return 3;
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    bool inferred = function.getName().starts_with("inferred_");
    bool explicitTrusted = function.getName() == "explicit_trusted";
    if (inferred || explicitTrusted) {
      auto *scope = function.getSubprogram();
      DenseMap<DILocalVariable *, DILocalVariable *> replacements;
      SmallVector<Metadata *, 8> nodes;
      auto replace = [&](DILocalVariable *variable) {
        if (variable->getScope() != scope || variable->getArg() != 1) return variable;
        auto [found, inserted] = replacements.try_emplace(variable, nullptr);
        if (inserted) {
          SmallVector<Metadata *, 2> tags;
          auto tag = [&](StringRef value) {
            tags.push_back(MDTuple::get(context, {
                MDString::get(context, "btf_decl_tag"), MDString::get(context, value)}));
          };
          tag("arg:trusted");
          if (function.getName() == "inferred_nullable") tag("arg:nullable");
          if (function.getName() == "inferred_extra_tag") tag("arg:ctx");
          found->second = DILocalVariable::get(context, scope, variable->getName(),
              variable->getFile(), variable->getLine(), variable->getType(), 1,
              variable->getFlags(), variable->getAlignInBits(), MDTuple::get(context, tags));
        }
        return found->second;
      };
      for (DINode *node : scope->getRetainedNodes())
        nodes.push_back(isa<DILocalVariable>(node) ? replace(cast<DILocalVariable>(node)) : node);
      scope->replaceRetainedNodes(MDTuple::get(context, nodes));
      for (Instruction &instruction : instructions(function)) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction))
          value->setVariable(replace(value->getVariable()));
        for (DPValue &value : instruction.getDbgValueRange())
          value.setVariable(replace(value.getVariable()));
      }
      if (inferred) function.getArg(0)->addAttr(Attribute::get(context, "ebpfos.typed.object"));
    }
    if (function.getName() == "address_word_offset")
      function.getArg(1)->addAttr(Attribute::get(context, "ebpfos.address.word"));
    if (function.getName() == "special_byval")
      function.getArg(0)->addAttr(Attribute::getWithByValType(context, Type::getInt8Ty(context)));
    unsigned selected = 0;
    for (Instruction &instruction : instructions(function))
      if (auto *pointer = dyn_cast<IntToPtrInst>(&instruction)) {
        SmallVector<LoadInst *, 8> reads;
        if (ebpfos::loadedWordReadAddress(*pointer) &&
            ebpfos::chainReads(*pointer, function, reads, true)) selected += reads.size();
      }
    outs() << function.getName() << '\t' << selected << '\n';
  }
  if (verifyModule(*module, &errs())) return 4;
  std::error_code errorCode;
  raw_fd_ostream output(argv[2], errorCode);
  if (errorCode) return 5;
  WriteBitcodeToFile(*module, output);
}
