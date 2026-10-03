// SPDX-License-Identifier: GPL-2.0-only
// Whole-LTO callback discovery and ordinary typed direct-call dispatch.
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Operator.h"
#include "llvm/Support/ModRef.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include <algorithm>
#include <cstdlib>
#include <fstream>
#include <map>
#include <set>
#include <string>

using namespace llvm;
namespace {
using Field = std::pair<StructType *, unsigned>;

// GEP types survive opaque pointers. Only a final struct member identifies
// an ops slot; array indices and unknown arithmetic retain the type universe.
static Field field(Value *pointer) {
  auto *gep = dyn_cast<GEPOperator>(pointer->stripPointerCasts());
  if (!gep) {
    SmallVector<DbgVariableIntrinsic *> uses;
    findDbgUsers(uses, pointer);
    StructType *shape = nullptr;
    for (DbgVariableIntrinsic *use : uses) {
      if (!use->getExpression()->getElements().empty()) continue;
      DIType *type = use->getVariable()->getType();
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
        if (derived->getTag() == dwarf::DW_TAG_pointer_type) break;
        type = derived->getBaseType();
      }
      auto *ptr = dyn_cast_or_null<DIDerivedType>(type);
      if (!ptr || ptr->getTag() != dwarf::DW_TAG_pointer_type) continue;
      type = ptr->getBaseType();
      while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) type = derived->getBaseType();
      auto *record = dyn_cast_or_null<DICompositeType>(type);
      if (!record || record->getTag() != dwarf::DW_TAG_structure_type) continue;
      auto *candidate = StructType::getTypeByName(pointer->getContext(), "struct." + record->getName().str());
      if (!candidate || candidate->isOpaque() || !candidate->getNumElements() ||
          !candidate->getElementType(0)->isPointerTy()) continue;
      if (shape && shape != candidate) return {nullptr, 0};
      shape = candidate;
    }
    return {shape, 0};
  }
  Type *type = gep->getSourceElementType();
  Field result = {nullptr, 0};
  bool first = true;
  for (Value *index : gep->indices()) {
    if (first) { first = false; continue; }
    result = {nullptr, 0};
    if (auto *shape = dyn_cast<StructType>(type)) {
      auto *number = dyn_cast<ConstantInt>(index);
      if (!number || number->getZExtValue() >= shape->getNumElements())
        return {nullptr, 0};
      result = {shape, unsigned(number->getZExtValue())};
      type = shape->getElementType(result.second);
    } else if (auto *array = dyn_cast<ArrayType>(type)) {
      type = array->getElementType();
    } else return {nullptr, 0};
  }
  return result;
}

struct Candidates : PassInfoMixin<Candidates> {
  std::map<Field, std::set<Function *>> slots;
  std::set<Field> unknown;
  void initializer(Constant *value) {
    if (auto *shape = dyn_cast<StructType>(value->getType())) {
      for (unsigned i = 0; i < shape->getNumElements(); ++i) {
        Constant *member = value->getAggregateElement(i);
        if (!member) continue;
        if (auto *target = dyn_cast<Function>(member->stripPointerCasts()))
          slots[{shape, i}].insert(target);
        initializer(member);
      }
    } else if (isa<ConstantArray>(value)) {
      for (Value *operand : value->operands()) initializer(cast<Constant>(operand));
    }
  }
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    slots.clear(); unknown.clear();
    DenseMap<FunctionType *, SmallVector<Function *>> types;
    for (Function &function : module)
      if (!function.isIntrinsic() && function.hasAddressTaken())
        types[function.getFunctionType()].push_back(&function);
    for (GlobalVariable &global : module.globals())
      if (global.hasInitializer()) initializer(global.getInitializer());
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *store = dyn_cast<StoreInst>(&instruction)) {
          Field slot = field(store->getPointerOperand());
          if (!slot.first || !store->getValueOperand()->getType()->isPointerTy()) continue;
          Value *value = store->getValueOperand()->stripPointerCasts();
          if (auto *target = dyn_cast<Function>(value)) slots[slot].insert(target);
          else if (!isa<ConstantPointerNull>(value)) unknown.insert(slot);
        }
    unsigned total = 0;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallInst>(&instruction);
        if (!call || isa<InlineAsm>(call->getCalledOperand()) ||
            isa<Function>(call->getCalledOperand()->stripPointerCasts()) ||
            isa<Constant>(call->getCalledOperand()->stripPointerCasts())) continue;
        SmallVector<Function *> targets;
        Field slot = {nullptr, 0};
        if (auto *load = dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts()))
          slot = field(load->getPointerOperand());
        bool narrowed = slot.first && slots.count(slot) && !unknown.count(slot);
        for (Function *target : types[call->getFunctionType()]) {
          if (target->getCallingConv() != call->getCallingConv()) continue;
          if (narrowed && !slots[slot].count(target)) continue;
          targets.push_back(target);
        }
        llvm::sort(targets, [](Function *a, Function *b) { return a->getName() < b->getName(); });
        SmallVector<Metadata *> metadata;
        metadata.push_back(MDString::get(module.getContext(), narrowed ?
            (slot.first->getName() + ":" + Twine(slot.second)).str() : "type"));
        for (Function *target : targets) {
          DISubprogram *source = target->getSubprogram();
          metadata.push_back(MDNode::get(module.getContext(), {
              MDString::get(module.getContext(), target->getName()), source ? source->getType() : nullptr}));
        }
        call->setMetadata("ebpfos.indirect.targets", MDNode::get(module.getContext(), metadata));
        errs() << "indirect_candidates\t" << function.getName() << '\t' << total++
               << '\t' << targets.size() << '\t'
               << cast<MDString>(metadata.front())->getString() << '\n';
      }
    return PreservedAnalyses::none();
  }
};

