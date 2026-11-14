// SPDX-License-Identifier: GPL-2.0-only
// Inventory target-dependent calls in normal x86 Kbuild IR.
#include "asm_barrier.h"
#include "../abi/variadic_abi.h"
#include "../idioms/local_suffix_sets.h"
#include "../idioms/native_va_lists.h"
#include "../native_set/native_memory_contracts.h"
#include "../native_set/call_declarations.h"
#include "../native_set/stock_kfuncs.h"
#include "../scope/callx.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Intrinsics.h"
#include "llvm/IR/Metadata.h"
#include "llvm/IR/ValueHandle.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DataLayout.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/PostDominators.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/LowerMemIntrinsics.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/Base64.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/ErrorHandling.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/raw_ostream.h"
#include "asm_lifter.h"
#include "asm_inline_lifter.h"
#include "asm_fault_lifter.h"
#include "asm_inline_inventory.h"
#include "asm_direction_flag.h"
#include "../sections/native_sections.h"
#include "mc_bit_update.h"
#include "asm_inline_requirements.h"
#include "mc_locked_bit_update.h"
#include "mc_narrow_locked_bits.h"
#include "asm_string_store.h"
#include "asm_stack_call.h"
#include "koperation_result.h"
#include "../idioms/buffer_suffix_sets.h"
#include "../idioms/buffer_mov_windows.h"
#include "../indirect/runtime_constants.h"
#include <cstdlib>
#include <cstdio>
#include <map>
#include <memory>
#include <set>
#include <string>

using namespace llvm;

namespace {
// The first MC pass may leave a memory instruction whose address is the
// result of a lifted register calculation. After normal optimization has
// inlined that calculation, retry the same opcode rules and proofs. This
// pass emits direct IR memory effects; it creates no computational helpers.
struct LowerMemory : PassInfoMixin<LowerMemory> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    SmallVector<CallBase *> sites;
    for (Function &function : module)
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallBase>(&instruction))
          if (isa<InlineAsm>(call->getCalledOperand()) &&
              !ebpfos::protectedCallTarget(*call)) sites.push_back(call);
    unsigned changed = 0;
    SmallPtrSet<const Instruction *, 32> privateBitAccesses;
    for (CallBase *call : sites) {
      auto *assembly = cast<InlineAsm>(call->getCalledOperand());
      if (asm_lifter::liftNarrowLockedBits(call, assembly) ||
          asm_lifter::liftLockedMemoryBitUpdate(call, assembly) ||
          asm_lifter::liftMemoryBitUpdate(call, assembly, &privateBitAccesses) ||
          asm_lifter::liftLocalMemoryBitUpdate(call, assembly) ||
          asm_lifter::liftCmpxchg(call, assembly) ||
          asm_lifter::liftXadd(call, assembly) ||
          asm_lifter::liftXchg(call, assembly) ||
          asm_lifter::liftMemoryRmw(call, assembly)) ++changed;
    }
    changed += x86_effects::exposeCpuTemplateAddresses(module);
    errs() << "P_X86_MEMORY_LOWER changed=" << changed << '\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

struct Inventory : PassInfoMixin<Inventory> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    const char *path = std::getenv("P_X86_RECORD");
    if (!path) { errs() << "P_X86_RECORD is required\n"; return PreservedAnalyses::all(); }
    std::error_code error;
    raw_fd_ostream out(path, error, sys::fs::OF_None);
    if (error) { errs() << error.message() << '\n'; return PreservedAnalyses::all(); }
    SmallVector<StringRef> moduleLines;
    StringRef(M.getModuleInlineAsm()).split(moduleLines, '\n');
    uint64_t rowIndex = 0;
    for (StringRef line : moduleLines)
      if (!line.empty()) {
        out << "module_asm\t" << encodeBase64(line) << "\t\t\t<module>\t1\tmodule\n";
        ++rowIndex;
      }
    for (Function &F : M)
      for (BasicBlock &B : F)
        for (Instruction &I : B) {
          auto *call = dyn_cast<CallBase>(&I);
          if (!call) continue;
          std::string signature;
          raw_string_ostream sig(signature);
          call->getFunctionType()->print(sig);
          if (auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand())) {
            StringRef lookupAsm = assembly->getAsmString();
            if (MDNode *record = call->getMetadata("u.original.asm"))
              if (record->getNumOperands() == 1)
                if (auto *saved = dyn_cast<MDString>(record->getOperand(0)))
                  lookupAsm = saved->getString();
            std::string record;
            raw_string_ostream entry(record);
            entry << "asm\t" << encodeBase64(lookupAsm) << '\t'
                  << encodeBase64(assembly->getConstraintString()) << '\t'
                  << encodeBase64(sig.str()) << '\t' << F.getName() << '\t'
                  << (assembly->hasSideEffects() ? 1 : 0) << '\t'
                  << (isa<CallBrInst>(call) ? "callbr" : "call") << '\n';
            out << entry.str();
            ++rowIndex;
          } else if (Function *callee = call->getCalledFunction()) {
            StringRef name = callee->getName();
            if (name.starts_with("llvm.x86.") || name.starts_with("llvm.read_register") ||
                name.starts_with("llvm.write_register") || name.starts_with("llvm.thread.pointer")) {
              std::string record;
              raw_string_ostream entry(record);
              entry << "intrinsic\t" << encodeBase64(name) << "\t\t"
                    << encodeBase64(sig.str()) << '\t' << F.getName() << "\t0\tcall\n";
              out << entry.str();
              ++rowIndex;
            }
          }
        }
    return PreservedAnalyses::all();
  }
};

