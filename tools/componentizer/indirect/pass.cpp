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
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/ErrorHandling.h"
#include "../variadic_abi.h"
#include <algorithm>
#include <cstdlib>
#include <fstream>
#include <map>
#include <set>
#include <string>

using namespace llvm;
namespace {
using Field = std::pair<StructType *, unsigned>;
static DISubroutineType *abiPrototype(Module &, FunctionType *);

// An address encoded as an integer (for example a BPF call immediate) is
// not a C callback target. Only pointer-valued uses belong in the open
// indirect-call type universe; direct calls are handled by the cut itself.
static bool callableAddressUse(const Value *value,
                               SmallPtrSetImpl<const Value *> &seen) {
  if (!seen.insert(value).second) return false;
  for (const User *user : value->users()) {
    if (auto *call = dyn_cast<CallBase>(user))
      if (call->getCalledOperand()->stripPointerCastsAndAliases() == value)
        continue;
    if (auto *instruction = dyn_cast<Instruction>(user)) {
      if (isa<PtrToIntInst>(instruction)) continue;
      if (isa<BitCastInst>(instruction) || isa<AddrSpaceCastInst>(instruction)) {
        if (callableAddressUse(instruction, seen)) return true;
        continue;
      }
    }
    if (auto *expression = dyn_cast<ConstantExpr>(user)) {
      if (expression->getOpcode() == Instruction::PtrToInt) continue;
      if (expression->isCast()) {
        if (callableAddressUse(expression, seen)) return true;
        continue;
      }
    }
    if (auto *global = dyn_cast<GlobalVariable>(user)) {
      // These roots keep an address for build/link metadata only. Neither
      // can supply a function pointer to a C indirect call.
      if (global->getName() == "llvm.used" ||
          global->getName() == "llvm.compiler.used" ||
          (global->hasSection() &&
           global->getSection().starts_with(".discard.")))
        continue;
    }
    if (isa<Constant>(user) && !isa<GlobalValue>(user)) {
      if (callableAddressUse(cast<Constant>(user), seen)) return true;
      continue;
    }
    return true;
  }
  return false;
}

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
  std::map<Field, std::set<GlobalVariable *>> keySlots;
  std::set<Field> knownSlots;
  void initializer(Constant *value) {
    if (auto *shape = dyn_cast<StructType>(value->getType())) {
      for (unsigned i = 0; i < shape->getNumElements(); ++i) {
        Constant *member = value->getAggregateElement(i);
        if (!member) continue;
        if (member->getType()->isPointerTy()) knownSlots.insert({shape, i});
        if (auto *target = dyn_cast<Function>(member->stripPointerCastsAndAliases()))
          slots[{shape, i}].insert(target);
        if (auto *key = dyn_cast<GlobalVariable>(member->stripPointerCastsAndAliases()))
          if (key->getName().starts_with("__SCK__")) keySlots[{shape, i}].insert(key);
        initializer(member);
      }
    } else if (isa<ConstantArray>(value)) {
      for (Value *operand : value->operands()) initializer(cast<Constant>(operand));
    }
  }
  // Resolve installed values through constants, selects/PHIs, typed table
  // fields and direct callers. An unresolved edge keeps the signature universe.
  bool installed(Value *value, bool keys, std::set<Value *> &values,
                 SmallPtrSetImpl<Value *> &active) {
    value = value->stripPointerCastsAndAliases();
    if (isa<ConstantPointerNull>(value)) return true;
    if ((!keys && isa<Function>(value)) || (keys && isa<GlobalVariable>(value) &&
        value->getName().starts_with("__SCK__"))) { values.insert(value); return true; }
    if (!active.insert(value).second) return false;
    bool complete = false;
    if (auto *load = dyn_cast<LoadInst>(value)) {
      Field member = field(load->getPointerOperand());
      complete = member.first && knownSlots.count(member) && !unknown.count(member);
      if (keys) for (auto *key : keySlots[member]) values.insert(key);
      else for (auto *target : slots[member]) values.insert(target);
    } else if (auto *phi = dyn_cast<PHINode>(value)) {
      complete = true;
      for (Value *input : phi->incoming_values()) complete &= installed(input, keys, values, active);
    } else if (auto *select = dyn_cast<SelectInst>(value)) {
      complete = installed(select->getTrueValue(), keys, values, active);
      complete &= installed(select->getFalseValue(), keys, values, active);
    } else if (auto *arg = dyn_cast<Argument>(value)) {
      Function *owner = arg->getParent();
      complete = owner->hasLocalLinkage() && !owner->hasAddressTaken();
      bool caller = false;
      for (User *user : owner->users())
        if (auto *call = dyn_cast<CallBase>(user))
          if (call->getCalledOperand()->stripPointerCastsAndAliases() == owner) {
            caller = true;
            complete &= installed(call->getArgOperand(arg->getArgNo()), keys, values, active);
          }
      complete &= caller;
    }
    active.erase(value);
    return complete;
  }
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    slots.clear(); unknown.clear(); keySlots.clear(); knownSlots.clear();
    DenseMap<FunctionType *, SmallVector<Function *>> types;
    for (Function &function : module) {
      SmallPtrSet<const Value *, 8> seen;
      if (!function.isIntrinsic() && function.hasAddressTaken() &&
          callableAddressUse(&function, seen))
        types[function.getFunctionType()].push_back(&function);
    }
    for (GlobalVariable &global : module.globals())
      if (global.hasInitializer()) initializer(global.getInitializer());
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *store = dyn_cast<StoreInst>(&instruction)) {
          Field slot = field(store->getPointerOperand());
          if (!slot.first || !store->getValueOperand()->getType()->isPointerTy()) continue;
          Value *value = store->getValueOperand()->stripPointerCastsAndAliases();
          if (auto *target = dyn_cast<Function>(value)) slots[slot].insert(target);
          else if (auto *key = dyn_cast<GlobalVariable>(value); key && key->getName().starts_with("__SCK__"))
            keySlots[slot].insert(key);
          else if (!isa<ConstantPointerNull>(value)) unknown.insert(slot);
        }
    std::map<GlobalVariable *, std::set<Function *>> keyTargets;
    std::set<GlobalVariable *> openKeys;
    for (GlobalVariable &key : module.globals()) {
      if (!key.getName().starts_with("__SCK__")) continue;
      keyTargets[&key];
      if (!key.hasInitializer()) { openKeys.insert(&key); continue; }
      Constant *initial = key.getInitializer()->getAggregateElement(0U);
      auto *target = initial ? dyn_cast<Function>(initial->stripPointerCastsAndAliases()) : nullptr;
      if (target) keyTargets[&key].insert(target);
      else if (!initial || !isa<ConstantPointerNull>(initial)) openKeys.insert(&key);
    }
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *store = dyn_cast<StoreInst>(&instruction);
        if (!store || !store->getValueOperand()->getType()->isPointerTy() ||
            function.getName() == "__static_call_update") continue;
        Value *pointer = store->getPointerOperand()->stripPointerCastsAndAliases();
        auto *directKey = dyn_cast<GlobalVariable>(pointer);
        Field member = field(store->getPointerOperand());
        if (!(directKey && keyTargets.count(directKey)) &&
            !(member.first && member.first->getName() == "struct.static_call_key" && member.second == 0)) continue;
        std::set<Value *> keys, targets;
        SmallPtrSet<Value *, 32> active;
        bool keyComplete = installed(pointer, true, keys, active);
        bool targetComplete = installed(store->getValueOperand(), false, targets, active);
        if (!keyComplete) for (auto &[key, unused] : keyTargets) keys.insert(key);
        for (Value *value : keys) {
          auto *key = cast<GlobalVariable>(value);
          for (Value *target : targets) keyTargets[key].insert(cast<Function>(target));
          if (!targetComplete) openKeys.insert(key);
        }
      }
    for (Function &function : module)
      for (Instruction &instruction : instructions(function)) {
        auto *call = dyn_cast<CallBase>(&instruction);
        auto *callee = call ? dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()) : nullptr;
        if (!callee || callee->getName() != "__static_call_update" || call->arg_size() != 3) continue;
        std::set<Value *> keys, targets;
        SmallPtrSet<Value *, 32> active;
        bool keyComplete = installed(call->getArgOperand(0), true, keys, active);
        bool targetComplete = installed(call->getArgOperand(2), false, targets, active);
        if (!keyComplete) for (auto &[key, unused] : keyTargets) keys.insert(key);
        for (Value *value : keys) {
          auto *key = cast<GlobalVariable>(value);
          for (Value *target : targets) keyTargets[key].insert(cast<Function>(target));
          if (!targetComplete) openKeys.insert(key);
        }
      }
    SmallPtrSet<GlobalVariable *, 32> liveKeys;
    // Preserve static adapters' inventories as names, not new whole-LTO
    // definitions: the original splitter numbers definitions in module order.
    NamedMDNode *staticCalls = module.getOrInsertNamedMetadata("ebpfos.static.calls");
    for (Function &tramp : module) {
      if (!tramp.getName().starts_with("__SCT__")) continue;
      if (tramp.isVarArg()) report_fatal_error("variadic static trampoline is unsupported");
      auto *key = module.getGlobalVariable("__SCK__" + tramp.getName().drop_front(7).str(), true);
      if (!key) report_fatal_error("static trampoline has no whole-program key: " + tramp.getName());
      bool narrowed = !openKeys.count(key) && !keyTargets[key].empty();
      SmallVector<Function *> targets;
      for (Function *target : types[tramp.getFunctionType()])
        if (target->getCallingConv() == tramp.getCallingConv() &&
            (!narrowed || keyTargets[key].count(target))) targets.push_back(target);
      llvm::sort(targets, [](Function *a, Function *b) { return a->getName() < b->getName(); });
      SmallVector<Metadata *> inventory = {MDString::get(module.getContext(),
          ("static:" + key->getName() + (narrowed ? ":installed" : ":type")).str())};
      for (Function *target : targets)
        inventory.push_back(MDNode::get(module.getContext(), {
            MDString::get(module.getContext(), target->getName()),
            target->getSubprogram() ? target->getSubprogram()->getType() : nullptr}));
      staticCalls->addOperand(MDNode::get(module.getContext(), {
          MDString::get(module.getContext(), tramp.getName()),
          MDString::get(module.getContext(), key->getName()),
          MDNode::get(module.getContext(), inventory)}));
    }
    std::map<std::string, MDNode *> staticRecords;
    for (MDNode *record : staticCalls->operands())
      staticRecords[cast<MDString>(record->getOperand(0))->getString().str()] = record;
    // static_call_query() and !HAVE_STATIC_CALL already load key->func.
    // Mark those reads too, including comparisons/returns without a call and
    // a finite selection of keys. Keep the selected address for the live read.
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *load = dyn_cast<LoadInst>(&instruction)) {
          if (!load->getType()->isPointerTy()) continue;
          std::set<Value *> keys;
          SmallPtrSet<Value *, 32> active;
          Value *pointer = load->getPointerOperand()->stripPointerCastsAndAliases();
          if (!installed(pointer, true, keys, active) || keys.empty()) continue;
          SmallVector<StringRef> keyNames;
          for (Value *value : keys) {
            auto *key = cast<GlobalVariable>(value);
            keyNames.push_back(key->getName());
            liveKeys.insert(key);
          }
          llvm::sort(keyNames);
          SmallVector<Metadata *> names;
          for (StringRef name : keyNames) names.push_back(MDString::get(module.getContext(), name));
          load->setVolatile(true);
          load->setMetadata("ebpfos.static.key", MDNode::get(module.getContext(), names));
          if (!isa<GlobalVariable>(pointer))
            load->setMetadata("ebpfos.static.dynamic", MDNode::get(module.getContext(), {}));
        }
    unsigned total = 0;
    for (Function &function : module)
      for (Instruction &instruction : make_early_inc_range(instructions(function))) {
        auto *call = dyn_cast<CallInst>(&instruction);
        if (!call || isa<InlineAsm>(call->getCalledOperand())) continue;
        // On a BPF module, a constant positive helper ID already emits an
        // immediate CALL. It is not a kernel function-pointer dispatch site.
        if (StringRef(module.getTargetTriple()).starts_with("bpf"))
          if (auto *callee = dyn_cast<ConstantExpr>(call->getCalledOperand()))
            if (callee->getOpcode() == Instruction::IntToPtr)
              if (auto *number = dyn_cast<ConstantInt>(callee->getOperand(0)))
                if (!number->isZero() && number->getValue().getActiveBits() <= 31)
                  continue;
        auto *direct = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
        GlobalVariable *key = nullptr;
        std::set<GlobalVariable *> callKeys;
        if (auto *load = dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts()))
          if (MDNode *names = load->getMetadata("ebpfos.static.key"))
            for (const MDOperand &name : names->operands())
              callKeys.insert(module.getGlobalVariable(cast<MDString>(name)->getString(), true));
        if (direct) {
          if (!direct->getName().starts_with("__SCT__")) continue;
          key = module.getGlobalVariable("__SCK__" + direct->getName().drop_front(7).str(), true);
          if (!key) report_fatal_error("static call has no whole-program key: " + direct->getName());
          auto *shape = dyn_cast<StructType>(key->getValueType());
          if (!shape || shape->isOpaque() || !shape->getNumElements() || !shape->getElementType(0)->isPointerTy())
            report_fatal_error("static call key has no function-pointer first member");
          IRBuilder<> builder(call);
          builder.SetCurrentDebugLocation(call->getDebugLoc());
          auto *current = builder.CreateLoad(builder.getPtrTy(), builder.CreateStructGEP(shape, key, 0), "static.current");
          current->setVolatile(true); // static_call_query() / READ_ONCE(key->func)
          current->setMetadata("ebpfos.static.key", MDNode::get(module.getContext(),
              MDString::get(module.getContext(), key->getName())));
          call->setCalledOperand(current);
          liveKeys.insert(key);
          callKeys.insert(key);
        }
        SmallVector<Function *> targets;
        Field slot = {nullptr, 0};
        if (auto *load = dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCasts()))
          slot = field(load->getPointerOperand());
        std::set<Function *> installedTargets;
        bool narrowed = !callKeys.empty();
        for (GlobalVariable *candidateKey : callKeys) {
          narrowed &= !openKeys.count(candidateKey) && !keyTargets[candidateKey].empty();
          installedTargets.insert(keyTargets[candidateKey].begin(), keyTargets[candidateKey].end());
        }
        if (callKeys.empty()) narrowed = slot.first && slots.count(slot) && !unknown.count(slot);
        for (Function *target : types[call->getFunctionType()]) {
          if (target->getCallingConv() != call->getCallingConv()) continue;
          if (narrowed && !(callKeys.empty() ? slots[slot].count(target) : installedTargets.count(target))) continue;
          targets.push_back(target);
        }
        llvm::sort(targets, [](Function *a, Function *b) { return a->getName() < b->getName(); });
        SmallVector<Metadata *> metadata;
        std::string label;
        if (!callKeys.empty()) {
          SmallVector<StringRef> names;
          for (GlobalVariable *candidateKey : callKeys) names.push_back(candidateKey->getName());
          llvm::sort(names);
          label = "static:";
          for (StringRef name : names) { if (label != "static:") label += '|'; label += name; }
          label += narrowed ? ":installed" : ":type";
        } else label = narrowed ? (slot.first->getName() + ":" + Twine(slot.second)).str() : "type";
        metadata.push_back(MDString::get(module.getContext(), label));
        for (Function *target : targets) {
          DISubprogram *source = target->getSubprogram();
          metadata.push_back(MDNode::get(module.getContext(), {
              MDString::get(module.getContext(), target->getName()), source ? source->getType() : nullptr}));
        }
        call->setMetadata("ebpfos.indirect.targets", MDNode::get(module.getContext(), metadata));
        // The extractor preserves instruction metadata. Carry exactly the
        // reachable adapter graph; attaching the whole catalog to every site
        // needlessly clones unrelated debug type graphs during extraction.
        SmallVector<std::string> pending;
        for (Function *target : targets) pending.push_back(target->getName().str());
        std::set<std::string> visited;
        SmallVector<Metadata *> adapters;
        while (!pending.empty()) {
          std::string name = pending.pop_back_val();
          if (!visited.insert(name).second || !staticRecords.count(name)) continue;
          MDNode *record = staticRecords.at(name);
          adapters.push_back(record);
          auto *candidates = cast<MDNode>(record->getOperand(2));
          for (unsigned i = 1; i < candidates->getNumOperands(); ++i)
            pending.push_back(cast<MDString>(cast<MDNode>(candidates->getOperand(i))->getOperand(0))->getString().str());
        }
        if (!adapters.empty())
          call->setMetadata("ebpfos.static.inventory", MDNode::get(module.getContext(), adapters));
        errs() << "indirect_candidates\t" << function.getName() << '\t' << total++
               << '\t' << targets.size() << '\t'
               << cast<MDString>(metadata.front())->getString() << '\n';
      }
    // A copied initializer would freeze the boot target. Import the actual
    // mutable Linux key. Dispatch uses the stock fault-safe kernel read helper
    // because ordinary data keys need not be represented in kernel BTF.
    for (GlobalVariable *key : liveKeys) {
      key->setInitializer(nullptr);
      key->setConstant(false);
      key->setLinkage(GlobalValue::ExternalLinkage);
      key->setVisibility(GlobalValue::DefaultVisibility);
      key->setSection(".ksyms");
    }
    ebpfos::specializeVariadic(module);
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

