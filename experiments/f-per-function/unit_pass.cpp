// SPDX-License-Identifier: GPL-2.0
// Diagnostic extraction only: no Linux body or BPF instruction is rewritten.
#include "llvm/IR/IRBuilder.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Transforms/IPO/ExtractGV.h"
#include "llvm/Transforms/Utils/Local.h"

#include <cstdlib>
#include <fstream>
#include <functional>
#include <optional>
#include <string>
#include <vector>

using namespace llvm;

namespace {
std::optional<unsigned> waitSlot(Value *queue) {
  auto *gep = dyn_cast<GetElementPtrInst>(queue->stripPointerCasts());
  if (!gep || gep->getNumIndices() != 2) return std::nullopt;
  auto *record = dyn_cast<StructType>(gep->getSourceElementType());
  auto *head = dyn_cast<StructType>(gep->getResultElementType());
  auto *field = dyn_cast<ConstantInt>(gep->getOperand(2));
  if (!record || !head || !head->hasName() ||
      head->getName() != "struct.wait_queue_head" || !field ||
      !isa<ConstantInt>(gep->getOperand(1)) ||
      !cast<ConstantInt>(gep->getOperand(1))->isZero() ||
      field->getZExtValue() >= record->getNumElements())
    return std::nullopt;
  unsigned slot = 0;
  for (unsigned i = 0; i < field->getZExtValue(); ++i)
    if (record->getElementType(i) == head) ++slot;
  return slot;
}

void routePollCallbacks(Module &module) {
  LLVMContext &ctx = module.getContext();
  Type *i32 = Type::getInt32Ty(ctx);
  Type *i64 = Type::getInt64Ty(ctx);
  SmallVector<std::pair<CallInst *, unsigned>, 8> sites;
  for (Function &function : module) {
    if (function.isDeclaration() || function.arg_size() < 2) continue;
    for (Instruction &instruction : instructions(function)) {
      auto *call = dyn_cast<CallInst>(&instruction);
      if (!call || call->getCalledFunction() || call->arg_size() != 3 ||
          !call->getType()->isVoidTy() ||
          call->getArgOperand(0) != function.getArg(0) ||
          call->getArgOperand(2) != function.getArg(1))
        continue;
      auto *callback = dyn_cast<LoadInst>(call->getCalledOperand());
      if (!callback || callback->getPointerOperand()->stripPointerCasts() !=
                           call->getArgOperand(2)->stripPointerCasts())
        continue;
      if (auto slot = waitSlot(call->getArgOperand(1)))
        sites.emplace_back(call, *slot);
    }
  }
  if (sites.empty()) return;
  FunctionCallee current = module.getOrInsertFunction(
      "bpf_ebpfos_effect_current_handle", i64);
  FunctionCallee poll = module.getOrInsertFunction(
      "bpf_ebpfos_effect_poll", i32, i64, i32);
  cast<Function>(current.getCallee())->setSection(".ksyms");
  Function *pollFunction = cast<Function>(poll.getCallee());
  pollFunction->setSection(".ksyms");
  if (!pollFunction->getSubprogram()) {
    auto *source = sites.front().first->getFunction()->getSubprogram();
    if (source) {
      auto *file = source->getFile();
      auto *integer = DIBasicType::get(ctx, dwarf::DW_TAG_base_type,
                                      "int", 32, 32, dwarf::DW_ATE_signed,
                                      DINode::FlagZero);
      auto *handle = DIBasicType::get(ctx, dwarf::DW_TAG_base_type,
                                     "unsigned long", 64, 64,
                                     dwarf::DW_ATE_unsigned, DINode::FlagZero);
      auto *slot = DIBasicType::get(ctx, dwarf::DW_TAG_base_type,
                                   "unsigned int", 32, 32,
                                   dwarf::DW_ATE_unsigned, DINode::FlagZero);
      auto *signature = DISubroutineType::get(
          ctx, DINode::FlagPrototyped, 0,
          MDTuple::get(ctx, {integer, handle, slot}));
      pollFunction->setSubprogram(DISubprogram::get(
          ctx, file, pollFunction->getName(), pollFunction->getName(), file,
          0, signature, 0, nullptr, 0, 0, DINode::FlagPrototyped,
          DISubprogram::SPFlagOptimized, nullptr));
    }
  }
  for (auto [call, slot] : sites) {
    auto *callback = cast<LoadInst>(call->getCalledOperand());
    IRBuilder<> builder(call);
    Value *handle = builder.CreateCall(current);
    CallInst *routed = builder.CreateCall(
        poll, {handle, ConstantInt::get(i32, slot)});
    routed->setDebugLoc(call->getDebugLoc());
    call->eraseFromParent();
    // The L1 effect calls poll_wait with the original scoped table, which
    // checks _qproc itself. Keep the table-null guard, but discard its now
    // redundant callback-null guard and callback load.
    SmallVector<Instruction *, 4> guards;
    for (User *user : callback->users()) {
      auto *cmp = dyn_cast<ICmpInst>(user);
      if (!cmp || !cmp->isEquality() ||
          !(isa<ConstantPointerNull>(cmp->getOperand(0)) ||
            isa<ConstantPointerNull>(cmp->getOperand(1))))
        continue;
      cmp->replaceAllUsesWith(ConstantInt::get(
          cmp->getType(), cmp->getPredicate() == CmpInst::ICMP_NE));
      guards.push_back(cmp);
    }
    for (Instruction *guard : guards) guard->eraseFromParent();
    RecursivelyDeleteTriviallyDeadInstructions(callback);
  }
  errs() << "F: routed " << sites.size() << " typed poll callbacks\n";
}

bool hasParameterTag(const DILocalVariable *variable, StringRef tag) {
  auto *list = dyn_cast_or_null<MDTuple>(variable->getRawAnnotations());
  if (!list) return false;
  for (const MDOperand &annotation : list->operands()) {
    auto *tuple = dyn_cast_or_null<MDTuple>(annotation.get());
    if (!tuple || tuple->getNumOperands() != 2) continue;
    auto *kind = dyn_cast<MDString>(tuple->getOperand(0));
    auto *value = dyn_cast<MDString>(tuple->getOperand(1));
    if (kind && value && kind->getString() == "btf_decl_tag" &&
        value->getString() == tag)
      return true;
  }
  return false;
}

void tagArenaParameters(Function &target) {
  DISubprogram *subprogram = target.getSubprogram();
  if (!subprogram) return;
  LLVMContext &ctx = target.getContext();
  SmallVector<std::pair<DILocalVariable *, DILocalVariable *>, 4> replacements;
  for (DINode *node : subprogram->getRetainedNodes()) {
    auto *variable = dyn_cast<DILocalVariable>(node);
    if (!variable || !variable->getArg() ||
        variable->getArg() > target.arg_size()) continue;
    Type *type = target.getArg(variable->getArg() - 1)->getType();
    if (!type->isPointerTy() || cast<PointerType>(type)->getAddressSpace() != 1 ||
        hasParameterTag(variable, "arg:arena"))
      continue;
    SmallVector<Metadata *, 4> annotations;
    if (auto *list = dyn_cast_or_null<MDTuple>(variable->getRawAnnotations()))
      for (const MDOperand &annotation : list->operands())
        annotations.push_back(annotation.get());
    annotations.push_back(MDTuple::get(
        ctx, {MDString::get(ctx, "btf_decl_tag"),
              MDString::get(ctx, "arg:arena")}));
    auto *replacement = DILocalVariable::get(
        ctx, variable->getScope(), variable->getName(), variable->getFile(),
        variable->getLine(), variable->getType(), variable->getArg(),
        variable->getFlags(), variable->getAlignInBits(),
        MDTuple::get(ctx, annotations));
    replacements.emplace_back(variable, replacement);
  }
  if (replacements.empty()) return;
  SmallVector<Metadata *, 8> retained;
  for (DINode *node : subprogram->getRetainedNodes()) {
    Metadata *value = node;
    for (auto [original, replacement] : replacements)
      if (node == original) value = replacement;
    retained.push_back(value);
  }
  subprogram->replaceRetainedNodes(MDTuple::get(ctx, retained));
  for (Instruction &instruction : instructions(target))
    if (auto *debug = dyn_cast<DbgVariableIntrinsic>(&instruction))
      for (auto [original, replacement] : replacements)
        if (debug->getVariable() == original)
          debug->setVariable(replacement);
}

class UnitPass : public PassInfoMixin<UnitPass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &analyses) {
    const char *mode = std::getenv("F_COMPONENT_MODE");
    const char *name = std::getenv("F_COMPONENT_FUNCTION");
    if (!mode || !name) return PreservedAnalyses::all();
    bool closure = StringRef(mode) == "closure";
    if (!closure && StringRef(mode) != "function") {
      errs() << "F: unknown mode " << mode << '\n';
      return PreservedAnalyses::all();
    }
    Function *target = module.getFunction(name);
    if (!target || target->isDeclaration()) {
      errs() << "F: missing definition " << name << '\n';
      return PreservedAnalyses::all();
    }
    if (std::getenv("F_ROUTE_POLL")) routePollCallbacks(module);
    tagArenaParameters(*target);