// BUG and WARN share an x86 asm form. Record the callsite flag operand:
// BUGFLAG_WARNING determines whether the trap resumes or terminates.
struct BugFlags : PassInfoMixin<BugFlags> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    const char *path = std::getenv("P_X86_BUG_RECORD");
    if (!path) report_fatal_error("P_X86_BUG_RECORD is required");
    std::error_code error;
    raw_fd_ostream out(path, error, sys::fs::OF_None);
    if (error) report_fatal_error(Twine("cannot write bug record: ") + error.message());
    out << "function\tline\tasm_kind\tflags\n";
    for (Function &F : M)
      for (Instruction &I : instructions(F)) {
        auto *call = dyn_cast<CallBase>(&I);
        if (!call) continue;
        auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand());
        if (!assembly) continue;
        StringRef form = assembly->getAsmString();
        if (!form.contains("__bug_table")) continue;
        StringRef kind = form.contains("ud2") ? "trap" :
                         form.contains("lea (2f)") ? "record" : "other";
        out << F.getName() << '\t' << I.getDebugLoc().getLine() << '\t'
            << kind << '\t';
        if (call->arg_size() == 5)
          if (auto *flags = dyn_cast<ConstantInt>(call->getArgOperand(3))) {
            out << flags->getZExtValue() << '\n';
            continue;
          }
        out << "dynamic\n";
      }
    return PreservedAnalyses::all();
  }
};

struct Closure : PassInfoMixin<Closure> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    const char *text = std::getenv("P_X86_ROOTS");
    if (!text) { errs() << "P_X86_ROOTS is required\n"; return PreservedAnalyses::all(); }
    SmallVector<StringRef> names;
    StringRef(text).split(names, ',', -1, false);
    std::set<std::string> roots;
    for (StringRef name : names) roots.insert(name.str());
    unsigned found = 0;
    for (Function &F : M) {
      if (F.isDeclaration()) continue;
      if (roots.count(F.getName().str())) {
        F.setLinkage(GlobalValue::ExternalLinkage);
        ++found;
      } else if (!F.hasLocalLinkage()) {
        F.setLinkage(GlobalValue::InternalLinkage);
      }
    }
    for (GlobalVariable &G : M.globals())
      if (!G.isDeclaration() && !G.hasLocalLinkage() &&
          !G.getName().starts_with("llvm."))
        G.setLinkage(GlobalValue::InternalLinkage);
    for (StringRef name : {"llvm.used", "llvm.compiler.used"})
      if (GlobalVariable *G = M.getGlobalVariable(name, true))
        G->eraseFromParent();
    errs() << "P_X86_ROOTS matched=" << found << " requested=" << roots.size() << '\n';
    return PreservedAnalyses::none();
  }
};