// Assembly declarations can have a valid native ABI but no DISubprogram.
// Describe only IR's scalar ABI here. Kernel BTF remains authoritative for
// import resolution and the stock verifier still checks its real prototype.
static DISubroutineType *abiPrototype(Module &module, FunctionType *type) {
  DIBuilder debug(module, true);
  auto describe = [&](Type *value) -> DIType * {
    if (value->isVoidTy()) return nullptr;
    if (auto *integer = dyn_cast<IntegerType>(value))
      return debug.createBasicType("u" + std::to_string(integer->getBitWidth()),
          integer->getBitWidth(), dwarf::DW_ATE_unsigned);
    if (auto *pointer = dyn_cast<PointerType>(value))
      return debug.createPointerType(nullptr,
          module.getDataLayout().getPointerSizeInBits(pointer->getAddressSpace()));
    report_fatal_error("native indirect declaration has unsupported aggregate ABI");
  };
  SmallVector<Metadata *> signature = {describe(type->getReturnType())};
  for (Type *parameter : type->params()) signature.push_back(describe(parameter));
  if (type->isVarArg()) signature.push_back(nullptr);
  auto *result = debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
  debug.finalize();
  return result;
}

static bool typedEntry(const Function &function) {
  return function.getMetadata("ebpfos.route.entry") != nullptr ||
      function.getMetadata("ebpfos.route.context.entry") != nullptr;
}
static bool entryProgram(const Function &function) {
  return typedEntry(function) || (function.hasSection() &&
      !function.getSection().starts_with("."));
}

