// SPDX-License-Identifier: GPL-2.0-only
// Preserve aligned pointer encodings and recover their scalar tag bits.
#include "llvm/ADT/MapVector.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Operator.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "private_tag_facts.h"
#include "private_encoded_slots.h"
#include "private_argument_equalities.h"
using namespace llvm;

struct PointerLowBits : PassInfoMixin<PointerLowBits> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const DataLayout &layout = module.getDataLayout();
    SmallVector<IntToPtrInst *, 16> encodings;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *cast = dyn_cast<IntToPtrInst>(&instruction))
          encodings.push_back(cast);
    unsigned encoded = 0;
    for (IntToPtrInst *cast : encodings) {
      auto *bits = dyn_cast<BinaryOperator>(cast->getOperand(0));
      if (!bits || bits->getOpcode() != Instruction::Or ||
          layout.isNonIntegralPointerType(cast->getType())) continue;
      auto *base = dyn_cast<PtrToIntInst>(bits->getOperand(0));
      Value *tag = bits->getOperand(1);
      if (!base) {
        base = dyn_cast<PtrToIntInst>(bits->getOperand(1));
        tag = bits->getOperand(0);
      }
      if (!base || base->getPointerOperand()->getType() != cast->getType()) continue;
      unsigned width = bits->getType()->getIntegerBitWidth();
      if (width > 64 || layout.getPointerTypeSizeInBits(cast->getType()) != width ||
          layout.getIndexTypeSizeInBits(cast->getType()) != width) continue;
      Align alignment = getKnownAlignment(base->getPointerOperand(), layout, cast);
      APInt available(width, alignment.value() - 1);
      KnownBits known = computeKnownBits(tag, layout, 0, nullptr, cast);
      if (!(known.Zero | available).isAllOnes()) continue;
      IRBuilder<> builder(cast);
      builder.SetCurrentDebugLocation(cast->getDebugLoc());
      Value *pointer = builder.CreateGEP(builder.getInt8Ty(),
          base->getPointerOperand(), tag);
      errs() << "pointer_tag_offset " << cast->getFunction()->getName()
             << " base_alignment=" << alignment.value() << '\n';
      cast->replaceAllUsesWith(pointer);
      cast->eraseFromParent();
      ++encoded;
    }
    // C also stores tagged pointers in integer fields (e.g. parent/color
    // words). Keep the source integer type and bytes, but express the
    // encoding via the existing pointer capability. With aligned base p and
    // 0 <= tag < alignment, p|tag == p+tag. This does not type an unknown
    // integer load or grant authority to a later decoder.
    SmallVector<BinaryOperator *, 16> integerEncodings;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *bits = dyn_cast<BinaryOperator>(&instruction))
          if (!bits->use_empty() && (bits->getOpcode() == Instruction::Or ||
                                     bits->getOpcode() == Instruction::Add))
            integerEncodings.push_back(bits);
    unsigned integerEncoded = 0;
    for (BinaryOperator *bits : integerEncodings) {
      auto *base = dyn_cast<PtrToIntInst>(bits->getOperand(0));
      Value *tag = bits->getOperand(1);
      if (!base) {
        base = dyn_cast<PtrToIntInst>(bits->getOperand(1));
        tag = bits->getOperand(0);
      }
      if (!base || !bits->getType()->isIntegerTy(64) ||
          layout.isNonIntegralPointerType(base->getPointerOperand()->getType()) ||
          layout.getPointerTypeSizeInBits(base->getPointerOperand()->getType()) != 64 ||
          layout.getIndexTypeSizeInBits(base->getPointerOperand()->getType()) != 64 ||
          base->getPointerAddressSpace() != 0) continue;
      Align alignment = getKnownAlignment(base->getPointerOperand(), layout, bits);
      KnownBits known = computeKnownBits(tag, layout, 0, nullptr, bits);
      if (!(known.Zero | APInt(64, alignment.value() - 1)).isAllOnes()) continue;
      IRBuilder<> builder(bits);
      builder.SetCurrentDebugLocation(bits->getDebugLoc());
      Value *pointer = builder.CreateGEP(builder.getInt8Ty(), base->getPointerOperand(), tag);
      Value *integer = builder.CreatePtrToInt(pointer, bits->getType());
      errs() << "pointer_integer_encoding " << bits->getFunction()->getName()
             << " base_alignment=" << alignment.value() << '\n';
      bits->replaceAllUsesWith(integer);
      bits->eraseFromParent();
      ++integerEncoded;
    }
    SmallVector<BinaryOperator *, 16> sites;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *op = dyn_cast<BinaryOperator>(&instruction))
          if (op->getOpcode() == Instruction::And) sites.push_back(op);
    unsigned recovered = 0;
    for (BinaryOperator *op : sites) {
      auto *mask = dyn_cast<ConstantInt>(op->getOperand(1));
      auto *integer = dyn_cast<PtrToIntInst>(op->getOperand(0));
      if (!mask || !integer) {
        mask = dyn_cast<ConstantInt>(op->getOperand(0));
        integer = dyn_cast<PtrToIntInst>(op->getOperand(1));
      }
      if (!mask || !integer) continue;
      const APInt &bits = mask->getValue();
      // A nonzero proper low-bit mask, not an arbitrary bitwise pointer op.
      if (bits.isZero() || bits.isAllOnes() || !bits.isMask()) continue;
      auto *gep = dyn_cast<GEPOperator>(integer->getPointerOperand());
      if (!gep || layout.isNonIntegralPointerType(gep->getType())) continue;
      unsigned width = layout.getIndexTypeSizeInBits(gep->getType());
      if (bits.getBitWidth() != width || width > 64 ||
          layout.getPointerTypeSizeInBits(gep->getType()) != width) continue;
      Align alignment = getKnownAlignment(gep->getPointerOperand(), layout,
                                         op);
      if (bits.uge(APInt(width, alignment.value()))) continue;
      MapVector<Value *, APInt> variables;
      APInt offset(width, 0);
      if (!gep->collectOffset(layout, width, variables, offset)) continue;
      IRBuilder<> builder(op);
      builder.SetCurrentDebugLocation(op->getDebugLoc());
      Value *scalar = ConstantInt::get(op->getType(), offset);
      for (auto &term : variables) {
        // GEP indices use signed extension, then index-width arithmetic.
        Value *index = builder.CreateSExtOrTrunc(term.first, op->getType());
        Value *scaled = builder.CreateMul(index,
            ConstantInt::get(op->getType(), term.second));
        scalar = builder.CreateAdd(scalar, scaled);
      }
      scalar = builder.CreateAnd(scalar, mask);
      errs() << "pointer_low_bits " << op->getFunction()->getName()
             << " mask=" << bits << " base_alignment=" << alignment.value()
             << '\n';
      op->replaceAllUsesWith(scalar);
      op->eraseFromParent();
      ++recovered;
    }
    // BPF's DAG combiner can turn aligned pointer+tag back into integer OR.
    // Materialize the scalar index through a fully verified direct-call body.
    // Pointer arithmetic stays in the caller; no stack pointer is returned
    // across an extra call. The verifier follows the exact scalar range and
    // real pointer addition, with no trusted/opaque implementation.
    SmallVector<GetElementPtrInst *, 16> additions;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction))
          additions.push_back(gep);
    Function *helper = nullptr;
    unsigned outlined = 0;
    for (GetElementPtrInst *gep : additions) {
      if (layout.isNonIntegralPointerType(gep->getType()) ||
          gep->getPointerAddressSpace() != 0) continue;
      unsigned width = layout.getIndexTypeSizeInBits(gep->getType());
      if (width != 64 || layout.getPointerTypeSizeInBits(gep->getType()) != width) continue;
      Align alignment = getKnownAlignment(gep->getPointerOperand(), layout, gep);
      if (alignment.value() < 2) continue;
      MapVector<Value *, APInt> variables;
      APInt offset(width, 0);
      if (!gep->collectOffset(layout, width, variables, offset) ||
          variables.size() != 1 || !offset.isZero() ||
          !variables.front().second.isOne()) continue;
      Value *tag = variables.front().first;
      if (tag->getType()->getIntegerBitWidth() != width) continue;
      KnownBits known = computeKnownBits(tag, layout, 0, nullptr, gep);
      if (!(known.Zero | APInt(width, alignment.value() - 1)).isAllOnes()) continue;
      if (!helper) {
        LLVMContext &context = module.getContext();
        auto *integer = Type::getInt64Ty(context);
        helper = Function::Create(FunctionType::get(integer, {integer}, false),
            GlobalValue::InternalLinkage, "__ebpfos_pointer_offset_index", module);
        helper->addFnAttr(Attribute::NoInline);
        helper->addFnAttr(Attribute::NoUnwind);
        if (!module.getModuleFlag("Debug Info Version"))
          module.addModuleFlag(Module::Warning, "Debug Info Version", DEBUG_METADATA_VERSION);
        DIBuilder debug(module);
        auto *file = debug.createFile("pointer_low_bits.cpp", "tools/componentizer/idioms");
        auto *unit = debug.createCompileUnit(dwarf::DW_LANG_C_plus_plus, file,
                                             "eBPFOS LLVM pointer offset lowering", true, "", 0);
        (void)unit;
        auto *offsetType = debug.createBasicType("byte_offset", 64, dwarf::DW_ATE_signed);
        auto *signature = debug.createSubroutineType(debug.getOrCreateTypeArray(
            {offsetType, offsetType}));
        auto *scope = debug.createFunction(file, helper->getName(), helper->getName(),
            file, 1, signature, 1, DINode::FlagPrototyped,
            DISubprogram::SPFlagDefinition | DISubprogram::SPFlagLocalToUnit);
        helper->setSubprogram(scope);
        IRBuilder<> body(BasicBlock::Create(context, "entry", helper));
        body.SetCurrentDebugLocation(DILocation::get(context, 1, 0, scope));
        helper->getArg(0)->setName("byte_offset");
        body.CreateRet(helper->getArg(0));
        auto *parameter = debug.createParameterVariable(scope, "byte_offset", 1,
            file, 1, offsetType, true);
        scope->replaceRetainedNodes(debug.getOrCreateArray({parameter}));
        debug.insertDbgValueIntrinsic(helper->getArg(0), parameter,
            debug.createExpression(), DILocation::get(context, 1, 0, scope),
            &*helper->getEntryBlock().getFirstInsertionPt());
        debug.finalize();
      }
      IRBuilder<> builder(gep);
      builder.SetCurrentDebugLocation(gep->getDebugLoc());
      Value *index = builder.CreateCall(helper, {tag});
      Value *pointer = builder.CreateGEP(builder.getInt8Ty(), gep->getPointerOperand(), index);
      errs() << "pointer_tag_addition " << gep->getFunction()->getName()
             << " base_alignment=" << alignment.value() << '\n';
      gep->replaceAllUsesWith(pointer);
      gep->eraseFromParent();
      ++outlined;
    }
    errs() << "POINTER_LOW_BITS recovered=" << recovered
           << " encoded=" << encoded << " integer_encoded=" << integerEncoded
           << " additions=" << outlined << '\n';
    return recovered || encoded || integerEncoded || outlined ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