struct Lower : PassInfoMixin<Lower> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &MAM) {
    std::optional<asm_lifter::MachineFeatures> machineFeatures;
    if (const char *featuresPath=std::getenv("EBPFOS_ASM_FILES_FEATURES")) {
      auto parsed=asm_lifter::readMachineFeatures(featuresPath);
      if (!parsed) report_fatal_error(Twine(toString(parsed.takeError())));
      machineFeatures=std::move(*parsed);
    }
    // Module objects must be assembled and interpreted before retargeting.
    // A source-text table cannot establish that their data is dispensable.
    if (!M.getModuleInlineAsm().empty())
      report_fatal_error("x86 module assembly requires MC object preparation before BPF retargeting");
    const DataLayout before = M.getDataLayout();
    DataLayout bpf("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
    for (StructType *type : M.getIdentifiedStructTypes()) {
      if (type->isOpaque() || !type->isSized()) continue;
      const StructLayout *old = before.getStructLayout(type);
      const StructLayout *next = bpf.getStructLayout(type);
      
      
    }
    const bool x86Source = Triple(M.getTargetTriple()).getArch() == Triple::x86_64;
    // Inline-asm CALL relocations do not retain their C declarations. Reuse
    // the image's actual registration identities; downstream MC proofs still
    // decide register, DF, memory and stack effects.
    if (x86Source) if (const char *path=std::getenv("EBPFOS_TYPE_BTF")) {
      ebpfos::BTF image(path);
      auto object=llvm::object::ObjectFile::createObjectFile(path);
      if (!object) consumeError(object.takeError());
      else if (image.data) {
        auto registered=ebpfos::native_set::registeredKfuncFlags(*object->getBinary());
        ebpfos::native_set::materializeNativeVoidCallDeclarations(M,image,
            [&](StringRef,unsigned id){return registered.count(id)!=0;});
      }
    }
    // Record source DF facts before replacing any calls or changing the CFG.
    // C entries establish DF=0; set/unknown paths cannot authorize MOVS/STOS.
    SmallPtrSet<const CallBase *,32> clearDirectionSites;
    if (x86Source) {
      std::set<std::string> summaries;
      for (Function &function:M)
        if (function.hasFnAttribute("ebpfos.asm.requires-clear-df"))
          summaries.insert(function.getName().str());
      asm_lifter::SourceDirectionFlags directions(std::move(summaries),
          machineFeatures?&*machineFeatures:nullptr);
      for (Function &function:M) for (Instruction &instruction:instructions(function))
        if (auto *call=dyn_cast<CallBase>(&instruction))
          if (call->isInlineAsm() && directions.clearBefore(*call)) clearDirectionSites.insert(call);
    }
    // Reuse the Native provider footprint proof before retargeting. Its
    // variadic guarantee describes the body, not caller-supplied tail types.
    // Retained direct variadic bodies use the actual call operands to build
    // their source va_list. The ordinary verifier still checks every access.
    unsigned variadicCalls = ebpfos::specializeVariadic(M);
    unsigned unusedNativeTails = ebpfos::native_set::inferNativeMemoryContracts(M,true);
    unsigned nativeVaLists = ebpfos::lowerNativeVaLists(M);
    M.setDataLayout(bpf);
    M.setTargetTriple("bpf");
    for (Function &F : M) {
      F.removeFnAttr(Attribute::StackProtect);
      F.removeFnAttr(Attribute::StackProtectStrong);
      F.removeFnAttr(Attribute::StackProtectReq);
      // Native ftrace instrumentation is a backend entry convention, not part
      // of the function's implementation. BPF has no FENTRY_CALL encoding.
      for (StringRef name : {"target-cpu", "target-features", "tune-cpu",
                             "fentry-call", "patchable-function-entry",
                             "patchable-function-prefix"})
        F.removeFnAttr(name);
    }
    unsigned changed = variadicCalls + unusedNativeTails + nativeVaLists + ebpfos::lowerBufferSuffixSets(M), unmapped = 0;
    if (x86Source) changed += runtime_constants::lower(M);
    SmallVector<Instruction *> deadRegisterOps;
    // String stores and source-selected GS reads/RMW split blocks. Snapshot
    // source calls before changing the
    // CFG. Collect their source sites before the remaining instruction pass.
    SmallVector<CallInst *> stringStores;
    for (Function &F : M)
      for (Instruction &I : instructions(F))
        if (auto *call = dyn_cast<CallInst>(&I))
          if (isa<InlineAsm>(call->getCalledOperand())) stringStores.push_back(call);
    for (CallInst *call : stringStores)
      if (asm_lifter::liftStackCall(call) ||
          asm_lifter::liftStringStore(call,
              cast<InlineAsm>(call->getCalledOperand())) ||
          (x86Source && asm_lifter::liftMemoryLoad(call,
              cast<InlineAsm>(call->getCalledOperand()))) ||
          (x86Source && asm_lifter::liftXadd(call,
              cast<InlineAsm>(call->getCalledOperand())))) ++changed;
    SmallPtrSet<const Instruction *, 16> privateBitAccesses;
    for (Function &F : M) {
      // Memory lowering can split a source block. Its remaining instructions
      // then belong to another list, invalidating even an early-increment
      // block iterator. Handles also track instructions erased by a preceding
      // multi-instruction lowering.
      SmallVector<WeakTrackingVH,128> sourceInstructions;
      for (Instruction &instruction:instructions(F))sourceInstructions.emplace_back(&instruction);
      for (auto &handle:sourceInstructions) {
          auto *instruction=dyn_cast_or_null<Instruction>(handle);
          if (!instruction)continue;
          Instruction &I=*instruction;
          auto *call = dyn_cast<CallBase>(&I);
          if (!call) continue;
          if (auto *intrinsic = dyn_cast<IntrinsicInst>(call))
            if (intrinsic->getIntrinsicID() == Intrinsic::umul_with_overflow &&
                call->arg_size() == 2 &&
                call->getArgOperand(0)->getType()->isIntegerTy(64)) {
              IRBuilder<> builder(call);
              builder.SetCurrentDebugLocation(call->getDebugLoc());
              Value *a = call->getArgOperand(0), *b = call->getArgOperand(1);
              Value *mask = builder.getInt64(0xffffffffULL);
              Value *a0 = builder.CreateAnd(a, mask);
              Value *a1 = builder.CreateLShr(a, 32);
              Value *b0 = builder.CreateAnd(b, mask);
              Value *b1 = builder.CreateLShr(b, 32);
              Value *p0 = builder.CreateMul(a0, b0);
              Value *p1 = builder.CreateMul(a1, b0);
              Value *p2 = builder.CreateMul(a0, b1);
              Value *p3 = builder.CreateMul(a1, b1);
              Value *middle = builder.CreateAdd(
                  builder.CreateAdd(builder.CreateLShr(p0, 32),
                                    builder.CreateAnd(p1, mask)),
                  builder.CreateAnd(p2, mask));
              Value *high = builder.CreateAdd(
                  builder.CreateAdd(p3, builder.CreateLShr(p1, 32)),
                  builder.CreateAdd(builder.CreateLShr(p2, 32),
                                    builder.CreateLShr(middle, 32)));
              Value *result = PoisonValue::get(call->getType());
              result = builder.CreateInsertValue(result, builder.CreateMul(a, b), 0);
              result = builder.CreateInsertValue(result,
                  builder.CreateICmpNE(high, builder.getInt64(0)), 1);
              call->replaceAllUsesWith(result);
              call->eraseFromParent(); ++changed; continue;
            }
          auto *assembly = dyn_cast<InlineAsm>(call->getCalledOperand());
          if (!assembly) continue;
          if (ebpfos::protectedCallTarget(*call)) continue;
          std::string mcFailure;
          asm_lifter::InstructionRefusal mcRefusal;
          call->setMetadata("ebpfos.asm.mc-refusal",nullptr);
          if (asm_lifter::liftFaultLoad(call, assembly) ||
              asm_lifter::liftNarrowLockedBits(call, assembly) ||
              asm_lifter::liftLockedMemoryBitUpdate(call, assembly) ||
              asm_lifter::liftMemoryBitUpdate(call, assembly, &privateBitAccesses) ||
              asm_lifter::liftLocalMemoryBitUpdate(call, assembly) ||
              asm_lifter::lift(call, assembly) ||
              asm_lifter::liftInlineComputation(call, assembly, &mcFailure,
                  machineFeatures?&*machineFeatures:nullptr,
                  &deadRegisterOps,clearDirectionSites.count(call),&mcRefusal)) { ++changed; continue; }
          if (!mcFailure.empty())
            call->setMetadata("ebpfos.asm.mc-refusal",MDNode::get(M.getContext(),{
                MDString::get(M.getContext(),mcRefusal.opcode),MDString::get(M.getContext(),mcFailure),
                ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(M.getContext()),mcRefusal.flags))}));
          // Keep unsupported source instructions explicit. In particular,
          // do not bypass MC's memory, ABI or exception checks by matching
          // an old assembly-template table or replacing a complete helper.
          ++unmapped;

        }
    }
    // The BPF backend has unsigned division, but no signed division. Express
    // the signed result with unsigned magnitudes so the generated arithmetic
    // remains visible to the ordinary verifier.
    for (Function &F : M)
      for (BasicBlock &B : F)
        for (Instruction &I : make_early_inc_range(B)) {
          auto *operation = dyn_cast<BinaryOperator>(&I);
          if (!operation || (operation->getOpcode() != Instruction::SDiv &&
                             operation->getOpcode() != Instruction::SRem))
            continue;
          auto *type = dyn_cast<IntegerType>(operation->getType());
          if (!type || type->getBitWidth() > 64 || type->getBitWidth() < 2)
            continue;
          IRBuilder<> builder(operation);
          Value *lhs = operation->getOperand(0);
          Value *rhs = operation->getOperand(1);
          Value *lhsSign = builder.CreateAShr(lhs, type->getBitWidth() - 1);
          Value *rhsSign = builder.CreateAShr(rhs, type->getBitWidth() - 1);
          Value *lhsMagnitude = builder.CreateSub(builder.CreateXor(lhs, lhsSign), lhsSign);
          Value *rhsMagnitude = builder.CreateSub(builder.CreateXor(rhs, rhsSign), rhsSign);
          Value *magnitude = operation->getOpcode() == Instruction::SDiv ?
              builder.CreateUDiv(lhsMagnitude, rhsMagnitude) :
              builder.CreateURem(lhsMagnitude, rhsMagnitude);
          Value *sign = operation->getOpcode() == Instruction::SDiv ?
              builder.CreateXor(lhsSign, rhsSign) : lhsSign;
          operation->replaceAllUsesWith(builder.CreateSub(builder.CreateXor(magnitude, sign), sign));
          operation->eraseFromParent();
          ++changed;
        }
    for (Instruction *operation : deadRegisterOps)
      if (operation->use_empty()) operation->eraseFromParent();
    for (Function &function:M)
      if (!function.isDeclaration()) changed+=asm_lifter::closeMergedStackIdentities(function);
    // A zero-extended 32x64 product has at most 96 significant bits. Build
    // its low and high words from two exact 32x32 products so BPF never needs
    // the unsupported __multi3 libcall for a shifted 64-bit result.
    for (Function &F : M) {
      if (F.isDeclaration()) continue;
      for (Instruction &I : make_early_inc_range(instructions(F))) {
        auto *result = dyn_cast<TruncInst>(&I);
        if (!result || !result->getType()->isIntegerTy(64)) continue;
        auto *shift = dyn_cast<BinaryOperator>(result->getOperand(0));
        if (!shift || shift->getOpcode() != Instruction::LShr ||
            !shift->getType()->isIntegerTy(128) || !shift->hasOneUse()) continue;
        auto *product = dyn_cast<BinaryOperator>(shift->getOperand(0));
        auto *amount = dyn_cast<ZExtInst>(shift->getOperand(1));
        if (!product || product->getOpcode() != Instruction::Mul ||
            !product->hasOneUse() || !amount ||
            !amount->getSrcTy()->isIntegerTy(32)) continue;
        auto *left = dyn_cast<ZExtInst>(product->getOperand(0));
        auto *right = dyn_cast<ZExtInst>(product->getOperand(1));
        if (!left || !right) continue;
        Value *small = nullptr, *wide = nullptr;
        if (left->getSrcTy()->isIntegerTy(32) &&
            right->getSrcTy()->isIntegerTy(64)) {
          small = left->getOperand(0); wide = right->getOperand(0);
        } else if (right->getSrcTy()->isIntegerTy(32) &&
                   left->getSrcTy()->isIntegerTy(64)) {
          small = right->getOperand(0); wide = left->getOperand(0);
        } else continue;

        IRBuilder<> builder(result);
        Value *factor = builder.CreateZExt(small, builder.getInt64Ty());
        Value *lowProduct = builder.CreateMul(factor,
            builder.CreateAnd(wide, builder.getInt64(0xffffffff)));
        Value *highProduct = builder.CreateMul(factor,
            builder.CreateLShr(wide, 32));
        Value *low = builder.CreateAdd(lowProduct,
            builder.CreateShl(highProduct, 32));
        Value *high = builder.CreateAdd(builder.CreateLShr(highProduct, 32),
            builder.CreateZExt(builder.CreateICmpULT(low, lowProduct),
                               builder.getInt64Ty()));
        Value *bits = builder.CreateZExt(amount->getOperand(0), builder.getInt64Ty());
        Value *lowShift = builder.CreateLShr(low,
            builder.CreateAnd(bits, builder.getInt64(63)));
        Value *highShift = builder.CreateShl(high,
            builder.CreateAnd(builder.CreateSub(builder.getInt64(64), bits),
                              builder.getInt64(63)));
        Value *below64 = builder.CreateOr(lowShift,
            builder.CreateSelect(builder.CreateICmpEQ(bits, builder.getInt64(0)),
                                 builder.getInt64(0), highShift));
        Value *above64 = builder.CreateLShr(high,
            builder.CreateAnd(builder.CreateSub(bits, builder.getInt64(64)),
                              builder.getInt64(63)));
        Value *value = builder.CreateSelect(builder.CreateICmpULT(bits, builder.getInt64(64)),
            below64, builder.CreateSelect(builder.CreateICmpULT(bits, builder.getInt64(128)),
                                         above64, builder.getInt64(0)));
        result->replaceAllUsesWith(value);
        result->eraseFromParent();
        shift->eraseFromParent();
        product->eraseFromParent();
        ++changed;
      }
    }
    changed += ebpfos::lowerBufferMovWindows(M);
    changed += ebpfos::lowerBufferSuffixSets(M);
    // A short dynamic memcpy can be expanded into guarded byte accesses.
    // The bound comes from the ordinary LLVM range analysis, so this keeps
    // the intrinsic's length and pointer semantics on every defined path.
    auto &FAM = MAM.getResult<FunctionAnalysisManagerModuleProxy>(M).getManager();
    for (Function &F : M) {
      if (F.isDeclaration()) continue;
      SmallVector<MemCpyInst *> dynamicCopies;
      SmallVector<MemCpyInst *> loopCopies;
      SmallVector<MemSetInst *> loopSets;
      for (Instruction &I : instructions(F))
        if (auto *copy = dyn_cast<MemCpyInst>(&I)) {
          // LLVM 18's BPF MEMCPY expansion uses the alignment as its scalar
          // access width. BPF scalar accesses stop at eight bytes. Retain
          // the copy and length, but request a legal width even when the
          // source objects happen to have stronger alignment.
          if (copy->getDestAlign().valueOrOne() > Align(8) ||
              copy->getSourceAlign().valueOrOne() > Align(8)) {
            copy->setDestAlignment(std::min(copy->getDestAlign().valueOrOne(), Align(8)));
            copy->setSourceAlignment(std::min(copy->getSourceAlign().valueOrOne(), Align(8)));
            ++changed;
          }
          if (auto *length = dyn_cast<ConstantInt>(copy->getLength())) {
            // LLVM 18's BPF expander accepts at most 128 scalar stores.
            uint64_t width = std::min(copy->getDestAlign().valueOrOne(),
                                      copy->getSourceAlign().valueOrOne()).value();
            if (length->getValue().ugt(128 * width)) loopCopies.push_back(copy);
          } else dynamicCopies.push_back(copy);
        } else if (auto *set = dyn_cast<MemSetInst>(&I)) {
          // Dynamic and large fills cannot rely on the BPF backend's
          // finite store expansion. Preserve their length/value/volatility
          // in explicit IR so the ordinary loop passes can prove or split it.
          auto *length = dyn_cast<ConstantInt>(set->getLength());
          if (!length || length->getValue().ugt(128)) loopSets.push_back(set);
        }
      SmallVector<std::pair<MemCpyInst *, unsigned>> copies;
      if (!dynamicCopies.empty()) {
        auto &SE = FAM.getResult<ScalarEvolutionAnalysis>(F);
        for (MemCpyInst *copy : dynamicCopies) {
          APInt maximum = SE.getUnsignedRange(SE.getSCEV(copy->getLength()))
                               .getUnsignedMax();
          if (!maximum.isZero() && maximum.ule(16))
            copies.emplace_back(copy, maximum.getZExtValue());
          else loopCopies.push_back(copy);
        }
      }
      if (!loopCopies.empty()) {
        auto &TTI = FAM.getResult<TargetIRAnalysis>(F);
        for (MemCpyInst *copy : loopCopies) {
          expandMemCpyAsLoop(copy, TTI);
          copy->eraseFromParent();
          ++changed;
          errs() << "P_MEMCPY_LOOP\t" << F.getName() << '\n';
        }
      }
      for (MemSetInst *set : loopSets) {
        if (!ebpfos::expandLocalSuffixSet(*set)) expandMemSetAsLoop(set);
        set->eraseFromParent();
        ++changed;
        errs() << "P_MEMSET_LOOP\t" << F.getName() << '\n';
      }
      for (auto [copy, maximum] : copies) {
        for (unsigned byte = 0; byte < maximum; ++byte) {
          IRBuilder<> test(copy);
          Value *active = test.CreateICmpUGT(
              copy->getLength(), ConstantInt::get(copy->getLength()->getType(), byte));
          Instruction *thenTerm = SplitBlockAndInsertIfThen(active, copy, false);
          IRBuilder<> body(thenTerm);
          Value *source = body.CreateGEP(body.getInt8Ty(), copy->getSource(),
                                         body.getInt64(byte));
          Value *target = body.CreateGEP(body.getInt8Ty(), copy->getDest(),
                                         body.getInt64(byte));
          LoadInst *value = body.CreateLoad(body.getInt8Ty(), source);
          value->setVolatile(copy->isVolatile());
          StoreInst *write = body.CreateStore(value, target);
          write->setVolatile(copy->isVolatile());
        }
        copy->eraseFromParent();
        ++changed;
      }
      if (!loopCopies.empty() || !loopSets.empty()) {
        // Canonicalize newly generated loop/address arithmetic before the
        // iterator analyses and the pipeline's single-iteration fixpoint
        // check. This is compiler worklist iteration, not a verifier budget.
        FAM.invalidate(F, PreservedAnalyses::none());
        InstCombinePass(InstCombineOptions().setMaxIterations(4)
                            .setVerifyFixpoint(true)).run(F, FAM);
      }
    }
    runtime_capture::widenReaders(M);
    // Every remaining indirect call goes to LLVM's callx instruction.
    // Record the field-prototype guarantee without resolving any target.
    ebpfos::scope::preserveCallx(M);
    errs() << "P_X86_LOWER changed=" << changed << " unmapped=" << unmapped << '\n';
    return PreservedAnalyses::none();
  }
};

