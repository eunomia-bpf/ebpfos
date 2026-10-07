// SPDX-License-Identifier: GPL-2.0-only
// Transfer proven low bits through private read-only calls, not pointer trust.
#pragma once
#include "../debug_linkage.h"
#include "llvm/Analysis/CaptureTracking.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/CFG.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <memory>
namespace ebpfos {
using namespace llvm;

struct TagExpression {
  enum Kind { Zero, Integer, Offset, Select, Phi } kind;
  Value *source;
  APInt mask;
  APInt constant;
  MapVector<Value *, APInt> offsets;
  SmallVector<std::shared_ptr<TagExpression>, 4> inputs;
  TagExpression(Kind kind, Value *source, const APInt &mask)
      : kind(kind), source(source), mask(mask), constant(mask.getBitWidth(), 0) {}
};

inline std::shared_ptr<TagExpression> tagExpression(Value *pointer,
    const APInt &mask, const DataLayout &layout, SmallPtrSetImpl<Value *> &path) {
  if (!pointer->getType()->isPointerTy() ||
      layout.isNonIntegralPointerType(pointer->getType()) ||
      layout.getPointerTypeSizeInBits(pointer->getType()) != mask.getBitWidth() ||
      !path.insert(pointer).second) return {};
  std::shared_ptr<TagExpression> expression;
  if (isa<ConstantPointerNull>(pointer) ||
      mask.ult(APInt(mask.getBitWidth(), getKnownAlignment(pointer, layout).value()))) {
    expression = std::make_shared<TagExpression>(TagExpression::Zero, pointer, mask);
  } else if (auto *cast = dyn_cast<IntToPtrInst>(pointer)) {
    if (cast->getOperand(0)->getType()->getIntegerBitWidth() == mask.getBitWidth())
      expression = std::make_shared<TagExpression>(TagExpression::Integer, cast->getOperand(0), mask);
  } else if (auto *gep = dyn_cast<GEPOperator>(pointer)) {
    if (layout.getIndexTypeSizeInBits(pointer->getType()) == mask.getBitWidth() &&
        mask.ult(APInt(mask.getBitWidth(), getKnownAlignment(gep->getPointerOperand(), layout).value()))) {
      expression = std::make_shared<TagExpression>(TagExpression::Offset, pointer, mask);
      if (!gep->collectOffset(layout, mask.getBitWidth(), expression->offsets,
                              expression->constant)) expression.reset();
    }
  } else if (auto *select = dyn_cast<SelectInst>(pointer)) {
    expression = std::make_shared<TagExpression>(TagExpression::Select, pointer, mask);
    for (Value *input : {select->getTrueValue(), select->getFalseValue()}) {
      auto child = tagExpression(input, mask, layout, path);
      if (!child) { expression.reset(); break; }
      expression->inputs.push_back(child);
    }
  } else if (auto *phi = dyn_cast<PHINode>(pointer)) {
    expression = std::make_shared<TagExpression>(TagExpression::Phi, pointer, mask);
    for (Value *input : phi->incoming_values()) {
      auto child = tagExpression(input, mask, layout, path);
      if (!child) { expression.reset(); break; }
      expression->inputs.push_back(child);
    }
  }
  path.erase(pointer);
  return expression;
}

inline Value *emitTagExpression(const std::shared_ptr<TagExpression> &expression,
                                Instruction *before) {
  IRBuilder<> builder(before);
  builder.SetCurrentDebugLocation(before->getDebugLoc());
  auto *type = builder.getIntNTy(expression->mask.getBitWidth());
  if (expression->kind == TagExpression::Zero) return ConstantInt::get(type, 0);
  if (expression->kind == TagExpression::Integer)
    return builder.CreateAnd(expression->source, ConstantInt::get(type, expression->mask));
  if (expression->kind == TagExpression::Offset) {
    Value *offset = ConstantInt::get(type, expression->constant);
    for (auto &term : expression->offsets) {
      Value *index = builder.CreateSExtOrTrunc(term.first, type);
      offset = builder.CreateAdd(offset, builder.CreateMul(index,
                                      ConstantInt::get(type, term.second)));
    }
    return builder.CreateAnd(offset, ConstantInt::get(type, expression->mask));
  }
  if (expression->kind == TagExpression::Select) {
    auto *select = cast<SelectInst>(expression->source);
    Value *yes = emitTagExpression(expression->inputs[0], before);
    Value *no = emitTagExpression(expression->inputs[1], before);
    return builder.CreateSelect(select->getCondition(), yes, no);
  }
  auto *original = cast<PHINode>(expression->source);
  auto *phi = PHINode::Create(type, original->getNumIncomingValues(), "tag.bits", original);
  phi->setDebugLoc(original->getDebugLoc());
  for (unsigned index = 0; index < original->getNumIncomingValues(); ++index) {
    BasicBlock *block = original->getIncomingBlock(index);
    phi->addIncoming(emitTagExpression(expression->inputs[index], block->getTerminator()), block);
  }
  return phi;
}

// Every predecessor path must reach the same store, without an intervening
// possible write. Cycles, divergent stores and unknown aliases are excluded.
inline StoreInst *walkTagStore(BasicBlock *block, BasicBlock::iterator it,
    Value *object, int64_t target, const DataLayout &layout,
    SmallPtrSetImpl<BasicBlock *> &path) {
  if (!path.insert(block).second) return nullptr;
  auto finish = [&](StoreInst *result) { path.erase(block); return result; };
  for (; it != block->begin();) {
    Instruction &instruction = *--it;
    if (!instruction.mayWriteToMemory()) continue;
    auto *store = dyn_cast<StoreInst>(&instruction);
    if (!store || store->isVolatile() || store->isAtomic()) return finish(nullptr);
    int64_t offset = 0;
    Value *base = GetPointerBaseWithConstantOffset(store->getPointerOperand(), offset, layout);
    if (base != object) {
      if (isa<AllocaInst>(base) || isa<GlobalVariable>(base)) continue;
      return finish(nullptr);
    }
    if (!store->getValueOperand()->getType()->isSized()) return finish(nullptr);
    TypeSize bytes = layout.getTypeStoreSize(store->getValueOperand()->getType());
    if (bytes.isScalable() || bytes.getFixedValue() > INT64_MAX) return finish(nullptr);
    if (offset == target && bytes == 8 && store->getValueOperand()->getType()->isPointerTy())
      return finish(store);
    int64_t end = 0;
    if (AddOverflow(offset, int64_t(bytes.getFixedValue()), end) ||
        (offset < target + 8 && target < end)) return finish(nullptr);
  }
  StoreInst *result = nullptr;
  for (BasicBlock *predecessor : predecessors(block)) {
    auto *store = walkTagStore(predecessor, predecessor->end(), object, target, layout, path);
    if (!store || (result && result != store)) return finish(nullptr);
    result = store;
  }
  return finish(result);
}

inline StoreInst *reachingTagStore(CallInst *call, unsigned parameter,
                                  int64_t fieldOffset, const DataLayout &layout) {
  int64_t baseOffset = 0, target = 0, end = 0;
  Value *object = GetPointerBaseWithConstantOffset(call->getArgOperand(parameter), baseOffset, layout);
  if (!isa<AllocaInst>(object) || PointerMayBeCaptured(object, true, true) ||
      AddOverflow(baseOffset, fieldOffset, target) || AddOverflow(target, int64_t(8), end))
    return nullptr;
  SmallPtrSet<BasicBlock *, 16> path;
  return walkTagStore(call->getParent(), call->getIterator(), object, target, layout, path);
}

inline void appendTagDebugType(Function &function) {
  auto *old = function.getSubprogram();
  if (!old || !old->getType()) return;
  DIBuilder debug(*function.getParent());
  SmallVector<Metadata *, 8> types;
  for (Metadata *type : old->getType()->getTypeArray()) types.push_back(type);
  auto *tagType = debug.createBasicType("tag_bits", 64, dwarf::DW_ATE_unsigned);
  types.push_back(tagType);
  auto *scope = MDNode::replaceWithDistinct(old->clone());
  scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(types)));
  DebugLinkageScopes remap(old, scope);
  SmallVector<Metadata *, 8> retained;
  for (DINode *node : old->getRetainedNodes()) retained.push_back(remap.map(node));
  scope->replaceRetainedNodes(MDTuple::get(function.getContext(), retained));
  for (Instruction &instruction : instructions(function)) {
    if (auto loc = instruction.getDebugLoc())
      instruction.setDebugLoc(DebugLoc(cast<DILocation>(remap.map(loc.get()))));
    if (auto *loop = instruction.getMetadata(LLVMContext::MD_loop))
      instruction.setMetadata(LLVMContext::MD_loop, cast<MDNode>(remap.map(loop)));
    if (auto *variable = dyn_cast<DbgVariableIntrinsic>(&instruction))
      variable->setVariable(cast<DILocalVariable>(remap.map(variable->getVariable())));
    else if (auto *label = dyn_cast<DbgLabelInst>(&instruction))
      label->setArgOperand(0, MetadataAsValue::get(function.getContext(), remap.map(label->getLabel())));
    for (DPValue &value : instruction.getDbgValueRange()) {
      value.setVariable(cast<DILocalVariable>(remap.map(value.getVariable())));
      if (auto loc = value.getDebugLoc())
        value.setDebugLoc(DebugLoc(cast<DILocation>(remap.map(loc.get()))));
    }
  }
  function.setSubprogram(scope);
  auto *argument = function.getArg(function.arg_size() - 1);
  auto *variable = debug.createParameterVariable(scope, "tag_bits", function.arg_size(),
      scope->getFile(), scope->getLine(), tagType, true);
  // Finalized subprograms do not acquire DIBuilder's new retained variable
  // automatically. BTF needs its parameter name as well as the real type.
  retained.push_back(variable);
  scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
  debug.insertDbgValueIntrinsic(argument, variable, debug.createExpression(),
      DILocation::get(function.getContext(), scope->getLine(), 0, scope),
      &*function.getEntryBlock().getFirstInsertionPt());
  debug.finalize();
}