struct PrivateTagFacts : PassInfoMixin<PrivateTagFacts> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    return ebpfos::transferPrivateTagFacts(module) ? PreservedAnalyses::none()
                                                : PreservedAnalyses::all();
  }
};
struct PrivateArgumentEqualities : PassInfoMixin<PrivateArgumentEqualities> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    return ebpfos::recoverPrivateArgumentEqualities(module) ? PreservedAnalyses::none()
                                                          : PreservedAnalyses::all();
  }
};
struct PrivateEncodedSlots : PassInfoMixin<PrivateEncodedSlots> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    return ebpfos::recoverPrivateEncodedSlots(module) ? PreservedAnalyses::none()
                                                    : PreservedAnalyses::all();
  }
};
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "pointer-low-bits", LLVM_VERSION_STRING,
    [](PassBuilder &builder) {
      builder.registerPipelineParsingCallback([](StringRef name,
          ModulePassManager &manager, ArrayRef<PassBuilder::PipelineElement>) {
        if (name == "ebpfos-private-tag-facts") {
          manager.addPass(PrivateTagFacts()); return true;
        }
        if (name == "ebpfos-private-argument-equalities") {
          manager.addPass(PrivateArgumentEqualities()); return true;
        }
        if (name == "ebpfos-private-encoded-slots") {
          manager.addPass(PrivateEncodedSlots()); return true;
        }
        if (name != "ebpfos-pointer-low-bits") return false;
        manager.addPass(PointerLowBits()); return true;
      });
    }};
}
