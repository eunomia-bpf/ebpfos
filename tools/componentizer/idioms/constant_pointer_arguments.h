// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "../native_set/source_call_boundaries.h"
#include "../component_link/parameter_debug.h"
#include "numeric_address_uses.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Analysis/ConstantFolding.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/ValueHandle.h"
#include <map>
#include <vector>

namespace ebpfos {
// A second specialization must compose the first one's source-argument map.
// CloneFunction copies metadata unchanged even when physical arguments vanish.
inline bool specializeSourceInputMetadata(llvm::Function &original,llvm::Function &copy,
    const std::map<unsigned,llvm::Constant *> &constants) {
  using namespace llvm;
  SmallVector<Metadata *> parameters;
  if(auto *source=original.getMetadata("ebpfos.source.parameters")) {
    if(source->getNumOperands()!=original.arg_size())return false;
    for(auto &argument:original.args())if(!constants.count(argument.getArgNo()))
      parameters.push_back(source->getOperand(argument.getArgNo()));
  }
  SmallVector<Metadata *> inputs;
  auto *source=original.getMetadata("ebpfos.specialization.inputs");
  if(source) {
    auto *value=source->getNumOperands()==2 ? dyn_cast_or_null<ValueAsMetadata>(source->getOperand(0)) : nullptr;
    auto *function=value ? dyn_cast<Function>(value->getValue()) : nullptr;
    auto *mapping=source->getNumOperands()==2 ? dyn_cast_or_null<MDNode>(source->getOperand(1)) : nullptr;
    if(!function || !mapping || mapping->getNumOperands()!=function->arg_size())return false;
    auto integer=[&](unsigned value)->Metadata * {
      return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(copy.getContext()),value));
    };
    for(auto &operand:mapping->operands()) {
      auto *entry=dyn_cast_or_null<MDNode>(operand);
      auto *bound=entry && entry->getNumOperands()==2 ? mdconst::dyn_extract<ConstantInt>(entry->getOperand(0)) : nullptr;
      if(!bound || (!bound->isZero() && !bound->isOne()))return false;
      if(bound->isOne()) {
        if(!isa_and_nonnull<ValueAsMetadata>(entry->getOperand(1)))return false;
        inputs.push_back(entry);continue;
      }
      auto *index=mdconst::dyn_extract<ConstantInt>(entry->getOperand(1));
      if(!index || index->getValue().getActiveBits()>32 || index->getZExtValue()>=original.arg_size())return false;
      unsigned position=index->getZExtValue();auto fixed=constants.find(position);
      if(fixed!=constants.end())inputs.push_back(MDNode::get(copy.getContext(),
        {integer(1),ValueAsMetadata::get(fixed->second)}));
      else {
        unsigned retained=position;
        for(auto &constant:constants)if(constant.first<position)--retained;
        inputs.push_back(MDNode::get(copy.getContext(),{integer(0),integer(retained)}));
      }
    }
  }
  if(original.getMetadata("ebpfos.source.parameters"))
    copy.setMetadata("ebpfos.source.parameters",MDNode::get(copy.getContext(),parameters));
  if(source)copy.setMetadata("ebpfos.specialization.inputs",MDNode::get(copy.getContext(),
    {source->getOperand(0),MDNode::get(copy.getContext(),inputs)}));
  return true;
}
inline bool fixedArgumentAddress(llvm::Constant *value) {
  using namespace llvm;
  // Preserve exactly the source global and constant byte offset. Do not bind
  // poison/undef offsets, integer-address expressions or external storage.
  while (auto *expression = dyn_cast_or_null<ConstantExpr>(value)) {
    if (expression->getOpcode() == Instruction::GetElementPtr) {
      for (unsigned index = 1; index < expression->getNumOperands(); ++index)
        if (!isa<ConstantInt>(expression->getOperand(index))) return false;
    } else if (expression->getOpcode() != Instruction::BitCast) return false;
    value = dyn_cast<Constant>(expression->getOperand(0));
  }
  // A bound source function address is a constant input too. Substituting
  // the same symbol preserves its source calls and their linkage obligations;
  // it does not convey memory access or transport a code pointer as bits.
  if (auto *function = dyn_cast_or_null<Function>(value))
    return !function->isDeclaration() && !function->isInterposable() &&
        (function->hasLocalLinkage() || function->isDSOLocal());
  auto *global = dyn_cast_or_null<GlobalVariable>(value);
  return global && global->isConstant() && global->hasInitializer();
}
// Binding a real immutable index table removes the unrelated full element
// range from a private scatter helper's independent interface. The ordinary
// table lowering and writer analysis still check the actual specialized body;
// this matcher adds no bounds, assumptions or memory permission.
inline bool fixedIndexTableArgument(llvm::Argument &argument, llvm::Constant *value) {
  using namespace llvm;
  auto *global=dyn_cast_or_null<GlobalVariable>(value);
  auto *array=global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
  if (!global || !global->isConstant() || !global->hasInitializer() ||
      global->isInterposable() || global->getAddressSpace() || !array ||
      !array->getNumElements() || array->getNumElements()>256 ||
      !array->getElementType()->isIntegerTy() ||
      array->getElementType()->getIntegerBitWidth()>64)return false;
  for (unsigned index=0;index<array->getNumElements();++index) {
    auto *cell=dyn_cast_or_null<ConstantInt>(global->getInitializer()->getAggregateElement(index));
    if (!cell || cell->isNegative())return false;
  }
  SmallVector<Value *,16> addresses{&argument};SmallPtrSet<Value *,32> seen;
  bool indexedStore=false;
  while (!addresses.empty()) {
    auto *address=addresses.pop_back_val();if(!seen.insert(address).second)continue;
    for (User *user:address->users()) {
      if (isa<DbgVariableIntrinsic>(user))continue;
      if (auto *gep=dyn_cast<GetElementPtrInst>(user)) {
        if (gep->getPointerOperand()!=address || gep->getPointerAddressSpace())return false;
        addresses.push_back(gep);continue;
      }
      auto *load=dyn_cast<LoadInst>(user);
      if (!load || load->getPointerOperand()!=address || load->isVolatile() ||
          load->isAtomic() || load->getType()!=array->getElementType())return false;
      SmallVector<Value *,8> indices{load};SmallPtrSet<Value *,16> indexSeen;
      while (!indices.empty()) {
        auto *index=indices.pop_back_val();if(!indexSeen.insert(index).second)continue;
        for (Use &use:index->uses()) {
          auto *observer=use.getUser();
          if (isa<DbgVariableIntrinsic>(observer))continue;
          if (isa<ZExtInst>(observer) || isa<SExtInst>(observer)) {
            indices.push_back(cast<Instruction>(observer));continue;
          }
          auto *gep=dyn_cast<GetElementPtrInst>(observer);
          auto *output=gep ? dyn_cast<Argument>(getUnderlyingObject(gep->getPointerOperand())) : nullptr;
          if (!gep || &use==&gep->getOperandUse(0) || !output || output==&argument ||
              output->getParent()!=argument.getParent() || gep->getPointerAddressSpace())return false;
          for (User *consumer:gep->users())
            if (auto *store=dyn_cast<StoreInst>(consumer);store && store->getPointerOperand()==gep)
              indexedStore=true;
        }
      }
    }
  }
  return indexedStore;
}