static void declarationDebug(Module &module, Function *function, DISubroutineType *type) {
  NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ? dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("indirect dispatch requires debug metadata for BTF imports");
  DIBuilder debug(module, true);
  function->setSubprogram(debug.createFunction(unit->getFile(), function->getName(),
      function->getName(), unit->getFile(), 0, type, 0, DINode::FlagPrototyped,
      DISubprogram::SPFlagOptimized));
  debug.finalize();
}

struct Dispatch : PassInfoMixin<Dispatch> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *path = std::getenv("EBPFOS_NATIVE_ADDRESSES");
    if (!path) report_fatal_error("EBPFOS_NATIVE_ADDRESSES is required (runtime/linker symbol addresses)");
    std::ifstream input(path);
    if (!input) report_fatal_error("cannot read native symbol addresses");
    std::map<std::string, uint64_t> addresses;
    std::string symbol, hex;
    while (input >> symbol >> hex) addresses[symbol] = std::stoull(hex, nullptr, 16);
    std::set<std::string> bound;
    if (const char *pairs = std::getenv("U_BOUND_PAIRS")) {
      std::ifstream bindings(pairs);
      std::string line;
      while (std::getline(bindings, line)) {
        SmallVector<StringRef> cells;
        StringRef(line).split(cells, '\t');
        if (cells.size() == 3 && cells[2] == "bound") {
          bound.insert(cells[0].str()); bound.insert(cells[1].str());
        }
      }
    }
    std::map<std::string, std::string> exports;
    if (const char *path = std::getenv("EBPFOS_COMPONENT_EXPORTS")) {
      std::ifstream bindings(path);
      std::string native, provider;
      while (bindings >> native >> provider) exports[native] = provider;
    }
    SmallVector<CallInst *> calls;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallInst>(&instruction))
          if (call->getMetadata("ebpfos.indirect.targets") &&
              !isa<Function>(call->getCalledOperand()->stripPointerCasts())) calls.push_back(call);
    // Also preserve address identity after constant-callback specialization.
    LLVMContext &context = module.getContext();
    Type *i64 = Type::getInt64Ty(context);
    DIBuilder debug(module, true);
    DIType *cookie = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
    auto *faultType = debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr, cookie}));
    debug.finalize();
    Function *fault = cast<Function>(module.getOrInsertFunction("bpf_throw", Type::getVoidTy(context), i64).getCallee());
    fault->setSection(".ksyms"); fault->addFnAttr(Attribute::NoReturn);
    if (!fault->getSubprogram()) declarationDebug(module, fault, faultType);
    for (CallInst *call : calls) {
      MDNode *metadata = call->getMetadata("ebpfos.indirect.targets");
      SmallVector<Function *> targets;
      SmallVector<uint64_t> nativeAddresses;
      SmallVector<std::string> targetKinds;
      for (unsigned i = 1; i < metadata->getNumOperands(); ++i) {
        auto *record = cast<MDNode>(metadata->getOperand(i));
        StringRef name = cast<MDString>(record->getOperand(0))->getString();
        if (!addresses.count(name.str()))
          report_fatal_error("missing native address for indirect target: " + name);
        Function *target = module.getFunction(name);
        std::string kind = target && !target->isDeclaration() ? "compiled_subprogram" : "native_import";
        std::string resolved = name.str();
        if (kind == "native_import" && exports.count(name.str())) {
          resolved = exports[name.str()]; kind = "component_export";
          target = module.getFunction(resolved);
        } else if (kind == "native_import" && bound.count(name.str())) {
          resolved = "bpf_ebpfos_import_" + name.str();
          target = module.getFunction(resolved);
        }
        if (!target) {
          target = Function::Create(call->getFunctionType(), GlobalValue::ExternalLinkage, resolved, module);
          target->setCallingConv(call->getCallingConv());
        }
        if (target->getFunctionType() != call->getFunctionType() ||
            target->getCallingConv() != call->getCallingConv())
          report_fatal_error("indirect candidate ABI changed before dispatch");
        if (target->isDeclaration()) {
          auto *prototype = dyn_cast_or_null<DISubroutineType>(record->getOperand(1));
          if (!prototype) report_fatal_error("native indirect target lacks BTF signature: " + name);
          if (!target->getSubprogram()) declarationDebug(module, target, prototype);
          target->setSection(".ksyms");
        }
        targets.push_back(target);
        nativeAddresses.push_back(addresses.at(name.str()));
        targetKinds.push_back(kind);
      }
      Function *owner = call->getFunction();
      owner->removeFnAttr(Attribute::NoReturn);
      owner->removeFnAttr(Attribute::WillReturn);
      owner->removeFnAttr(Attribute::NoSync);
      owner->removeFnAttr(Attribute::NoFree);
      owner->removeFnAttr(Attribute::Speculatable);
      owner->setMemoryEffects(MemoryEffects::unknown());
      BasicBlock *test = call->getParent();
      BasicBlock *continuation = test->splitBasicBlock(call->getNextNode(), "indirect.continue");
      test->getTerminator()->eraseFromParent();
      PHINode *result = nullptr;
      if (!call->getType()->isVoidTy())
        result = PHINode::Create(call->getType(), targets.size(), "indirect.result", &*continuation->begin());
      Value *pointer = call->getCalledOperand();
      unsigned index = 0;
      for (Function *target : targets) {
        BasicBlock *matched = BasicBlock::Create(context, "indirect.match", owner, continuation);
        BasicBlock *next = BasicBlock::Create(context, "indirect.next", owner, continuation);
        IRBuilder<> branch(test); branch.SetCurrentDebugLocation(call->getDebugLoc());
        Value *address = branch.CreatePtrToInt(pointer, i64);
        branch.CreateCondBr(branch.CreateICmpEQ(address,
            ConstantInt::get(i64, nativeAddresses[index])), matched, next);
        IRBuilder<> invoke(matched); invoke.SetCurrentDebugLocation(call->getDebugLoc());
        SmallVector<Value *> arguments(call->args());
        SmallVector<OperandBundleDef> bundles; call->getOperandBundlesAsDefs(bundles);
        CallInst *direct = invoke.CreateCall(target->getFunctionType(), target, arguments, bundles);
        direct->setCallingConv(call->getCallingConv());
        direct->setAttributes(call->getAttributes());
        // The dispatch adds a continuation, so a tail-call marker is no longer valid.
        invoke.CreateBr(continuation);
        if (result) result->addIncoming(direct, matched);
        errs() << "indirect_target\t" << owner->getName() << '\t' << target->getName()
               << '\t' << targetKinds[index++] << '\n';
        test = next;
      }
      IRBuilder<> miss(test); miss.SetCurrentDebugLocation(call->getDebugLoc());
      miss.CreateCall(fault, {ConstantInt::getSigned(i64, -14)});
      miss.CreateUnreachable();
      if (result) call->replaceAllUsesWith(result);
      call->eraseFromParent();
    }
    // Address-taking must keep Linux identity even when the body is compiled
    // as a BPF subprogram. Direct call edges retain the actual Function.
    for (Function &function : module) {
      auto found = addresses.find(function.getName().str());
      if (found == addresses.end() || function.isIntrinsic()) continue;
      SmallVector<std::pair<CallBase *, Value *>> directCalls;
      for (User *user : function.users())
        if (auto *call = dyn_cast<CallBase>(user))
          if (call->getCalledOperand() == &function) directCalls.push_back({call, &function});
      function.replaceNonMetadataUsesWith(ConstantExpr::getIntToPtr(
          ConstantInt::get(i64, found->second), function.getType()));
      for (auto edge : directCalls) edge.first->setCalledOperand(edge.second);
    }
    return PreservedAnalyses::none();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "ebpfos-indirect", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name, ModulePassManager &passes,
          ArrayRef<PassBuilder::PipelineElement>) {
        if (name == "ebpfos-indirect-candidates") passes.addPass(Candidates());
        else if (name == "ebpfos-indirect-dispatch") passes.addPass(Dispatch());
        else return false;
        return true;
      });
    }};
}