    // Preserve the original body behind one global BPF subprogram. A syscall
    // entry probes null/compat roots; an fentry entry obtains argument types
    // from the target's same-image BTF and checks the native call shape.
    target->setLinkage(GlobalValue::ExternalLinkage);
    target->removeFnAttr(Attribute::AlwaysInline);
    target->addFnAttr(Attribute::NoInline);
    LLVMContext &ctx = module.getContext();
    const char *entrySection = std::getenv("F_ENTRY_SECTION");
    bool dualRequested = std::getenv("F_DUAL_ENTRY") &&
                         StringRef(std::getenv("F_DUAL_ENTRY")) == "1";
    bool dualEntry = dualRequested;
    if (dualEntry)
      if (const char *selected = std::getenv("F_DUAL_FUNCTIONS")) {
        std::ifstream names(selected);
        if (!names) report_fatal_error("F_DUAL_FUNCTIONS cannot be read");
        dualEntry = false;
        for (std::string item; std::getline(names, item); )
          if (item == name) {
            dualEntry = true;
            break;
          }
      }
    SmallVector<Function *, 2> entries;
    for (unsigned variant = 0; variant < (dualEntry ? 2U : 1U); ++variant) {
      bool typedEntry = dualEntry ? variant == 1 :
                        !dualRequested && entrySection &&
                        StringRef(entrySection) == "fentry";
      auto *entryTy = FunctionType::get(Type::getInt32Ty(ctx),
                                        {PointerType::get(ctx, 0)}, false);
      StringRef entryName = dualEntry ?
          (typedEntry ? "f_probe_fent" : "f_probe_entry") : "f_probe_entry";
      Function *entry = Function::Create(entryTy, GlobalValue::ExternalLinkage,
                                         entryName, module);
      entries.push_back(entry);
      entry->setSection(typedEntry ? (Twine("fentry/") + name).str() :
                        dualRequested ? "syscall" :
                        entrySection ? entrySection : "socket");
      entry->getArg(0)->setName("ctx");
      if (DISubprogram *original = target->getSubprogram()) {
        auto *integer = DIBasicType::get(ctx, dwarf::DW_TAG_base_type,
                                         "int", 32, 32, dwarf::DW_ATE_signed,
                                         DINode::FlagZero);
        auto *pointer = DIDerivedType::get(
            ctx, dwarf::DW_TAG_pointer_type, "", original->getFile(), 0,
            original->getScope(), nullptr, 64, 64, 0, std::nullopt,
            DINode::FlagZero);
        auto *signature = DISubroutineType::get(
            ctx, DINode::FlagZero, 0, MDTuple::get(ctx, {integer, pointer}));
        entry->setSubprogram(DISubprogram::getDistinct(
            ctx, original->getScope(), entryName, entryName,
            original->getFile(), original->getLine(), signature,
            original->getScopeLine(), nullptr, 0, 0, original->getFlags(),
            DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized,
            original->getUnit()));
        auto *parameter = DILocalVariable::get(
            ctx, entry->getSubprogram(), "ctx", original->getFile(),
            original->getLine(), pointer, 1, DINode::FlagZero, 0, nullptr);
        entry->getSubprogram()->replaceRetainedNodes(
            MDTuple::get(ctx, {parameter}));
      }
      BasicBlock *body = BasicBlock::Create(ctx, "entry", entry);
      IRBuilder<> builder(body);
      if (entry->getSubprogram())
        builder.SetCurrentDebugLocation(DILocation::get(
            ctx, entry->getSubprogram()->getLine(), 1, entry->getSubprogram()));
      SmallVector<Value *, 8> args;
      SmallVector<bool, 8> contextArgs(target->arg_size(), false);
      if (DISubprogram *subprogram = target->getSubprogram())
        for (DINode *node : subprogram->getRetainedNodes())
          if (auto *variable = dyn_cast<DILocalVariable>(node))
            if (variable->getArg() && variable->getArg() <= target->arg_size() &&
                hasParameterTag(variable, "arg:ctx"))
              contextArgs[variable->getArg() - 1] = true;
      unsigned index = 0;
      for (Argument &arg : target->args()) {
        if (typedEntry &&
            (arg.getType()->isPointerTy() ||
             (arg.getType()->isIntegerTy() &&
              cast<IntegerType>(arg.getType())->getBitWidth() <= 64))) {
          Value *slot = builder.CreateConstGEP1_64(builder.getInt64Ty(),
                                                   entry->getArg(0), index);
          Value *word = builder.CreateLoad(builder.getInt64Ty(), slot);
          args.push_back(arg.getType()->isPointerTy() ?
                         builder.CreateIntToPtr(word, arg.getType()) :
                         builder.CreateTruncOrBitCast(word, arg.getType()));
        } else if (contextArgs[index] &&
                   arg.getType() == entry->getArg(0)->getType())
          args.push_back(entry->getArg(0));
        else if (arg.getType()->isPointerTy())
          args.push_back(ConstantPointerNull::get(cast<PointerType>(arg.getType())));
        else
          args.push_back(Constant::getNullValue(arg.getType()));
        ++index;
      }
      builder.CreateCall(target, args);
      builder.CreateRet(ConstantInt::get(Type::getInt32Ty(ctx), 0));
    }