// A diagnostic for BTF.ext line records rejected after libbpf joins a
// synthetic entry with its .text closure. Keep function/type metadata and
// instruction bytes, but emit one source location per function.
struct CoalesceLineLocations : PassInfoMixin<CoalesceLineLocations> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    unsigned changed = 0;
    for (Function &F : M) {
      DebugLoc first;
      for (Instruction &I : instructions(F)) {
        if (!isa<DbgInfoIntrinsic>(I) && I.getDebugLoc()) {
          first = I.getDebugLoc();
          break;
        }
      }
      if (!first) continue;
      for (Instruction &I : instructions(F)) {
        if (isa<DbgInfoIntrinsic>(I) || I.getDebugLoc() == first) continue;
        I.setDebugLoc(first);
        ++changed;
      }
    }
    errs() << "P_X86_LINE_LOCATIONS coalesced=" << changed << '\n';
    return changed ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "p-x86-ir", LLVM_VERSION_STRING,
          [](PassBuilder &PB) { PB.registerPipelineParsingCallback(
              [](StringRef name, ModulePassManager &MPM, ArrayRef<PassBuilder::PipelineElement>) {
                if (name == "p-x86-inventory") { MPM.addPass(Inventory()); return true; }
                if (name == "p-x86-require-lowered") { MPM.addPass(asm_lifter::RequireLoweredInlineAssembly()); return true; }
                if (name == "p-x86-inline-mc-inventory") { MPM.addPass(asm_lifter::InlineMCInventory()); return true; }
                if (name == "p-x86-bug-flags") { MPM.addPass(BugFlags()); return true; }
                if (name == "p-x86-closure") { MPM.addPass(Closure()); return true; }
                if (name == "p-x86-lower") { MPM.addPass(Lower()); return true; }
                if (name == "p-x86-memory-lower") { MPM.addPass(LowerMemory()); return true; }
                if (name == "p-x86-coalesce-line-locations") { MPM.addPass(CoalesceLineLocations()); return true; }
                return false;
              }); }};
}
