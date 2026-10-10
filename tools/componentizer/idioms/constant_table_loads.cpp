// SPDX-License-Identifier: GPL-2.0-only
// Select the actual contents of small immutable tables, retaining pointer roots.
#include "constant_record_tables.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MathExtras.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/Utils/Local.h"
#include <optional>
using namespace llvm;
namespace {
// Only existing data addresses (or NULL) carry a pointer result. Function
// tables belong to call-target lowering; integer-to-pointer constants cannot
// establish data provenance here.
bool dataPointer(Constant *value, SmallPtrSetImpl<Constant *> &seen) {
  if (!seen.insert(value).second) return false;
  if (isa<ConstantPointerNull>(value) || isa<GlobalVariable>(value)) return true;
  if (auto *alias = dyn_cast<GlobalAlias>(value))
    return dataPointer(alias->getAliasee(), seen);
  auto *expression = dyn_cast<ConstantExpr>(value);
  return expression && (expression->getOpcode() == Instruction::GetElementPtr ||
      expression->getOpcode() == Instruction::BitCast) &&
      dataPointer(cast<Constant>(expression->getOperand(0)), seen);
}
struct Table {
  Value *index;
  uint64_t stride;
  SmallVector<Constant *, 32> values;
  SmallVector<bool, 32> reachable;
};
std::optional<Table> table(LoadInst &load, const DataLayout &layout) {
  if (load.isVolatile() || load.isAtomic() || load.getPointerAddressSpace() != 0)
    return std::nullopt;
  auto *address = dyn_cast<GEPOperator>(load.getPointerOperand());
  if (!address || address->getNumIndices() != 2) return std::nullopt;
  auto *global = dyn_cast<GlobalVariable>(address->getPointerOperand());
  auto *array = global ? dyn_cast<ArrayType>(global->getValueType()) : nullptr;
  auto *first = dyn_cast<ConstantInt>(address->getOperand(1));
  if (!array || !global->isConstant() || !global->hasDefinitiveInitializer() ||
      global->isThreadLocal() || global->getAddressSpace() != 0 ||
      address->getSourceElementType() != array || !first || !first->isZero() ||
      !array->getNumElements() ||
      load.getType() != array->getElementType()) return std::nullopt;
  auto *type = load.getType();
  if (!((type->isIntegerTy() && type->getIntegerBitWidth() <= 64) ||
        (type->isPointerTy() && type->getPointerAddressSpace() == 0))) return std::nullopt;
  // Narrow integer cells fit several logical values in one scalar word.
  // Keep the existing 32-word selection budget; pointer tables are unchanged.
  unsigned cells = type->isIntegerTy() && isPowerOf2_64(type->getIntegerBitWidth()) ?
      64 / type->getIntegerBitWidth() : 1;
  if (divideCeil(array->getNumElements(), uint64_t(cells)) > 32) return std::nullopt;
  auto stride = layout.getTypeAllocSize(type);
  if (stride.isScalable() || !isPowerOf2_64(stride.getFixedValue()) ||
      stride.getFixedValue() > 8) return std::nullopt;
  Table result{address->getOperand(2), stride.getFixedValue(), {}, {}};
  for (unsigned i = 0; i < array->getNumElements(); ++i) {
    Constant *value = global->getInitializer()->getAggregateElement(i);
    if (!value || value->getType() != type ||
        (type->isIntegerTy() && !isa<ConstantInt>(value))) return std::nullopt;
    if (type->isPointerTy()) {
      SmallPtrSet<Constant *, 8> seen;
      if (!dataPointer(value, seen)) return std::nullopt;
    }
    result.values.push_back(value);
    result.reachable.push_back(true);
  }
  // Source optimization can replace a NULL test with an index test. Keep
  // those dominating facts when selecting pointers, rather than asking the
  // verifier to recover them across changes in scalar width. An index wider
  // than the GEP multiplication period can wrap onto an element: do not
  // discard such an alternative from a comparison with the unwrapped index.
  Value *key = result.index;
  bool signedIndex = true; // GEP sign-extends its index.
  if (auto *extend = dyn_cast<CastInst>(key)) {
    if (isa<ZExtInst>(extend) || isa<SExtInst>(extend)) {
      signedIndex = isa<SExtInst>(extend);
      key = extend->getOperand(0);
    }
  }
  unsigned width = key->getType()->getIntegerBitWidth();
  unsigned period = 64 - Log2_64(result.stride);
  if (width <= period)
    for (unsigned i = 0; i < result.values.size(); ++i) {
      if (!isUIntN(width - unsigned(signedIndex), i)) {
        result.reachable[i] = false;
        continue;
      }
      auto implied = isImpliedByDomCondition(CmpInst::ICMP_EQ, key,
          ConstantInt::get(key->getType(), i), &load, layout);
      if (implied && !*implied) result.reachable[i] = false;
    }
  return result;
}
struct ConstantTables : PassInfoMixin<ConstantTables> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &analyses) {
    if (!Triple(module.getTargetTriple()).isBPF()) return PreservedAnalyses::all();
    const auto &layout = module.getDataLayout();
    if (layout.getPointerSizeInBits(0) != 64 || layout.getIndexSizeInBits(0) != 64 ||
        layout.isNonIntegralAddressSpace(0)) return PreservedAnalyses::all();
    unsigned pointers = 0, integers = 0, functions = 0;
    auto &functionAnalyses=analyses.getResult<FunctionAnalysisManagerModuleProxy>(module).getManager();
    for (Function &function : module) {
      if(function.isDeclaration())continue;
      unsigned records=ebpfos::lowerConstantRecordTables(function,functionAnalyses);
      if(records)functionAnalyses.invalidate(function,PreservedAnalyses::none());
      integers+=records;
      SmallVector<std::pair<LoadInst *, Table>, 8> loads;
      for (Instruction &instruction : instructions(function))
        if (auto *load = dyn_cast<LoadInst>(&instruction))
          if (auto source = table(*load, layout)) loads.emplace_back(load, *source);
      bool changed = records!=0;
      for (auto &[load, sourceValue] : loads) {
        Table *source = &sourceValue;
        IRBuilder<> builder(load); builder.SetCurrentDebugLocation(load->getDebugLoc());
        Value *index = builder.CreateSExtOrTrunc(source->index, builder.getInt64Ty());
        // GEP multiplication wraps at the index width when it is not inbounds.
        // Huge indices can therefore name a real element. Normalize that
        // arithmetic, rather than assuming the source index is in range.
        auto mask = APInt::getLowBitsSet(64, 64 - Log2_64(source->stride));
        index = builder.CreateAnd(index, ConstantInt::get(module.getContext(), mask));
        // The actual GlobalVariable allocation, not merely the GEP's array
        // spelling, fixes the valid load locations. Other addresses cannot
        // legally dereference this LLVM object. Choosing an existing table
        // value there is an undefined-behavior refinement. Keep initializer
        // value facts (especially non-NULL) that earlier source optimization
        // may have used; introducing a new NULL can leave its old index-based
        // NULL test unable to refine the selected pointer.
        Constant *fallback = source->values.front();
        if (load->getType()->isPointerTy())
          for (Constant *value : source->values)
            if (!value->isNullValue()) {fallback = value; break;}
        Value *result = fallback;
        if (load->getType()->isIntegerTy()) {
          if (source->values.size() > 32) {
            unsigned bits = load->getType()->getIntegerBitWidth(), cells = 64 / bits;
            SmallVector<Constant *, 32> words;
            for (unsigned begin = 0; begin < source->values.size(); begin += cells) {
              APInt packed(64, 0);
              for (unsigned lane = 0; lane < cells; ++lane) {
                auto *value = cast<ConstantInt>(begin + lane < source->values.size() ?
                    source->values[begin + lane] : fallback);
                packed |= value->getValue().zext(64).shl(lane * bits);
              }
              words.push_back(ConstantInt::get(module.getContext(), packed));
            }
            Value *wordIndex = builder.CreateLShr(index, Log2_64(cells), "table.word.index");
            Value *word = words.front();
            for (unsigned i = 1; i < words.size(); ++i)
              word = builder.CreateSelect(builder.CreateICmpEQ(wordIndex, builder.getInt64(i)),
                  words[i], word, "table.word");
            Value *lane = builder.CreateAnd(index, builder.getInt64(cells - 1));
            Value *shift = builder.CreateShl(lane, Log2_64(bits));
            // The masked lane keeps the shift below 64. Packing uses logical
            // integer values, independent of the source target's byte order.
            result = builder.CreateTrunc(builder.CreateLShr(word, shift), load->getType(),
                "table.cell");
          } else {
            for (unsigned i = 0; i < source->values.size(); ++i) {
              if (!source->reachable[i]) continue;
              result = builder.CreateSelect(builder.CreateICmpEQ(index, builder.getInt64(i)),
                  source->values[i], result, "table.value");
            }
          }
          ++integers;
        } else {
          // Keep actual pointer alternatives in CFG/PHI form. A scalar
          // bit-mask implementation of a pointer select loses its capability.
          BasicBlock *before = load->getParent();
          BasicBlock *after = before->splitBasicBlock(load, "table.result");
          before->getTerminator()->eraseFromParent();
          auto *phi = PHINode::Create(load->getType(), source->values.size()+1,
              "table.pointer", &*after->begin());
          phi->setDebugLoc(load->getDebugLoc());
          BasicBlock *next = before;
          for (unsigned i = 0; i < source->values.size(); ++i) {
            if (!source->reachable[i]) continue;
            auto *yes = BasicBlock::Create(module.getContext(), "table.element", &function, after);
            auto *no = BasicBlock::Create(module.getContext(), "table.next", &function, after);
            builder.SetInsertPoint(next);
            builder.CreateCondBr(builder.CreateICmpEQ(index, builder.getInt64(i)), yes, no);
            builder.SetInsertPoint(yes); builder.CreateBr(after);
            phi->addIncoming(source->values[i], yes); next = no;
          }
          builder.SetInsertPoint(next); builder.CreateBr(after);
          phi->addIncoming(cast<Constant>(result), next); result = phi; ++pointers;
        }
        auto *oldAddress = dyn_cast<Instruction>(load->getPointerOperand());
        load->replaceAllUsesWith(result); load->eraseFromParent(); changed = true;
        if (oldAddress) RecursivelyDeleteTriviallyDeadInstructions(oldAddress);
      }
      functions += changed;
    }
    // Dead private pointer tables can contain data relocations the program
    // no longer needs. Ordinary IR dead-global elimination removes them;
    // visible storage and every remaining address use are preserved.
    if (functions) GlobalDCEPass().run(module, analyses);
    outs() << json::Value(json::Object{{"pointer_table_loads", pointers},
        {"integer_table_loads", integers}, {"functions", functions}}) << '\n';
    return functions ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "constant-table-loads", LLVM_VERSION_STRING,
    [](PassBuilder &builder) { builder.registerPipelineParsingCallback(
      [](StringRef name, ModulePassManager &passes, ArrayRef<PassBuilder::PipelineElement>) {
        if (name != "ebpfos-constant-table-loads") return false;
        passes.addPass(ConstantTables()); return true;
      }); }};
}