// A native result is not a status channel. L1 records the fault in the current
// invocation, so the bound slot can take its fault fallback. Keep the native
// entry's signature intact, and stop before any source continuation effects.
static ReturnInst *entryFault(IRBuilder<> &builder, Function &owner, Value *error) {
  if (!typedEntry(owner)) {
    if (!owner.getReturnType()->isIntegerTy())
      report_fatal_error("indirect fault entry must return integer status");
    return builder.CreateRet(builder.CreateIntCast(error, owner.getReturnType(), true));
  }
  Module &module = *owner.getParent();
  FunctionType *type = FunctionType::get(builder.getVoidTy(), {builder.getInt32Ty()}, false);
  FunctionCallee callee = module.getOrInsertFunction("bpf_ebpfos_component_fault", type);
  Function *function = dyn_cast<Function>(callee.getCallee());
  if (!function || function->getFunctionType() != type)
    report_fatal_error("component fault service ABI mismatch");
  if (function->isDeclaration()) {
    function->setSection(".ksyms");
    if (!function->getSubprogram()) declarationDebug(module, function, abiPrototype(module, type));
  }
  builder.CreateCall(callee, {builder.CreateIntCast(error, builder.getInt32Ty(), true)});
  if (owner.getReturnType()->isVoidTy()) return builder.CreateRetVoid();
  return builder.CreateRet(Constant::getNullValue(owner.getReturnType()));
}

