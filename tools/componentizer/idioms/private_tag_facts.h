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

inline void appendTagDebugType(Function &function, bool withBase = false) {
  auto *old = function.getSubprogram();
  if (!old || !old->getType()) return;
  DIBuilder debug(*function.getParent());
  SmallVector<Metadata *, 8> types;
  for (Metadata *type : old->getType()->getTypeArray()) types.push_back(type);
  auto *tagType = debug.createBasicType("tag_bits", 64, dwarf::DW_ATE_unsigned);
  types.push_back(tagType);
  DIType *baseType = nullptr;
  if (withBase) {
    auto *byte = debug.createBasicType("unsigned char", 8, dwarf::DW_ATE_unsigned_char);
    baseType = debug.createPointerType(byte, 64);
    types.push_back(baseType);
  }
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
  auto *argument = function.getArg(function.arg_size() - 1 - unsigned(withBase));
  auto *variable = debug.createParameterVariable(scope, "tag_bits", argument->getArgNo() + 1,
      scope->getFile(), scope->getLine(), tagType, true);
  // Finalized subprograms do not acquire DIBuilder's new retained variable
  // automatically. BTF needs its parameter name as well as the real type.
  retained.push_back(variable);
  scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
  debug.insertDbgValueIntrinsic(argument, variable, debug.createExpression(),
      DILocation::get(function.getContext(), scope->getLine(), 0, scope),
      &*function.getEntryBlock().getFirstInsertionPt());
  if (withBase) {
    auto *base = function.getArg(function.arg_size() - 1);
    auto *description = debug.createParameterVariable(scope, "byte_base", base->getArgNo() + 1,
        scope->getFile(), scope->getLine(), baseType, true);
    retained.push_back(description);
    scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    debug.insertDbgValueIntrinsic(base, description, debug.createExpression(),
        DILocation::get(function.getContext(), scope->getLine(), 0, scope),
        &*function.getEntryBlock().getFirstInsertionPt());
  }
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
          (load && load != slot)) {
        unsupported = true; break;
      }
      // Proper low-bit masks are nested. Carry the largest projection, then
      // retain each source discriminator's exact mask in the callee.
      load = slot; mask |= bits->getValue(); tests.push_back(op);
    }
    if (unsupported || !load) continue;
    SmallVector<SelectInst *, 4> decoders;
    for (Instruction &instruction : instructions(function)) {
      auto *choice = dyn_cast<SelectInst>(&instruction);
      auto *condition = choice ? dyn_cast<ICmpInst>(choice->getCondition()) : nullptr;
      auto *decoded = choice ? dyn_cast<IntToPtrInst>(choice->getTrueValue()) : nullptr;
      if (!condition || condition->getPredicate() != ICmpInst::ICMP_EQ || !decoded ||
          !isa<ConstantPointerNull>(choice->getFalseValue()) ||
          decoded->getAddressSpace() != 0) continue;
      auto *projection = dyn_cast<BinaryOperator>(condition->getOperand(0));
      auto *tag = dyn_cast<ConstantInt>(condition->getOperand(1));
      if (!projection || !tag) {
        projection = dyn_cast<BinaryOperator>(condition->getOperand(1));
        tag = dyn_cast<ConstantInt>(condition->getOperand(0));
      }
      if (!projection || !llvm::is_contained(tests, projection) ||
          !tag || tag->getBitWidth() != 64 || tag->getValue().ugt(mask)) continue;
      auto *projectionMask = dyn_cast<ConstantInt>(projection->getOperand(1));
      if (!projectionMask) projectionMask = dyn_cast<ConstantInt>(projection->getOperand(0));
      if (!projectionMask || projectionMask->getValue() != mask) continue;
      auto *sum = dyn_cast<BinaryOperator>(decoded->getOperand(0));
      if (!sum || sum->getOpcode() != Instruction::Add) continue;
      auto *word = dyn_cast<PtrToIntInst>(sum->getOperand(0));
      auto *delta = dyn_cast<ConstantInt>(sum->getOperand(1));
      if (!word || !delta) {
        word = dyn_cast<PtrToIntInst>(sum->getOperand(1));
        delta = dyn_cast<ConstantInt>(sum->getOperand(0));
      }
      if (!word || word->getPointerOperand() != load || !delta ||
          delta->getBitWidth() != 64 || delta->getValue() != -tag->getValue()) continue;
      decoders.push_back(choice);
    }
    int64_t fieldOffset = 0;
    auto *parameter = dyn_cast<Argument>(GetPointerBaseWithConstantOffset(
        load->getPointerOperand(), fieldOffset, layout));
    if (!parameter || parameter->getParent() != function) continue;
    SmallVector<CallInst *, 8> calls;
    SmallVector<std::shared_ptr<TagExpression>, 8> facts;
    SmallVector<Value *, 8> bases;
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
      // A low-bit projection alone cannot recover an arbitrary pointee.
      // Only p+t with an actual aligned global/stack base and a complete
      // offset confined to this mask can select p when the source tag == t.
      Value *base = nullptr;
      if (!decoders.empty())
        if (auto *gep = dyn_cast<GEPOperator>(store->getValueOperand())) {
          Value *candidate = gep->getPointerOperand();
          MapVector<Value *, APInt> offsets;
          APInt constant(64, 0);
          if ((isa<GlobalVariable>(candidate) || isa<AllocaInst>(candidate)) &&
              gep->getPointerAddressSpace() == 0 &&
              layout.getIndexTypeSizeInBits(gep->getType()) == 64 &&
              mask.ult(APInt(64, getKnownAlignment(candidate, layout, call).value())) &&
              gep->collectOffset(layout, 64, offsets, constant) && constant.isZero() &&
              offsets.size() == 1 && offsets.front().second.isOne() &&
              offsets.front().first->getType()->isIntegerTy(64)) {
            KnownBits known = computeKnownBits(offsets.front().first, layout, 0, nullptr, call);
            if ((known.Zero | mask).isAllOnes()) base = candidate;
          }
        }
      bases.push_back(base);
    }
    if (unsupported || calls.empty()) continue;
    bool withBase = !decoders.empty() && function->arg_size() <= 3 &&
        llvm::all_of(bases, [](Value *base) { return base != nullptr; });
    SmallVector<Type *, 8> arguments(function->getFunctionType()->params());
    arguments.push_back(Type::getInt64Ty(module.getContext()));
    if (withBase) arguments.push_back(PointerType::getUnqual(module.getContext()));
    auto *replacement = Function::Create(FunctionType::get(function->getReturnType(), arguments, false),
        function->getLinkage(), "", module);
    replacement->copyAttributesFrom(function);
    ValueToValueMapTy mapping;
    for (Argument &argument : function->args()) {
      auto *copy = replacement->getArg(argument.getArgNo());
      copy->setName(argument.getName()); mapping[&argument] = copy;
    }
    replacement->getArg(function->arg_size())->setName("tag_bits");
    if (withBase) replacement->getArg(function->arg_size() + 1)->setName("byte_base");
    SmallVector<ReturnInst *, 8> returns;
    CloneFunctionInto(replacement, function, mapping, CloneFunctionChangeType::LocalChangesOnly, returns);
    appendTagDebugType(*replacement, withBase);
    if (withBase) {
      for (SelectInst *decoder : decoders)
        cast<SelectInst>(mapping[decoder])->setTrueValue(replacement->getArg(function->arg_size() + 1));
      errs() << "private_tag_base " << function->getName() << " decoders=" << decoders.size()
             << " callers=" << calls.size() << '\n';
    }
    for (BinaryOperator *test : tests) {
      auto *copy = cast<Instruction>(mapping[test]);
      auto *bits = dyn_cast<ConstantInt>(test->getOperand(1));
      if (!bits) bits = cast<ConstantInt>(test->getOperand(0));
      IRBuilder<> builder(copy);
      builder.SetCurrentDebugLocation(copy->getDebugLoc());
      Value *projection = replacement->getArg(function->arg_size());
      if (bits->getValue() != mask) projection = builder.CreateAnd(projection, bits);
      copy->replaceAllUsesWith(projection);
      copy->eraseFromParent();
    }
    for (unsigned index = 0; index < calls.size(); ++index) {
      CallInst *call = calls[index];
      Value *tag = emitTagExpression(facts[index], call);
      SmallVector<Value *, 8> values(call->args()); values.push_back(tag);
      if (withBase) values.push_back(bases[index]);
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