// Bind literal scalar, NULL, immutable global and bound function inputs at direct calls whose registers
// would otherwise exceed BPF's ABI. Each specialized body is the real source
// body with those inputs substituted; other calls and the original interface
// remain. No pointer is converted to bits or recovered from an argument slot.
// The early index-table mode applies only to private fastcc helpers that
// already fit the register ABI, before read-address transport erases the table.
// The record-table mode binds complete immutable scalar-record arrays to closed
// leaf bodies, within the existing field-table lowering's work scope. It leaves
// dynamic calls, interposable storage, pointer fields and ordinary callees alone.
enum class ConstantArgumentMode { RegisterPressure, IndexTable, RecordTable, EntrySelector };

inline bool isEntryArray(llvm::Value *value) {
  using namespace llvm;
  auto *global = dyn_cast<GlobalVariable>(value);
  if (!global || !global->isConstant() || !global->hasDefinitiveInitializer() ||
      global->isInterposable() || global->isThreadLocal() || global->getAddressSpace()) return false;
  auto *array = dyn_cast<ArrayType>(global->getValueType());
  return array && array->getNumElements() && array->getElementType()->isIntegerTy();
}

inline bool isEntrySelector(llvm::Argument &argument) {
  using namespace llvm;
  auto controlsChoice = [](Value *condition) {
    return llvm::any_of(condition->users(), [condition](User *user) {
      if (auto *select = dyn_cast<SelectInst>(user)) return select->getCondition() == condition;
      return isa<BranchInst>(user);
    });
  };
  if (controlsChoice(&argument)) return true;
  auto compared = [&](User *user) {
    auto *cmp = dyn_cast<ICmpInst>(user);
    if (!cmp) return false;
    auto literal = [cmp](Value *value) {
      return isa<ConstantInt>(value) || (cmp->isEquality() && isa<ConstantPointerNull>(value));
    };
    return (literal(cmp->getOperand(0)) || literal(cmp->getOperand(1))) &&
           controlsChoice(cmp);
  };
  for (User *user : argument.users()) {
    if (compared(user)) return true;
    // A literal subscript selects a fixed address even without a branch.
    // Bind the original integer and leave its signedness and the GEP's
    // element stride intact. A pointer base is never an index.
    if (argument.getType()->isIntegerTy() &&
        (isa<GetElementPtrInst>(user) ||
         (isa<SExtInst, ZExtInst>(user) && llvm::any_of(user->users(), [](User *use) {
           return isa<GetElementPtrInst>(use);
         })))) return true;
    if (auto *choice = dyn_cast<SwitchInst>(user); choice && choice->getCondition() == &argument)
      return true;
    auto *mask = dyn_cast<BinaryOperator>(user);
    if (!mask || mask->getOpcode() != Instruction::And || !isa<ConstantInt>(mask->getOperand(1)))
      continue;
    if (llvm::any_of(mask->users(), compared)) return true;
  }
  return false;
}
inline unsigned specializeConstantPointerArguments(llvm::Module &module,
    ConstantArgumentMode mode = ConstantArgumentMode::RegisterPressure) {
  using namespace llvm;
  bool indexTablesOnly = mode == ConstantArgumentMode::IndexTable;
  bool recordTablesOnly = mode == ConstantArgumentMode::RecordTable;
  bool entrySelector = mode == ConstantArgumentMode::EntrySelector;
  native_set::SourceCallBoundaries native;
  SmallVector<CallInst *, 64> pending;
  for (Function &function : module) for (Instruction &instruction : instructions(function))
    if (auto *call = dyn_cast<CallInst>(&instruction)) pending.push_back(call);
  std::map<std::pair<Function *, std::vector<std::pair<unsigned, Constant *>>>, Function *> copies;
  DenseMap<Function *, bool> uniformCalls;
  unsigned changed = 0;
  while (!pending.empty()) {
    CallInst *call = pending.pop_back_val();
    Function *original = call->getCalledFunction();
    // A retained entry can supply a literal selector to a shared dispatch
    // body. Keep the independent definition intact. Specialize only the
    // entry's direct call, leaving all dynamic pointers untouched.
    if (entrySelector) {
      auto section = call->getFunction()->getSection();
      if ((!section.starts_with("component/") && !section.starts_with("component.s/")) ||
          !original || original->getSection() != ".text" ||
          !original->hasExactDefinition() || original->getCallingConv() != CallingConv::Fast ||
          call->getCallingConv() != CallingConv::Fast) continue;
    }
    if (recordTablesOnly && original && !original->isDeclaration() &&
        llvm::any_of(instructions(*original),[](Instruction &instruction) {
          auto *site=dyn_cast<CallBase>(&instruction);
          return site && !site->isInlineAsm() && !isa<IntrinsicInst>(site);
        }))continue;
    if (!original || original->isDeclaration() || native.contains(*original) || original->isIntrinsic() ||
        original->isInterposable() || original->isVarArg() ||
        (indexTablesOnly ? (original->arg_size()>5 || !original->hasLocalLinkage() ||
                            original->getCallingConv()!=CallingConv::Fast) :
         recordTablesOnly ? original->arg_size()>5 : !entrySelector && original->arg_size()<=5) ||
        call->getFunctionType() != original->getFunctionType() || call->isMustTailCall() ||
        call->hasOperandBundles() || original->hasFnAttribute(Attribute::Naked) ||
        original->hasFnAttribute(Attribute::AllocSize)) continue;
    unsigned pointers = 0;
    bool bindsSelector = false;
    std::vector<unsigned> bound;
    std::vector<std::pair<unsigned, Constant *>> constants;
    for (Argument &argument : original->args()) {
      unsigned index = argument.getArgNo();
      if (entrySelector && argument.getType()->isPointerTy()) {
        // Keep the actual array and its extent visible in the callee.
        // A null argument still needs to control an optional path.
        Value *actual = call->getArgOperand(index);
        if (!isEntryArray(actual) &&
            !(isa<ConstantPointerNull>(actual) && isEntrySelector(argument))) continue;
      } else if (entrySelector) {
        if (!isa<ConstantInt>(call->getArgOperand(index))) continue;
        if (isEntrySelector(argument)) bindsSelector = true;
        else if (original->arg_size() <= 5) continue;
      }
      if (!indexTablesOnly && !recordTablesOnly && argument.getType()->isIntegerTy() &&
          isa<ConstantInt>(call->getArgOperand(index))) {
        bound.push_back(index);
        constants.emplace_back(index, cast<Constant>(call->getArgOperand(index)));
        continue;
      }
      if (!argument.getType()->isPointerTy()) continue;
      auto descriptor = original->getAttributes().getParamAttr(index, "ebpfos.address.value");
      // Existing numeric/ignored/read address slots already fit the ordinary
      // argument record. Specialize only the remaining memory capabilities.
      if (!indexTablesOnly && descriptor.isStringAttribute() && (descriptor.getValueAsString() == "unused" ||
          descriptor.getValueAsString() == "read" || descriptor.getValueAsString() == "i64")) continue;
      ++pointers;
      auto *value = dyn_cast<Constant>(call->getArgOperand(index));
      auto *global = dyn_cast_or_null<GlobalVariable>(value);
      auto *array = global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
      auto *record = array ? dyn_cast<StructType>(array->getElementType()) : nullptr;
      bool scalarRecord = record && !record->isOpaque() && llvm::all_of(record->elements(),[](Type *type) {
        return type->isIntegerTy() && type->getIntegerBitWidth()<=64;
      });
      auto bytes = scalarRecord ? module.getDataLayout().getTypeAllocSize(record) : TypeSize::getFixed(0);
      bool literalRecord = argument.onlyReadsMemory() && global && scalarRecord && array->getNumElements() &&
          array->getNumElements()<=64 && !bytes.isScalable() && bytes.getFixedValue() &&
          bytes.getFixedValue()<=64 && !global->isThreadLocal() && !global->getAddressSpace() &&
          global->isConstant() && global->hasDefinitiveInitializer();
      bool fixed = value && (recordTablesOnly ? literalRecord : indexTablesOnly ? fixedIndexTableArgument(argument,value) :
          (isa<ConstantPointerNull>(value) || fixedArgumentAddress(value)));
      if (!argument.getType()->getPointerAddressSpace() && fixed &&
          !argument.hasByValAttr() && !argument.hasStructRetAttr() &&
          !argument.hasInAllocaAttr() && !argument.hasPreallocatedAttr()) {
        if (entrySelector) bindsSelector = true;
        bound.push_back(index);
        constants.emplace_back(index, value);
      }
    }
    // Wide calls also bind their other integer literals to fit the register ABI.
    if (entrySelector && (!bindsSelector || original->arg_size() - bound.size() > 5)) continue;
    if (entrySelector && !original->hasOneUse()) {
      // Repeated direct calls from one entry can share a single copy. Check
      // the entire use list before replacing any call, including uses as data.
      auto [it, first] = uniformCalls.try_emplace(original, false);
      if (first) it->second = llvm::all_of(original->uses(), [&](Use &use) {
        auto *site = dyn_cast<CallInst>(use.getUser());
        if (!site || !site->isCallee(&use) || site->getFunction() != call->getFunction() ||
            site->getFunctionType() != call->getFunctionType() || site->isMustTailCall() ||
            site->hasOperandBundles() || site->getCallingConv() != CallingConv::Fast) return false;
        for (unsigned i = 0; i < site->arg_size(); ++i) {
          Value *a = call->getArgOperand(i), *b = site->getArgOperand(i);
          if (a != b && (isa<ConstantInt, ConstantPointerNull>(a) ||
                         isa<ConstantInt, ConstantPointerNull>(b) ||
                         isEntryArray(a) || isEntryArray(b))) return false;
        }
        return true;
      });
      if (!it->second) continue;
    }
    unsigned boundPointers = llvm::count_if(bound, [&](unsigned index) {
      return original->getArg(index)->getType()->isPointerTy();
    });
    // A five-register body needs no scalar packet. Reserve its register only
    // when remaining inputs still require the existing packet ABI.
    if ((mode == ConstantArgumentMode::RegisterPressure && pointers <= 4) || bound.empty() ||
        (original->arg_size() - bound.size() > 5 && pointers - boundPointers > 4)) continue;
    if (llvm::any_of(instructions(*original), [entrySelector](Instruction &instruction) {
          auto *site = dyn_cast<CallBase>(&instruction);
          return site && (site->isMustTailCall() ||
                          (entrySelector && (site->cannotDuplicate() || site->isConvergent())));
        })) continue;
    auto *scope = original->getSubprogram();
    if (!scope || !scope->getType() || scope->getType()->getTypeArray().size() != original->arg_size() + 1) continue;
    auto signature = scope->getType()->getTypeArray();
    bool described = true;
    for (Argument &argument : original->args())
      described &= ::component_link::parameterTypeMatches(signature[argument.getArgNo()+1],
          argument.getType(), module.getDataLayout());
    if (!described) continue;
    // Equal bound positions with different globals or offsets need different
    // bodies. Keep the actual constants, including their GEPs, in the key.
    auto key = std::make_pair(original, constants);
    Function *copy = nullptr;
    if (auto found = copies.find(key); found != copies.end()) copy = found->second;
    else {
      ValueToValueMapTy values;
      std::string suffix;
      for (unsigned index : bound) {
        values[original->getArg(index)] = cast<Constant>(call->getArgOperand(index));
        suffix += "_" + std::to_string(index);
      }
      copy = CloneFunction(original, values);
      if(!specializeSourceInputMetadata(*original,*copy,std::map<unsigned,Constant *>(constants.begin(),constants.end()))) {
        copy->dropAllReferences();copy->eraseFromParent();continue;
      }
      bool nullOnly = llvm::all_of(constants, [](const auto &entry) {
        return isa<ConstantPointerNull>(entry.second);
      });
      copy->setName((nullOnly ? "__ebpfos_null_args_" : "__ebpfos_constant_args_") +
          original->getName() + suffix + (nullOnly ? "" : "_" + std::to_string(copies.size())));
      copy->setLinkage(GlobalValue::InternalLinkage);
      copy->setComdat(nullptr);
      SmallVector<AttributeSet, 8> parameters;
      SmallVector<Metadata *, 8> types{signature[0]};
      for (Argument &argument : original->args()) if (!is_contained(bound, argument.getArgNo())) {
        parameters.push_back(original->getAttributes().getParamAttrs(argument.getArgNo()));
        types.push_back(signature[argument.getArgNo()+1]);
      }
      copy->setAttributes(AttributeList::get(module.getContext(), original->getAttributes().getFnAttrs(),
          original->getAttributes().getRetAttrs(), parameters));
      if(recordTablesOnly)copy->addFnAttr("ebpfos.constant.record.input");
      DIBuilder debug(module, true);
      auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
      auto *clonedScope = copy->getSubprogram();
      auto *namedScope = DISubprogram::getDistinct(module.getContext(), clonedScope->getScope(),
          copy->getName(), copy->getName(), clonedScope->getFile(), clonedScope->getLine(), type,
          clonedScope->getScopeLine(), clonedScope->getContainingType(), clonedScope->getVirtualIndex(),
          clonedScope->getThisAdjustment(), clonedScope->getFlags(),
          clonedScope->getSPFlags() | DISubprogram::SPFlagLocalToUnit, clonedScope->getUnit(),
          clonedScope->getTemplateParams(), clonedScope->getDeclaration(), nullptr,
          clonedScope->getThrownTypes(), clonedScope->getAnnotations(), clonedScope->getTargetFuncName());
      rebaseDebugSubprogram(*copy, namedScope);
      clonedScope = namedScope;
      // CloneFunction retains source parameter indices. Bound parameters are
      // locals; remaining formals get their actual positions in this export.
      DenseMap<DILocalVariable *, DILocalVariable *> variables;
      auto remap = [&](DILocalVariable *variable) {
        if (variable->getScope() != clonedScope || !variable->getArg()) return variable;
        auto [found, fresh] = variables.try_emplace(variable, nullptr);
        if (fresh) {
          unsigned old = variable->getArg()-1;
          unsigned index = is_contained(bound, old) ? 0 : variable->getArg() - llvm::count_if(bound, [&](unsigned i) { return i < old; });
          found->second = DILocalVariable::get(module.getContext(), clonedScope, variable->getName(),
              variable->getFile(), variable->getLine(), variable->getType(), index,
              variable->getFlags(), variable->getAlignInBits(), variable->getAnnotations());
        }
        return found->second;
      };
      SmallVector<Metadata *, 8> retained;
      for (DINode *node : clonedScope->getRetainedNodes())
        retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
      for (Instruction &instruction : instructions(*copy)) {
        if (auto *value = dyn_cast<DbgVariableIntrinsic>(&instruction)) value->setVariable(remap(value->getVariable()));
        for (DPValue &value : instruction.getDbgValueRange()) value.setVariable(remap(value.getVariable()));
      }
      clonedScope->replaceType(type);
      clonedScope->replaceRetainedNodes(debug.getOrCreateArray(retained));
      // This is a separate partially bound export, with its remaining source
      // types. It is not interchangeable with the original full prototype.
      copy->setMetadata("ebpfos.source.value-abi", MDNode::get(module.getContext(), {type}));
      debug.finalize();
      // Bound inputs can make a source NULL guard constant. Close that real
      // control flow before rechecking numeric uses: an unreachable optional
      // output store must not invalidate the surviving scalar argument graph.
      // Fold only a constant integer condition; dynamic/poison conditions and
      // all reachable memory operations keep their ordinary obligations.
      auto fixedCondition = [&](Value *condition) -> ConstantInt * {
        if (entrySelector)
          if (auto *cmp = dyn_cast_or_null<ICmpInst>(condition))
            if (auto *mask = dyn_cast<BinaryOperator>(cmp->getOperand(0));
                mask && mask->getOpcode() == Instruction::And)
              if (auto *bits = dyn_cast_or_null<ConstantInt>(
                      ConstantFoldInstruction(mask, module.getDataLayout())))
                cmp->setOperand(0, bits);
        if (auto *instruction = dyn_cast<Instruction>(condition))
          return dyn_cast_or_null<ConstantInt>(ConstantFoldInstruction(instruction, module.getDataLayout()));
        return dyn_cast<ConstantInt>(condition);
      };
      for (BasicBlock &block : *copy) {
        // A select can join a literal field index with a dynamic one. Keep
        // both operand computations and forward only the selected value.
        if (entrySelector)
          for (Instruction &inst : make_early_inc_range(block))
            if (auto *select = dyn_cast<SelectInst>(&inst))
              if (auto *bit = fixedCondition(select->getCondition())) {
                select->replaceAllUsesWith(bit->isZero() ? select->getFalseValue() : select->getTrueValue());
                select->eraseFromParent();
              }
        auto *term = block.getTerminator();
        if (isa<SwitchInst>(term) || (isa<BranchInst>(term) && cast<BranchInst>(term)->isConditional()))
          if (auto *constant = fixedCondition(term->getOperand(0)))
            term->setOperand(0, constant);
        ConstantFoldTerminator(&block, true);
      }
      removeUnreachableBlocks(*copy);
      // Dead blocks may contain calls. Queue only surviving instructions.
      for (Instruction &instruction : instructions(*copy))
        if (auto *site = dyn_cast<CallInst>(&instruction)) pending.push_back(site);
      // Binding changes the use graph (including paths made constant-dead).
      // Retain copied scalar summaries only when this body's uses justify them.
      for (Argument &argument : copy->args())
        if (copy->getAttributes().getParamAttr(argument.getArgNo(),
                "ebpfos.numeric.graph").isStringAttribute() &&
            !numericAddressUses(argument))
          copy->removeParamAttr(argument.getArgNo(), "ebpfos.numeric.graph");
      copies.emplace(std::move(key), copy);
      ++changed;
      errs() << (nullOnly ? "NULL_ARGUMENT_SPECIALIZATION " : "CONSTANT_ARGUMENT_SPECIALIZATION ")
             << original->getName() << " -> " << copy->getName()
             << " arguments=" << bound.size() << '\n';
    }
    SmallVector<Value *, 8> arguments;
    SmallVector<AttributeSet, 8> parameters;
    for (unsigned index = 0; index < call->arg_size(); ++index) if (!is_contained(bound, index)) {
      arguments.push_back(call->getArgOperand(index));
      parameters.push_back(call->getAttributes().getParamAttrs(index));
    }
    IRBuilder<> builder(call);
    auto *replacement = builder.CreateCall(copy->getFunctionType(), copy, arguments);
    replacement->setCallingConv(call->getCallingConv());
    replacement->setTailCallKind(call->getTailCallKind());
    replacement->setAttributes(AttributeList::get(module.getContext(), call->getAttributes().getFnAttrs(),
        call->getAttributes().getRetAttrs(), parameters));
    replacement->copyIRFlags(call);
    replacement->copyMetadata(*call);
    replacement->setDebugLoc(call->getDebugLoc());
    replacement->takeName(call);
    call->replaceAllUsesWith(replacement);
    call->eraseFromParent();
  }
  return changed;
}
// The actual literal table is part of each source call. Inline only generated
// closed leaf bodies so existing record-value lowering can see that initializer
// in the caller. This preserves all effects and dynamic calls, adds no bound or
// pointer precondition, and leaves admission to the ordinary verifier.
inline unsigned inlineConstantRecordArguments(llvm::Module &module) {
  using namespace llvm;
  SmallVector<WeakTrackingVH,32> calls;SmallVector<Function *,16> bodies;
  for(Function &function:module)if(function.hasFnAttribute("ebpfos.constant.record.input")) {
    bodies.push_back(&function);
    for(User *user:function.users())if(auto *call=dyn_cast<CallInst>(user))
      if(call->getCalledFunction()==&function && !call->isMustTailCall() &&
          !call->hasOperandBundles())calls.push_back(call);
  }
  unsigned changed=0;
  for(auto &value:calls)if(auto *call=dyn_cast_or_null<CallInst>(value)) {
    InlineFunctionInfo info;
    if(InlineFunction(*call,info).isSuccess())++changed;
  }
  for(Function *function:bodies)if(function->use_empty())function->eraseFromParent();
  return changed;
}

} // namespace ebpfos