// Propagate faults through compiled calls in ordinary IR. Each affected private
// callee returns {source result, status}; callers stop before any later effects.
// The normal return/argument packing passes lower this internal ABI to BPF.
static void propagateFaults(Module &module) {
  SmallPtrSet<Function *, 32> affected;
  for (Function &function : module)
    for (BasicBlock &block : function)
      if (block.getTerminator()->getMetadata("ebpfos.indirect.fault")) affected.insert(&function);
  bool changed;
  do {
    changed = false;
    for (Function &function : module)
      if (!function.isDeclaration() && !affected.contains(&function))
        for (Instruction &instruction : instructions(function))
          if (auto *call = dyn_cast<CallBase>(&instruction))
            if (affected.contains(call->getCalledFunction())) {
              affected.insert(&function); changed = true; break;
            }
  } while (changed);
  LLVMContext &context = module.getContext();
  Type *status = Type::getInt32Ty(context);
  DenseMap<Function *, Function *> replacements;
  DenseMap<Function *, StructType *> shapes;
  for (Function *old : affected) {
    if (entryProgram(*old)) continue;
    if (old->hasAddressTaken()) report_fatal_error("faulting function address survived native identity lowering");
    SmallVector<Type *> fields;
    if (!old->getReturnType()->isVoidTy()) fields.push_back(old->getReturnType());
    fields.push_back(status);
    StructType *shape = StructType::get(context, fields);
    SmallVector<Type *> parameters(old->getFunctionType()->params());
    std::string name = old->getName().str();
    old->setName(name + ".indirect.old");
    Function *copy = Function::Create(FunctionType::get(shape, parameters, old->isVarArg()),
        GlobalValue::InternalLinkage, name, module);
    copy->setCallingConv(old->getCallingConv()); copy->setSection(".text");
    replacements[old] = copy; shapes[copy] = shape;
  }
  auto attrs = [&](const AttributeList &source, unsigned count) {
    SmallVector<AttributeSet> parameters;
    for (unsigned i = 0; i < count; ++i) {
      AttrBuilder parameter(context, source.getParamAttrs(i));
      parameter.removeAttribute(Attribute::Returned);
      parameter.removeAttribute(Attribute::StructRet);
      parameters.push_back(AttributeSet::get(context, parameter));
    }
    AttrBuilder function(context, source.getFnAttrs());
    function.removeAttribute(Attribute::NoReturn); function.removeAttribute(Attribute::WillReturn);
    function.removeAttribute(Attribute::Memory);
    function.removeAttribute(Attribute::NoSync); function.removeAttribute(Attribute::NoFree);
    function.removeAttribute(Attribute::Speculatable);
    return AttributeList::get(context, AttributeSet::get(context, function), AttributeSet(), parameters);
  };
  for (auto [old, copy] : replacements) {
    ValueToValueMapTy values;
    auto destination = copy->arg_begin();
    for (Argument &argument : old->args()) values[&argument] = &*destination++;
    SmallVector<ReturnInst *> returns;
    CloneFunctionInto(copy, old, values, CloneFunctionChangeType::LocalChangesOnly, returns);
    copy->setAttributes(attrs(old->getAttributes(), old->arg_size()));
    copy->setDSOLocal(true);
    for (ReturnInst *ret : returns) {
      IRBuilder<> at(ret);
      Value *result = Constant::getNullValue(shapes[copy]);
      unsigned field = 0;
      if (!old->getReturnType()->isVoidTy()) result = at.CreateInsertValue(result, ret->getReturnValue(), field++);
      if (ret->getMetadata("ebpfos.indirect.fault"))
        result = at.CreateInsertValue(result, ConstantInt::getSigned(status, -14), field);
      at.CreateRet(result); ret->eraseFromParent();
    }
    if (DISubprogram *source = copy->getSubprogram()) {
      DIBuilder debug(module, true);
      const StructLayout *layout = module.getDataLayout().getStructLayout(shapes[copy]);
      DIType *integer = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
      SmallVector<Metadata *> members;
      unsigned index = 0;
      if (!old->getReturnType()->isVoidTy()) {
        DIType *original = source->getType()->getTypeArray()[0];
        members.push_back(debug.createMemberType(source->getScope(), "value", source->getFile(), 0,
            module.getDataLayout().getTypeAllocSizeInBits(old->getReturnType()), 0, 0,
            DINode::FlagZero, original));
        ++index;
      }
      members.push_back(debug.createMemberType(source->getScope(), "status", source->getFile(), 0,
          32, 32, layout->getElementOffsetInBits(index), DINode::FlagZero, integer));
      DIType *result = debug.createStructType(source->getScope(), "ebpfos_indirect_result",
          source->getFile(), 0, layout->getSizeInBits(), layout->getAlignment().value() * 8,
          DINode::FlagZero, nullptr, debug.getOrCreateArray(members));
      SmallVector<Metadata *> signature = {result};
      auto original = source->getType()->getTypeArray();
      for (unsigned i = 1; i < original.size(); ++i) signature.push_back(original[i]);
      source->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(signature)));
      debug.finalize();
    }
  }
  SmallVector<CallInst *> calls;
  for (Function &function : module) {
    if (replacements.count(&function)) continue; // original bodies are removed below
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallInst>(&instruction))
        if (replacements.count(call->getCalledFunction())) calls.push_back(call);
  }
  for (CallInst *call : calls) {
    Function *target = replacements[call->getCalledFunction()];
    Function *owner = call->getFunction();
    IRBuilder<> at(call); at.SetCurrentDebugLocation(call->getDebugLoc());
    SmallVector<Value *> arguments(call->args());
    CallInst *invoked = at.CreateCall(target, arguments);
    invoked->setCallingConv(call->getCallingConv());
    invoked->setAttributes(attrs(call->getAttributes(), call->arg_size()));
    unsigned index = 0;
    if (!call->getType()->isVoidTy()) {
      call->replaceAllUsesWith(at.CreateExtractValue(invoked, 0)); index = 1;
    }
    Value *error = at.CreateExtractValue(invoked, index);
    BasicBlock *block = call->getParent();
    BasicBlock *continued = block->splitBasicBlock(call->getNextNode(), "indirect.ok");
    BasicBlock *failed = BasicBlock::Create(context, "indirect.propagate", owner, continued);
    block->getTerminator()->eraseFromParent();
    IRBuilder<> branch(block); branch.CreateCondBr(branch.CreateICmpEQ(error, ConstantInt::get(status, 0)), continued, failed);
    IRBuilder<> failure(failed);
    if (entryProgram(*owner)) {
      entryFault(failure, *owner, error);
    } else {
      StructType *shape = shapes.lookup(owner);
      if (!shape) report_fatal_error("indirect fault propagation missed a compiled caller");
      Value *result = failure.CreateInsertValue(Constant::getNullValue(shape), error, shape->getNumElements() - 1);
      failure.CreateRet(result);
    }
    call->eraseFromParent();
  }
  for (Function &function : module)
    if (entryProgram(function))
      for (BasicBlock &block : function)
        if (auto *ret = dyn_cast<ReturnInst>(block.getTerminator()))
          if (ret->getMetadata("ebpfos.indirect.fault")) {
            IRBuilder<> failure(ret);
            failure.SetCurrentDebugLocation(ret->getDebugLoc());
            entryFault(failure, function, failure.getInt32(-14));
            ret->eraseFromParent();
          }
  for (auto [old, copy] : replacements) {
    // Remaining direct references belong only to discarded original bodies.
    old->dropAllReferences();
  }
  for (auto [old, copy] : replacements) old->eraseFromParent();
}