    Constant *licenseBytes = ConstantDataArray::getString(ctx, "GPL");
    auto *license = new GlobalVariable(
        module, licenseBytes->getType(), true, GlobalValue::ExternalLinkage,
        licenseBytes, "f_probe_license");
    license->setSection("license");

    SmallPtrSet<GlobalValue *, 32> seen;
    std::vector<GlobalValue *> keep;
    std::function<void(Value *)> visit = [&](Value *value) {
      value = value->stripPointerCasts();
      if (auto *global = dyn_cast<GlobalValue>(value)) {
        if (!seen.insert(global).second) return;
        if (auto *function = dyn_cast<Function>(global)) {
          if (function->isDeclaration()) return;
          if (function != target && !is_contained(entries, function) && !closure)
            return;
          keep.push_back(function);
          for (Instruction &instruction : instructions(function))
            for (Value *operand : instruction.operands())
              if (isa<GlobalValue>(operand) || isa<Constant>(operand))
                visit(operand);
        } else if (auto *variable = dyn_cast<GlobalVariable>(global)) {
          keep.push_back(variable);
          if (variable->hasInitializer()) visit(variable->getInitializer());
        }
      } else if (auto *constant = dyn_cast<Constant>(value)) {
        for (Value *operand : constant->operands()) visit(operand);
      }
    };
    for (Function *entry : entries) visit(entry);
    visit(license);
    errs() << "F: " << mode << ' ' << name << " retains " << keep.size()
           << " definitions\n";
    ExtractGVPass extract(keep, false, false);
    return extract.run(module, analyses);
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "f-function-units", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerOptimizerLastEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  if (std::getenv("F_COMPONENT_MODE")) passes.addPass(UnitPass());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name != "f-unit") return false;
                  passes.addPass(UnitPass());
                  return true;
                });
          }};
}
