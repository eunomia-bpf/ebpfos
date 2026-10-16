// SPDX-License-Identifier: GPL-2.0-only
// Keep a pure scalar calculation independently verifiable.
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <functional>
#include "shared_scalar_calls.h"
#include "narrow_bit_search.h"

namespace ebpfos {
template <bool general>
struct ScalarCalculations : llvm::PassInfoMixin<ScalarCalculations<general>> {
  llvm::PreservedAnalyses run(llvm::Module &module, llvm::ModuleAnalysisManager &) {
    using namespace llvm;
    SmallVector<Function *,16> originals;
    for (auto &function:module)
      if (!function.isDeclaration()) originals.push_back(&function);
    unsigned outlined=0;
    for (auto *function:originals) {
      auto *parent=function->getSubprogram();
      if (!parent || !parent->getUnit()) continue;
      SmallVector<WeakTrackingVH,16> shifts;
      for (auto &block:*function) for (auto &instruction:block)
        if (general ? (instruction.getType()->isIntegerTy(32) ||
                       instruction.getType()->isIntegerTy(64)) :
            ((instruction.getOpcode()==Instruction::Shl ||
             instruction.getOpcode()==Instruction::LShr ||
             instruction.getOpcode()==Instruction::AShr) &&
            !isa<Constant>(instruction.getOperand(1)))) shifts.push_back(&instruction);
      // Try maximal expressions first. Deleted interior nodes are tracked;
      // a remaining shared calculation may still be outlined independently.
      if (general) std::reverse(shifts.begin(), shifts.end());
      for (auto &handle:shifts) {
        Value *value=handle;
        auto *shift=dyn_cast_or_null<Instruction>(value);
        if (!shift) continue;
        SmallPtrSet<Instruction *,32> nodes;
        SmallPtrSet<Value *,8> roots;
        std::function<void(Value *)> visit=[&](Value *value) {
          if (isa<Constant>(value)) return;
          auto *instruction=dyn_cast<Instruction>(value);
          bool pure=false;
          if (instruction && instruction->getParent()==shift->getParent()) {
            switch (instruction->getOpcode()) {
            case Instruction::And: case Instruction::Or: case Instruction::Xor:
            case Instruction::Add: case Instruction::Shl:
            case Instruction::LShr: case Instruction::AShr:
            case Instruction::Trunc: case Instruction::ZExt: case Instruction::SExt:
            case Instruction::Select: case Instruction::ICmp:
            case Instruction::InsertElement: case Instruction::ExtractElement:
              pure=true; break;
            default:
              if (auto *intrinsic=dyn_cast<IntrinsicInst>(instruction))
                pure=intrinsic->getIntrinsicID()==Intrinsic::vector_reduce_or;
            }
          }
          if (pure) {
            if (nodes.insert(instruction).second)
              for (Value *operand:instruction->operands()) visit(operand);
          } else roots.insert(value);
        };
        auto *count=general ? shift : dyn_cast<Instruction>(shift->getOperand(1));
        if (!count) continue;
        visit(count);
        // A profitability threshold, never a source work or verifier limit.
        if (nodes.size()<10 || roots.size()!=1 || !nodes.contains(count)) continue;
        auto *input=*roots.begin();
        auto scalar=[](Type *type) {return type->isIntegerTy(32) || type->isIntegerTy(64);};
        if (!scalar(input->getType()) || !scalar(count->getType())) continue;

        auto *type=FunctionType::get(count->getType(),{input->getType()},false);
        auto *helper=Function::Create(type,GlobalValue::ExternalLinkage,
                                      (general ? "__ebpfos_scalar_computation." :
                                                 "__ebpfos_scalar_shift_count.")+function->getName(),module);
        helper->addFnAttr(Attribute::NoInline);
        helper->addFnAttr(Attribute::NoUnwind);
        helper->addFnAttr(Attribute::WillReturn);
        helper->setMemoryEffects(MemoryEffects::none());
        helper->getArg(0)->setName("word");
        DIBuilder debug(module,true);
        auto integer=[&](Type *value) {
          unsigned bits=value->getIntegerBitWidth();
          return debug.createBasicType(bits==64?"unsigned long long":"unsigned int",
                                       bits,dwarf::DW_ATE_unsigned);
        };
        auto *prototype=debug.createSubroutineType(debug.getOrCreateTypeArray(
            {integer(count->getType()),integer(input->getType())}));
        auto *scope=debug.createFunction(parent->getUnit(),helper->getName(),helper->getName(),
            parent->getFile(),parent->getLine(),prototype,parent->getLine(),
            DINode::FlagArtificial | DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
        scope->replaceUnit(parent->getUnit());
        helper->setSubprogram(scope);
        debug.createParameterVariable(scope,"word",1,parent->getFile(),parent->getLine(),
                                      integer(input->getType()),true);
        debug.finalize();
        auto *entry=BasicBlock::Create(module.getContext(),"entry",helper);
        ValueToValueMapTy mapping;
        mapping[input]=helper->getArg(0);
        SmallVector<Instruction *,64> ordered;
        for (auto &instruction:*shift->getParent())
          if (nodes.contains(&instruction)) ordered.push_back(&instruction);
        for (auto *instruction:ordered) {
          auto *copy=instruction->clone();
          copy->insertInto(entry,entry->end());
          mapping[instruction]=copy;
          RemapInstruction(copy,mapping,RF_IgnoreMissingLocals | RF_NoModuleLevelChanges);
          // The source may compute this slice under a narrower branch fact.
          // Its helper accepts every scalar input; retain no context-only
          // overflow/exactness promises or metadata that could grant a fact.
          copy->dropPoisonGeneratingFlags();
          copy->dropUnknownNonDebugMetadata();
          copy->setDebugLoc(DILocation::get(module.getContext(),parent->getLine(),0,scope));
        }
        IRBuilder<> body(entry);
        body.SetCurrentDebugLocation(DILocation::get(module.getContext(),parent->getLine(),0,scope));
        body.CreateRet(mapping.lookup(count));
        IRBuilder<> call(count);
        call.SetCurrentDebugLocation(shift->getDebugLoc() ? shift->getDebugLoc() :
            DebugLoc(DILocation::get(module.getContext(),parent->getLine(),0,parent)));
        count->replaceAllUsesWith(call.CreateCall(helper,{input}));
        for (auto *instruction:reverse(ordered))
          if (instruction->use_empty()) instruction->eraseFromParent();
        errs()<<(general ? "scalar_computation " : "scalar_shift_count ")
              <<function->getName()<<" nodes="<<ordered.size()<<'\n';
        ++outlined;
      }
    }
    if constexpr(general) { outlined+=shareScalarCalls(module); outlined+=lowerNarrowBitSearches(module); }
    return outlined?PreservedAnalyses::none():PreservedAnalyses::all();
  }
};
using ScalarShiftCounts = ScalarCalculations<false>;
using ScalarComputations = ScalarCalculations<true>;
} // namespace ebpfos