static GlobalVariable *counterStorage(Module &module, bool bpf) {
  LLVMContext &context = module.getContext();
  StringRef name = bpf ? "i_native_calls" : "__ebpfos_indirect_native_calls";
  if (GlobalVariable *existing = module.getGlobalVariable(name)) return existing;
  NamedMDNode *units = module.getNamedMetadata("llvm.dbg.cu");
  auto *unit = cast<DICompileUnit>(units->getOperand(0));
  DIBuilder debug(module, true);
  DIType *word = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
  Type *shape = Type::getInt64Ty(context);
  DIType *description = word;
  if (bpf) {
    Type *pointer = PointerType::get(context, 0);
    shape = StructType::get(context, {pointer, pointer, pointer, pointer});
    DIType *integer = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
    auto number = [&](unsigned value) {
      DIType *array = debug.createArrayType(32 * value, 32, integer,
          debug.getOrCreateArray({debug.getOrCreateSubrange(0, value)}));
      return debug.createPointerType(array, 64);
    };
    SmallVector<Metadata *> members;
    SmallVector<StringRef> names = {"type", "max_entries", "key", "value"};
    SmallVector<DIType *> types = {number(2), number(1), debug.createPointerType(integer, 64), debug.createPointerType(word, 64)};
    for (unsigned i = 0; i < names.size(); ++i)
      members.push_back(debug.createMemberType(unit, names[i], unit->getFile(), 0,
          64, 64, i * 64, DINode::FlagZero, types[i]));
    description = debug.createStructType(unit, "ebpfos_indirect_counter_map", unit->getFile(), 0,
        256, 64, DINode::FlagZero, nullptr, debug.getOrCreateArray(members));
  }
  auto *global = new GlobalVariable(module, shape, false, GlobalValue::ExternalLinkage,
      Constant::getNullValue(shape), name);
  global->setSection(bpf ? ".maps" : ".bss"); global->setAlignment(Align(8));
  global->addDebugInfo(debug.createGlobalVariableExpression(unit, name, name,
      unit->getFile(), 0, description, false, true));
  // The map lookup keeps this global live. llvm.used gives it a second
  // .maps section with SHF_GNU_RETAIN, breaking libbpf's BTF map offsets.
  debug.finalize();
  return global;
}

