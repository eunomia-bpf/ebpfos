// SPDX-License-Identifier: GPL-2.0-only
// Describe generated ABI parameters so LLVM emits valid defined-function BTF.
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallBitVector.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/PassManager.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/raw_ostream.h"

using namespace llvm;
namespace {
// A callable's linkage is local metadata. Map its scope tree and inline
// locations without cloning recursive source types or compile units, and
// without remapping (or losing) the SSA operands of debug intrinsics.
class LocalScopes {
  DISubprogram *old;
  LLVMContext &context;
  DenseMap<Metadata *, Metadata *> mapped;
public:
  LocalScopes(DISubprogram *source, DISubprogram *replacement)
      : old(source), context(source->getContext()) { mapped[source] = replacement; }
  Metadata *map(Metadata *node) {
    if (!node) return nullptr;
    auto found = mapped.find(node);
    if (found != mapped.end()) return found->second;
    Metadata *result = node;
    if (auto *block = dyn_cast<DILexicalBlock>(node)) {
      if (block->getSubprogram() == old)
        result = DILexicalBlock::getDistinct(context,
            cast<DILocalScope>(map(block->getScope())), block->getFile(),
            block->getLine(), block->getColumn());
    } else if (auto *file = dyn_cast<DILexicalBlockFile>(node)) {
      if (file->getSubprogram() == old)
        result = DILexicalBlockFile::getDistinct(context,
            cast<DILocalScope>(map(file->getScope())), file->getFile(),
            file->getDiscriminator());
    } else if (auto *location = dyn_cast<DILocation>(node)) {
      auto *scope = cast<DILocalScope>(map(location->getScope()));
      auto *inlined = cast_or_null<DILocation>(map(location->getInlinedAt()));
      if (scope != location->getScope() || inlined != location->getInlinedAt())
        result = DILocation::get(context, location->getLine(), location->getColumn(),
                                scope, inlined, location->isImplicitCode());
    } else if (auto *variable = dyn_cast<DILocalVariable>(node)) {
      auto *scope = cast<DILocalScope>(map(variable->getScope()));
      if (scope != variable->getScope())
        result = DILocalVariable::get(context, scope, variable->getName(),
            variable->getFile(), variable->getLine(), variable->getType(),
            variable->getArg(), variable->getFlags(), variable->getAlignInBits(),
            variable->getAnnotations());
    } else if (auto *label = dyn_cast<DILabel>(node)) {
      auto *scope = cast<DILocalScope>(map(label->getScope()));
      if (scope != label->getScope())
        result = DILabel::get(context, scope, label->getName(), label->getFile(),
                              label->getLine());
    } else if (auto *tuple = dyn_cast<MDTuple>(node)) {
      // Loop attachments contain source locations and can refer to themselves.
      // Cache the replacement before descending; source DI types remain shared.
      SmallVector<Metadata *, 8> operands;
      for (const MDOperand &operand : tuple->operands())
        operands.push_back(operand.get());
      auto *replacement = MDTuple::getDistinct(context, operands);
      mapped[node] = replacement;
      for (unsigned index = 0; index < operands.size(); ++index)
        replacement->replaceOperandWith(index, map(operands[index]));
      result = replacement;
    }
    mapped[node] = result;
    return result;
  }
};
struct AbiDebug : PassInfoMixin<AbiDebug> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    DIBuilder debug(module, true);
    bool changed = false;
    for (Function &function : module) {
      DISubprogram *scope = function.getSubprogram();
      if (function.isDeclaration() || !scope || !scope->getType()) continue;
      // Internalization changes the callable interface. BTF must describe
      // actual private subprograms as static and real exports as global.
      // A source-level flag left on an internalized helper is not its ABI.
      if (scope->isLocalToUnit() != function.hasLocalLinkage()) {
        auto flags = DISubprogram::DISPFlags(
            function.hasLocalLinkage() ?
                scope->getSPFlags() | DISubprogram::SPFlagLocalToUnit :
                scope->getSPFlags() & ~DISubprogram::SPFlagLocalToUnit);
        auto *revised = DISubprogram::getDistinct(
            module.getContext(), scope->getScope(), scope->getName(),
            scope->getLinkageName(), scope->getFile(), scope->getLine(),
            scope->getType(), scope->getScopeLine(), scope->getContainingType(),
            scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
            flags, scope->getUnit(), scope->getTemplateParams(),
            scope->getDeclaration(), nullptr, scope->getThrownTypes(),
            scope->getAnnotations(), scope->getTargetFuncName());
        LocalScopes scopes(scope, revised);
        SmallVector<Metadata *, 8> retained;
        for (DINode *node : scope->getRetainedNodes())
          retained.push_back(scopes.map(node));
        revised->replaceRetainedNodes(MDTuple::get(module.getContext(), retained));
        for (Instruction &instruction : instructions(function)) {
          if (auto location = instruction.getDebugLoc())
            instruction.setDebugLoc(DebugLoc(cast<DILocation>(scopes.map(location.get()))));
          if (auto *loop = instruction.getMetadata(LLVMContext::MD_loop))
            instruction.setMetadata(LLVMContext::MD_loop, cast<MDNode>(scopes.map(loop)));
          if (auto *variable = dyn_cast<DbgVariableIntrinsic>(&instruction))
            variable->setVariable(cast<DILocalVariable>(scopes.map(variable->getVariable())));
          else if (auto *label = dyn_cast<DbgLabelInst>(&instruction))
            label->setArgOperand(0, MetadataAsValue::get(
                module.getContext(), scopes.map(label->getLabel())));
        }
        function.setSubprogram(revised);
        scope = revised;
        errs() << "abi_debug_linkage\t" << function.getName() << '\t'
               << (function.hasLocalLinkage() ? "static" : "global") << '\n';
        changed = true;
      }
      auto types = scope->getType()->getTypeArray();
      if (types.size() != function.arg_size() + 1) continue;
      SmallBitVector named(function.arg_size());
      SmallVector<Metadata *, 8> retained;
      for (DINode *node : scope->getRetainedNodes()) {
        retained.push_back(node);
        if (auto *variable = dyn_cast<DILocalVariable>(node)) {
          unsigned index = variable->getArg();
          if (index && index <= named.size() && !variable->getName().empty())
            named.set(index - 1);
        }
      }
      for (Instruction &instruction : instructions(function))
        if (auto *description = dyn_cast<DbgVariableIntrinsic>(&instruction)) {
          DILocalVariable *variable = description->getVariable();
          unsigned index = variable->getArg();
          if (variable->getScope() == scope && index && index <= named.size() &&
              !variable->getName().empty()) named.set(index - 1);
        }
      for (Argument &argument : function.args()) {
        unsigned index = argument.getArgNo();
        if (named[index]) continue;
        auto *type = dyn_cast_or_null<DIType>(types[index + 1]);
        // ABI lowering must supply the real type. Names cannot repair an
        // absent prototype, and must not invent pointer authority.
        if (!type) continue;
        auto *variable = debug.createParameterVariable(
            scope, "ebpfos_arg" + std::to_string(index + 1), index + 1,
            scope->getFile(), scope->getLine(), type, true);
        // LLVM's BTF emitter uses retained parameter descriptions. DIBuilder
        // does not append to a subprogram's already finalized retainedNodes.
        retained.push_back(variable);
        scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
        debug.insertDbgValueIntrinsic(
            &argument, variable, debug.createExpression(),
            DILocation::get(module.getContext(), scope->getLine(), 0, scope),
            &*function.getEntryBlock().getFirstInsertionPt());
        errs() << "abi_debug_parameter\t" << function.getName() << '\t'
               << index + 1 << '\n';
        changed = true;
      }
    }
    debug.finalize();
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-abi-debug", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "ebpfos-abi-debug") return false;
                  passes.addPass(AbiDebug());
                  return true;
                });
          }};
}
