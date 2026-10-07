// Read-only evidence: surviving instructions attributed to inlined source bodies.
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include <map>
#include <string>
#include <utility>
using namespace llvm;

int main(int argc, char **argv) {
  bool graph = argc == 3 && StringRef(argv[1]) == "--graph";
  bool data = argc == 3 && StringRef(argv[1]) == "--data";
  bool names = argc == 3 && StringRef(argv[1]) == "--names";
  if (argc != 2 && !graph && !data && !names) {
    errs() << "usage: inlined-bodies [--graph|--data|--names] final.bc\n";
    return 1;
  }
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(argv[graph || data || names ? 2 : 1], error, context);
  if (!module) { error.print(argv[0], errs()); return 1; }
  if (names) {
    // LLVM emits FUNC names from source debug names, which can differ from
    // LTO-renamed symbols. No suffix guessing or merging of distinct bodies.
    std::map<std::string, std::string> symbols;
    for (const Function &function : *module) {
      if (function.isDeclaration()) continue;
      auto *scope = function.getSubprogram();
      if (!scope || scope->getName().empty()) {
        errs() << "missing function debug name: " << function.getName() << '\n';
        return 1;
      }
      auto added = symbols.emplace(scope->getName().str(), function.getName().str());
      if (!added.second) {
        errs() << "ambiguous function debug name: " << scope->getName() << '\n';
        return 1;
      }
    }
    outs() << "symbol\tbtf_name\n";
    for (const auto &entry : symbols) outs() << entry.second << '\t' << entry.first << '\n';
    return 0;
  }
  if (data) {
    outs() << "symbol\tconstant\n";
    for (const GlobalVariable &global : module->globals())
      if (global.hasInitializer())
        outs() << global.getName() << '\t' << global.isConstant() << '\n';
    return 0;
  }
  if (graph) {
    outs() << "caller\tcallee\tkind\n";
    for (const Function &function : *module) {
      if (function.isDeclaration()) continue;
      outs() << function.getName() << "\t\tdefinition\n";
      for (const BasicBlock &block : function)
        for (const Instruction &instruction : block)
          if (const auto *call = dyn_cast<CallBase>(&instruction)) {
            const Value *target = call->getCalledOperand()->stripPointerCastsAndAliases();
            const auto *callee = dyn_cast<Function>(target);
            if (callee && callee->isIntrinsic()) continue;
            outs() << function.getName() << '\t';
            if (callee) outs() << callee->getName();
            outs() << '\t' << (callee ? "direct" : call->isInlineAsm()
                                                     ? "inline_assembly" : "indirect") << '\n';
          }
    }
    return 0;
  }
  std::map<std::pair<std::string, std::string>, unsigned> counts;
  for (const Function &function : *module)
    for (const BasicBlock &block : function)
      for (const Instruction &instruction : block) {
        // Debug intrinsics alone do not establish surviving source execution.
        if (isa<DbgInfoIntrinsic>(instruction)) continue;
        const DILocation *location = instruction.getDebugLoc().get();
        while (location && location->getInlinedAt()) {
          const DISubprogram *body = location->getScope()->getSubprogram();
          if (body) {
            StringRef name = body->getLinkageName();
            if (name.empty()) name = body->getName();
            ++counts[{function.getName().str(), name.str()}];
          }
          location = location->getInlinedAt();
        }
      }
  outs() << "containing_function\tinlined_source\tinstructions\n";
  for (const auto &record : counts)
    outs() << record.first.first << '\t' << record.first.second << '\t'
           << record.second << '\n';
}