inline unsigned transferPrivateTagFacts(Module &module) {
  const DataLayout &layout = module.getDataLayout();
  SmallVector<Function *, 16> functions;
  for (Function &function : module) if (!function.isDeclaration()) functions.push_back(&function);
  unsigned changed = 0;
  for (Function *function : functions) {
    if (!function->hasLocalLinkage() || function->isVarArg() || function->arg_size() >= 5 ||
        !function->onlyReadsMemory()) continue;
    LoadInst *load = nullptr;
    APInt mask(64, 0);
    SmallVector<BinaryOperator *, 4> tests;
    bool unsupported = false;
    for (Instruction &instruction : instructions(function)) {
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        auto *callee = call->getCalledFunction();
        if (!callee || !callee->isIntrinsic()) { unsupported = true; break; }
      }
      auto *op = dyn_cast<BinaryOperator>(&instruction);
      if (!op || op->getOpcode() != Instruction::And) continue;
      auto *integer = dyn_cast<PtrToIntInst>(op->getOperand(0));
      auto *bits = dyn_cast<ConstantInt>(op->getOperand(1));
      if (!integer || !bits) {
        integer = dyn_cast<PtrToIntInst>(op->getOperand(1));
        bits = dyn_cast<ConstantInt>(op->getOperand(0));
      }
      auto *slot = integer ? dyn_cast<LoadInst>(integer->getPointerOperand()) : nullptr;
      if (!slot || !bits || bits->getBitWidth() != 64 || bits->isZero() ||
          bits->isMinusOne() || !bits->getValue().isMask()) continue;
      if (slot->isVolatile() || slot->isAtomic() ||
          layout.isNonIntegralPointerType(slot->getType()) ||
          layout.getPointerTypeSizeInBits(slot->getType()) != 64 ||
          (load && (load != slot || mask != bits->getValue()))) {
        unsupported = true; break;
      }
      load = slot; mask = bits->getValue(); tests.push_back(op);
    }
    if (unsupported || !load) continue;
    int64_t fieldOffset = 0;
    auto *parameter = dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
        load->getPointerOperand(), fieldOffset, layout));
    if (!parameter || parameter->getParent() != function) continue;
    SmallVector<CallInst *, 8> calls;
    SmallVector<std::shared_ptr<TagExpression>, 8> facts;
    for (User *user : function->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledFunction() != function || call->isMustTailCall() ||
          call->getNumOperandBundles() ||
          call->getFunction() == function) { unsupported = true; break; }
      auto *store = reachingTagStore(call, parameter->getArgNo(), fieldOffset, layout);
      if (!store) { unsupported = true; break; }
      SmallPtrSet<Value *, 16> path;
      auto fact = tagExpression(store->getValueOperand(), mask, layout, path);
      if (!fact) { unsupported = true; break; }
      calls.push_back(call); facts.push_back(fact);
    }
    if (unsupported || calls.empty()) continue;
    SmallVector<Type *, 8> arguments(function->getFunctionType()->params());
    arguments.push_back(Type::getInt64Ty(module.getContext()));
    auto *replacement = Function::Create(FunctionType::get(function->getReturnType(), arguments, false),
        function->getLinkage(), "", module);
    replacement->copyAttributesFrom(function);
    ValueToValueMapTy mapping;
    for (Argument &argument : function->args()) {
      auto *copy = replacement->getArg(argument.getArgNo());
      copy->setName(argument.getName()); mapping[&argument] = copy;
    }
    replacement->getArg(function->arg_size())->setName("tag_bits");
    SmallVector<ReturnInst *, 8> returns;
    CloneFunctionInto(replacement, function, mapping, CloneFunctionChangeType::LocalChangesOnly, returns);
    appendTagDebugType(*replacement);
    for (BinaryOperator *test : tests) {
      auto *copy = cast<Instruction>(mapping[test]);
      copy->replaceAllUsesWith(replacement->getArg(function->arg_size()));
      copy->eraseFromParent();
    }
    for (unsigned index = 0; index < calls.size(); ++index) {
      CallInst *call = calls[index];
      Value *tag = emitTagExpression(facts[index], call);
      SmallVector<Value *, 8> values(call->args()); values.push_back(tag);
      IRBuilder<> builder(call); builder.SetCurrentDebugLocation(call->getDebugLoc());
      auto *updated = builder.CreateCall(replacement, values);
      updated->setCallingConv(call->getCallingConv());
      updated->setAttributes(call->getAttributes());
      updated->setTailCallKind(call->getTailCallKind());
      call->replaceAllUsesWith(updated); call->eraseFromParent();
    }
    replacement->takeName(function);
    errs() << "private_tag_facts " << replacement->getName() << " field_offset="
           << fieldOffset << " mask=" << mask << " callers=" << calls.size() << '\n';
    function->eraseFromParent(); ++changed;
  }
  errs() << "PRIVATE_TAG_FACTS functions=" << changed << '\n';
  return changed;
}
} // namespace ebpfos