static void readStaticKey(LoadInst *load, StringRef name,
    const std::map<std::string, uint64_t> &addresses,
    DenseMap<Function *, AllocaInst *> &slots, Value *source = nullptr) {
  auto address = addresses.find(name.str());
  if (address == addresses.end()) report_fatal_error("missing native address for static key: " + name);
  Function *owner = load->getFunction();
  AllocaInst *&slot = slots[owner];
  if (!slot) {
    IRBuilder<> entry(&*owner->getEntryBlock().getFirstInsertionPt());
    slot = entry.CreateAlloca(entry.getInt64Ty(), nullptr, "static.key.value");
    slot->setAlignment(Align(8));
  }
  BasicBlock *before = load->getParent();
  BasicBlock *ready = before->splitBasicBlock(load, "static.key.ready");
  before->getTerminator()->eraseFromParent();
  IRBuilder<> builder(before);
  builder.SetCurrentDebugLocation(load->getDebugLoc());
  builder.CreateStore(builder.getInt64(0), slot);
  FunctionType *type = FunctionType::get(builder.getInt64Ty(),
      {builder.getPtrTy(), builder.getInt32Ty(), builder.getPtrTy()}, false);
  Value *helper = ConstantExpr::getIntToPtr(builder.getInt64(113), builder.getPtrTy());
  if (!source) source = ConstantExpr::getIntToPtr(builder.getInt64(address->second), builder.getPtrTy());
  Value *error = builder.CreateCall(type, helper, {slot, builder.getInt32(8), source});
  Value *current = builder.CreateLoad(load->getType(), slot, "static.current");
  BasicBlock *fault = BasicBlock::Create(owner->getContext(), "static.key.fault", owner, ready);
  builder.CreateCondBr(builder.CreateICmpEQ(error, builder.getInt64(0)), ready, fault);
  IRBuilder<> failure(fault);
  ReturnInst *ret = owner->getReturnType()->isVoidTy() ? failure.CreateRetVoid() :
      failure.CreateRet(Constant::getNullValue(owner->getReturnType()));
  ret->setMetadata("ebpfos.indirect.fault", MDNode::get(owner->getContext(), {}));
  load->replaceAllUsesWith(current);
  load->eraseFromParent();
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
    bool bpf = StringRef(module.getTargetTriple()).starts_with("bpf");
    DenseMap<Function *, AllocaInst *> keySlots;
    SmallVector<LoadInst *> keyLoads;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *load = dyn_cast<LoadInst>(&instruction))
          if (load->getMetadata("ebpfos.static.key")) keyLoads.push_back(load);
    if (bpf) for (LoadInst *load : keyLoads) {
      for (const MDOperand &name : load->getMetadata("ebpfos.static.key")->operands())
        if (!addresses.count(cast<MDString>(name)->getString().str()))
          report_fatal_error("missing native address for static key: " + cast<MDString>(name)->getString());
      readStaticKey(load, cast<MDString>(load->getMetadata("ebpfos.static.key")->getOperand(0))->getString(),
                    addresses, keySlots, load->getMetadata("ebpfos.static.dynamic") ? load->getPointerOperand() : nullptr);
    }
    std::map<std::string, MDNode *> staticCalls;
    if (NamedMDNode *inventory = module.getNamedMetadata("ebpfos.static.calls"))
      for (MDNode *record : inventory->operands())
        staticCalls[cast<MDString>(record->getOperand(0))->getString().str()] = record;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (MDNode *inventory = instruction.getMetadata("ebpfos.static.inventory"))
          for (const MDOperand &operand : inventory->operands()) {
            auto *record = cast<MDNode>(operand);
            staticCalls[cast<MDString>(record->getOperand(0))->getString().str()] = record;
          }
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
    GlobalVariable *nativeCalls = nullptr;
    DenseMap<Function *, AllocaInst *> counterKeys;
    for (size_t site = 0; site < calls.size(); ++site) {
      CallInst *call = calls[site];
      MDNode *metadata = call->getMetadata("ebpfos.indirect.targets");
      std::map<std::string, MDNode *> componentImports;
      if (auto *imports = call->getMetadata("ebpfos.component.import.targets"))
        for (const auto &operand : imports->operands()) {
          auto *record = cast<MDNode>(operand);
          componentImports[cast<MDString>(record->getOperand(0))->getString().str()] =
              cast<MDNode>(record->getOperand(1));
        }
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
        if (componentImports.count(name.str()) ||
            (target && target->getMetadata("ebpfos.component.import")))
          kind = "component_entry_pending";
        std::string resolved = name.str();
        if (kind == "native_import" && exports.count(name.str())) {
          Function *provider = module.getFunction(exports[name.str()]);
          // Composition supplies callable provider bodies before dispatch.
          // A name alone is not a compiled export: importing it as a ksym
          // would silently bypass native accounting (or fail relocation).
          if (provider && !provider->isDeclaration()) {
            resolved = exports[name.str()]; kind = "component_export";
            target = provider;
          }
        }
        if (kind == "native_import" && bound.count(name.str())) {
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
        if (componentImports.count(name.str()))
          target->setMetadata("ebpfos.component.import", componentImports.at(name.str()));
        if (kind != "component_entry_pending" && target->isDeclaration() &&
            staticCalls.count(name.str()) && resolved == name) {
          MDNode *inventory = staticCalls.at(name.str());
          StringRef keyName = cast<MDString>(inventory->getOperand(1))->getString();
          auto *prototype = dyn_cast_or_null<DISubroutineType>(record->getOperand(1));
          if (!prototype) prototype = abiPrototype(module, target->getFunctionType());
          auto *unit = cast<DICompileUnit>(module.getNamedMetadata("llvm.dbg.cu")->getOperand(0));
          DIBuilder debug(module, true);
          target->setSubprogram(debug.createFunction(unit->getFile(), name, name, unit->getFile(),
              0, prototype, 0, DINode::FlagPrototyped,
              DISubprogram::SPFlagDefinition | DISubprogram::SPFlagOptimized));
          target->getSubprogram()->replaceUnit(unit); debug.finalize();
          target->setSection(".text"); target->setDSOLocal(true);
          for (auto attr : {Attribute::NoReturn, Attribute::WillReturn, Attribute::Memory,
                            Attribute::NoSync, Attribute::NoFree, Attribute::Speculatable})
            target->removeFnAttr(attr);
          BasicBlock *entry = BasicBlock::Create(module.getContext(), "static.adapter", target);
          IRBuilder<> builder(entry);
          builder.SetCurrentDebugLocation(DILocation::get(module.getContext(), 0, 0, target->getSubprogram()));
          GlobalVariable *key = module.getGlobalVariable(keyName, true);
          if (!key) key = new GlobalVariable(module, builder.getPtrTy(), false,
              GlobalValue::ExternalLinkage, nullptr, keyName);
          LoadInst *current = builder.CreateLoad(builder.getPtrTy(), key, "static.current");
          current->setVolatile(true);
          SmallVector<Value *> arguments;
          for (Argument &arg : target->args()) arguments.push_back(&arg);
          CallInst *invoke = builder.CreateCall(target->getFunctionType(), current, arguments);
          invoke->setCallingConv(target->getCallingConv());
          invoke->setMetadata("ebpfos.indirect.targets", cast<MDNode>(inventory->getOperand(2)));
          if (target->getReturnType()->isVoidTy()) builder.CreateRetVoid();
          else builder.CreateRet(invoke);
          if (bpf) readStaticKey(current, keyName, addresses, keySlots);
          calls.push_back(invoke);
          kind = "static_adapter";
        }
        if (target->isDeclaration()) {
          auto *prototype = dyn_cast_or_null<DISubroutineType>(record->getOperand(1));
          if (!prototype) {
            prototype = abiPrototype(module, call->getFunctionType());
            errs() << "indirect_abi_prototype\t" << name << "\tIR scalar ABI; pointee types unknown\n";
          }
          if (!target->getSubprogram()) declarationDebug(module, target, prototype);
          target->setSection(kind == "component_entry_pending" ? "" : ".ksyms");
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
        if (targetKinds[index] == "native_import") {
          bool bpf = StringRef(module.getTargetTriple()).starts_with("bpf");
          if (!nativeCalls) nativeCalls = counterStorage(module, bpf);
          Value *counter = nativeCalls;
          if (bpf) {
            // Lookup consumes the key synchronously. Reuse one slot across
            // branches/sites instead of forcing a large artificial frame.
            AllocaInst *&key = counterKeys[owner];
            if (!key) {
              IRBuilder<> entry(&*owner->getEntryBlock().getFirstInsertionPt());
              key = entry.CreateAlloca(invoke.getInt32Ty(), nullptr, "indirect.counter.key");
            }
            invoke.CreateStore(invoke.getInt32(0), key);
            FunctionType *lookup = FunctionType::get(invoke.getPtrTy(), {invoke.getPtrTy(), invoke.getPtrTy()}, false);
            Value *helper = ConstantExpr::getIntToPtr(invoke.getInt64(1), invoke.getPtrTy());
            counter = invoke.CreateCall(lookup, helper, {nativeCalls, key});
            BasicBlock *counted = BasicBlock::Create(context, "indirect.counted", owner, continuation);
            BasicBlock *missing = BasicBlock::Create(context, "indirect.counter.missing", owner, continuation);
            invoke.CreateCondBr(invoke.CreateIsNotNull(counter), counted, missing);
            IRBuilder<> failure(missing);
            ReturnInst *ret = owner->getReturnType()->isVoidTy() ? failure.CreateRetVoid() :
                failure.CreateRet(Constant::getNullValue(owner->getReturnType()));
            ret->setMetadata("ebpfos.indirect.fault", MDNode::get(context, {}));
            invoke.SetInsertPoint(counted);
          }
          invoke.CreateAtomicRMW(AtomicRMWInst::Add, counter,
              ConstantInt::get(i64, 1), Align(8), AtomicOrdering::Monotonic);
        }
        CallInst *direct = invoke.CreateCall(target->getFunctionType(), target, arguments, bundles);
        direct->setCallingConv(call->getCallingConv());
        direct->setAttributes(call->getAttributes());
        if (auto *contract = target->getMetadata("ebpfos.component.import"))
          direct->setMetadata("ebpfos.component.import", contract);
        // The dispatch adds a continuation, so a tail-call marker is no longer valid.
        invoke.CreateBr(continuation);
        if (result) result->addIncoming(direct, invoke.GetInsertBlock());
        errs() << "indirect_target\t" << owner->getName() << '\t' << target->getName()
               << '\t' << targetKinds[index++] << '\n';
        test = next;
      }
      IRBuilder<> miss(test); miss.SetCurrentDebugLocation(call->getDebugLoc());
      ReturnInst *failed = owner->getReturnType()->isVoidTy() ? miss.CreateRetVoid() :
          miss.CreateRet(Constant::getNullValue(owner->getReturnType()));
      failed->setMetadata("ebpfos.indirect.fault", MDNode::get(context, {}));
      if (result) call->replaceAllUsesWith(result);
      call->eraseFromParent();
    }
    if (bpf) for (GlobalVariable &key : make_early_inc_range(module.globals()))
      if (key.getName().starts_with("__SCK__")) {
        auto address = addresses.find(key.getName().str());
        if (address != addresses.end()) {
          key.replaceAllUsesWith(ConstantExpr::getIntToPtr(
              ConstantInt::get(i64, address->second), key.getType()));
          // LLVM emits BTF externs even without a remaining relocation.
          if (key.isDeclaration() && key.use_empty()) key.eraseFromParent();
        }
      }
    // The cut holds BTF-less candidate bodies through earlier globaldce.
    // Dispatch has now resolved the candidates, so release those temporary
    // roots before replacing address uses and the final dead-code pass.
    removeFromUsedLists(module, [](Constant *value) {
      auto *function = dyn_cast<Function>(value->stripPointerCasts());
      return function && function->getMetadata("ebpfos.cut.retain");
    });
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
    propagateFaults(module);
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
