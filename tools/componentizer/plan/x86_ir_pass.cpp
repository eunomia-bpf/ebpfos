// SPDX-License-Identifier: GPL-2.0-only
// Inventory target-dependent calls in normal x86 Kbuild IR.
#include "asm_barrier.h"
#include "../abi/variadic_abi.h"
#include "../idioms/local_suffix_sets.h"
#include "../idioms/frame_addresses.h"
#include "../idioms/native_va_lists.h"
#include "../native_set/native_memory_contracts.h"
#include "../native_set/call_declarations.h"
#include "../native_set/stock_kfuncs.h"
#include "../idioms/koperation_descriptors.h"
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
#include "asm_user_window.h"
#include "asm_irq_exports.h"
#include "../sections/native_sections.h"
#include "mc_bit_update.h"
#include "asm_inline_requirements.h"
#include "mc_locked_bit_update.h"
#include "mc_narrow_locked_bits.h"
#include "asm_string_store.h"
#include "asm_stack_call.h"
#include "koperation_data.h"
#include "koperation_result.h"
#include "koperation_emitter.h"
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
struct EmitKoperationData : PassInfoMixin<EmitKoperationData> {
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    const char *out = std::getenv("P_X86_KOP_DATA_OUT");
    if (!out || !*out) report_fatal_error("P_X86_KOP_DATA_OUT required");
    koperation_data::emitAll(out);
    koperation_data::emitIntrinsicSites(module, out);
    const char *candidates = std::getenv("P_X86_KOP_CANDIDATES");
    if (candidates && *candidates)
      koperation_data::emitCandidates(out, candidates);
    else {
      SmallString<256> path(out);
      sys::path::append(path, "candidate-opcodes.tsv");
      if (std::error_code error = sys::fs::remove(path))
        report_fatal_error(Twine("KOperation candidate report cleanup: ") +
                           error.message());
    }
    return PreservedAnalyses::all();
  }
};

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
              !ebpfos::koperationFunction(*call) &&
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

static bool matchPushfPopKoperation(CallBase *call, InlineAsm *assembly);
static bool matchInvlpgKoperation(CallBase *call, InlineAsm *assembly);
static bool matchRdseed64Koperation(CallBase *call, InlineAsm *assembly);
static bool matchCpuidKoperation(CallBase *call, InlineAsm *assembly);
static const koperation_data::OpcodeRecipe *matchTimestampKoperation(
    CallBase *call, InlineAsm *assembly);
static int matchReadCrKoperation(CallBase *call, InlineAsm *assembly);
static CallBase *matchReloadCr3Koperation(CallBase *read, InlineAsm *assembly);
static bool matchCombinedReloadCr3Koperation(CallBase *call, InlineAsm *assembly);

struct Inventory : PassInfoMixin<Inventory> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    // Descriptor bindings describe the source ISA, before retargeting to BPF.
    const bool x86Source = Triple(M.getTargetTriple()).getArch() == Triple::x86_64;
    const char *path = std::getenv("P_X86_RECORD");
    if (!path) { errs() << "P_X86_RECORD is required\n"; return PreservedAnalyses::all(); }
    std::error_code error;
    raw_fd_ostream out(path, error, sys::fs::OF_None);
    if (error) { errs() << error.message() << '\n'; return PreservedAnalyses::all(); }
    std::unique_ptr<raw_fd_ostream> ready;
    if (const char *readyPath = std::getenv("P_X86_READY_RECORD")) {
      ready = std::make_unique<raw_fd_ostream>(readyPath, error,
                                                sys::fs::OF_None);
      if (error) report_fatal_error(Twine("cannot write ready record: ") +
                                     error.message());
    }
    unsigned pushf64BtfId = koperation_data::descriptorId(M, "pushf64");
    unsigned invlpgBtfId = koperation_data::descriptorId(M, "invlpg");
    unsigned rdseed64BtfId = koperation_data::descriptorId(M, "rdseed64");
    unsigned cpuidBtfId = koperation_data::descriptorId(M, "cpuid");
    unsigned timestampBtfIds[2] = {};
    for (unsigned i = 0; i < 2; ++i) {
      timestampBtfIds[i] = koperation_data::descriptorId(M, i ? "rdtscp" : "rdtsc");
    }
    unsigned readCrBtfIds[5] = {};
    for (unsigned number : {0, 2, 3, 4}) {
      readCrBtfIds[number] = koperation_data::descriptorId(M,
          "read_cr" + std::to_string(number));
    }
    unsigned reloadCr3BtfId = koperation_data::descriptorId(M, "reload_cr3");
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
            if (!x86Source) { ++rowIndex; continue; }
            int crNumber = matchReadCrKoperation(call, assembly);
            const auto *timestamp = matchTimestampKoperation(call, assembly);
            bool reloadWrite = false;
            bool reloadRead = reloadCr3BtfId &&
                              matchReloadCr3Koperation(call, assembly);
            bool reloadCombined = reloadCr3BtfId &&
                                  matchCombinedReloadCr3Koperation(call, assembly);
            if (reloadCr3BtfId) {
              auto *prior = dyn_cast_or_null<CallBase>(
                  call->getPrevNonDebugInstruction());
              if (prior)
                if (auto *priorAsm = dyn_cast<InlineAsm>(prior->getCalledOperand()))
                  reloadWrite = matchReloadCr3Koperation(prior, priorAsm) == call;
            }
            if (ready && ((timestamp && timestampBtfIds[timestamp->id == "RDTSCP"]) ||
                          reloadRead || reloadWrite || reloadCombined ||
                          (crNumber >= 0 && readCrBtfIds[crNumber]) ||
                          (pushf64BtfId &&
                           matchPushfPopKoperation(call, assembly)) ||
                          (invlpgBtfId &&
                           matchInvlpgKoperation(call, assembly)) ||
                          (rdseed64BtfId &&
                           matchRdseed64Koperation(call, assembly)) ||
                          (cpuidBtfId &&
                           matchCpuidKoperation(call, assembly))))
              *ready << rowIndex << '\t' << entry.str();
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
              if (ready && x86Source &&
                  koperation_data::bindIntrinsic(*call))
                *ready << rowIndex << '\t' << entry.str();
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

using koperation_data::emitKoperation;

static bool lowerKoperationIntrinsic(CallBase *call) {
  auto binding = koperation_data::bindIntrinsic(*call);
  if (!binding) return false;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  Value *replacement = nullptr;
  if (binding.outputBits) {
    IRBuilder<> slots(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
    auto *outputType = builder.getIntNTy(binding.outputBits);
    Value *output = slots.CreateAlloca(outputType, nullptr, "kop.output");
    builder.CreateStore(ConstantInt::get(outputType, 0), output);
    Value *result = emitKoperation(builder, binding.btfId, binding.payload, {output}, 64);
    replacement = builder.CreateInsertValue(PoisonValue::get(call->getType()), result, 0);
    Value *auxiliary = builder.CreateLoad(outputType, output);
    replacement = builder.CreateInsertValue(replacement,
        builder.CreateZExtOrTrunc(auxiliary, builder.getInt32Ty()), 1);
  } else {
    SmallVector<Value *> arguments;
    for (Value *argument : call->args()) arguments.push_back(argument);
    replacement = emitKoperation(builder, binding.btfId, binding.payload, arguments, 64);
  }
  if (!call->getType()->isVoidTy()) call->replaceAllUsesWith(replacement);
  call->eraseFromParent();
  return true;
}

// The source binder has checked the operand's role and scratch register.
// Normalize that register in an MCInst copy while the parser context is live.
static const koperation_data::OpcodeRecipe *bindKoperationRegisterAbi(
    const MCInst &instruction, unsigned operand, StringRef abiRegister,
    const MCInstrInfo &info, const MCRegisterInfo &registerInfo,
    MCContext &context, const MCSubtargetInfo &subtarget, const Target &target) {
  MCInst normalized = instruction;
  for (unsigned reg = 1; reg < registerInfo.getNumRegs(); ++reg)
    if (StringRef(registerInfo.getName(reg)) == abiRegister) {
      normalized.getOperand(operand).setReg(reg);
      break;
    }
  auto emitter = std::unique_ptr<MCCodeEmitter>(target.createMCCodeEmitter(info, context));
  auto binding = koperation_data::bindMCInstruction(normalized, info, *emitter, subtarget);
  if (!binding) { consumeError(binding.takeError()); return nullptr; }
  return *binding;
}

// A balanced PUSHF64/POP64r pair returns RFLAGS without changing the source
// stack. Bind the decoded pair, not its assembly spelling, to the nullary
// RFLAGS-read KOperation. A standalone push still needs a stack model.
static ebpfos::AssemblyShape assemblyShape(CallBase *call, InlineAsm *assembly) {
  ebpfos::AssemblyShape shape;
  shape.sideEffects=assembly->hasSideEffects();
  shape.branch=!isa<CallInst>(call);
  // Callers select x86 source; the shared MC decoder uses its 64-bit mode.
  // The module is already retargeted to BPF during lowering.
  shape.x86=true;shape.x86_64=true;
  shape.integerOutput=call->getType()->isIntegerTy();
  if(shape.integerOutput)shape.outputBits=call->getType()->getIntegerBitWidth();
  for(const auto &constraint:assembly->ParseConstraints()) {
    shape.directOperands &= !constraint.isIndirect && !constraint.isMultipleAlternative;
    if(constraint.Type==InlineAsm::isClobber) {
      shape.pseudoClobbers &= constraint.Codes.size()==1 &&
        ebpfos::asmPseudoClobber(constraint.Codes.front());
    } else if(constraint.Type==InlineAsm::isOutput) {
      ++shape.outputs;
      if(constraint.Codes.size()==1)shape.outputConstraint=constraint.Codes.front();
      else shape.directOperands=false;
    } else ++shape.inputs;
  }
  shape.inputs=std::max<unsigned>(shape.inputs,call->arg_size());
  // A non-void aggregate is not a nullary, void IRQ transition.
  if(!call->getType()->isVoidTy() && !shape.outputs)shape.directOperands=false;
  return shape;
}
static bool matchPushfPopKoperation(CallBase *call, InlineAsm *assembly) {
  if(!ebpfos::flagsSnapshotShape(assemblyShape(call,assembly)))return false;
  const koperation_data::OpcodeRecipe *recipe = nullptr;
  unsigned position = 0;
  auto inspect = [&](const MCInst &instruction, const MCInstrInfo &info,
                     const MCRegisterInfo &, MCContext &context,
                     const MCSubtargetInfo &subtarget, const Target &target) {
    if (position++ || instruction.getFlags() || instruction.getNumOperands())
      return;
    auto emitter = std::unique_ptr<MCCodeEmitter>(target.createMCCodeEmitter(info, context));
    auto binding = koperation_data::bindMCInstruction(instruction, info, *emitter, subtarget);
    if (!binding) { consumeError(binding.takeError()); return; }
    recipe = *binding;
  };
  return asm_lifter::flagsSnapshot(assembly->getAsmString(), inspect) &&
         recipe && StringRef(recipe->id) == "PUSHF64";
}

static bool liftPushfPopKoperation(CallBase *call, InlineAsm *assembly,
                                  unsigned btfId) {
  if (!btfId || !matchPushfPopKoperation(call, assembly))
    return false;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  Value *flags = emitKoperation(builder, btfId, btfId, {}, 64);
  call->replaceAllUsesWith(flags);
  call->eraseFromParent();
  return true;
}

// CLI and STI are context transitions, not scalar instructions. Bind only a
// complete local save/restore region to the stock verifier's IRQ flag token.
// The source flags must be used solely to restore the original IF bit.
static bool irqOpcode(CallInst *call, StringRef opcode) {
  auto *assembly = call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
  if (!assembly || !ebpfos::irqStateShape(assemblyShape(call,assembly)))return false;
  auto state = asm_lifter::irqState(assembly->getAsmString());
  return state && opcode == (*state ? "CLI" : "STI");
}

static unsigned liftLocalIrqRegions(Function &function, unsigned flagsBtfId = 0) {
  struct Restore { BranchInst *guard; BasicBlock *join; CallInst *sti; bool fold; };
  struct Region { CallInst *flags, *disable; SmallVector<Restore> restores; };
  SmallVector<Region> regions;
  DominatorTree dominance(function);
  PostDominatorTree postDominance(function);
  for (Instruction &inst : instructions(function)) {
    auto *flags = dyn_cast<CallInst>(&inst);
    auto *assembly = flags ? dyn_cast<InlineAsm>(flags->getCalledOperand()) : nullptr;
    if (!assembly || !matchPushfPopKoperation(flags, assembly) ||
        flags->use_empty()) continue;
    auto *disable = dyn_cast_or_null<CallInst>(flags->getNextNonDebugInstruction());
    if (!irqOpcode(disable, "CLI")) continue;
    Region region{flags, disable, {}};
    bool valid = true;
    // LCSSA and CFG joins can forward the saved flags through PHIs. A closed
    // graph whose incoming values are this save or another such PHI carries
    // the same value, including loop self-edges. Dominance excludes a copy
    // reached before this save; a mixed save, constant or undef is not a copy.
    SmallPtrSet<Value *, 32> copies;
    SmallVector<Value *> orderedCopies;
    SmallVector<Value *> pendingCopies{flags};
    while (!pendingCopies.empty()) {
      Value *value = pendingCopies.pop_back_val();
      if (!copies.insert(value).second) continue;
      orderedCopies.push_back(value);
      for (User *user : value->users())
        if (isa<PHINode>(user)) pendingCopies.push_back(user);
    }
    for (Value *value : copies)
      if (auto *phi = dyn_cast<PHINode>(value)) {
        if (!dominance.dominates(flags, phi) ||
            llvm::any_of(phi->incoming_values(),
                         [&](Value *input) { return !copies.contains(input); })) {
          valid = false; break;
        }
      }
    if (!valid) continue;
    // Flags may feed several exit guards, but may not escape or be observed
    // except for the original IF restore test. Keep native calls using flags.
    SmallPtrSet<User *, 32> seenUses;
    SmallVector<User *> uses;
    for (Value *value : orderedCopies)
      for (User *user : value->users())
        if (!copies.contains(user) && seenUses.insert(user).second)
          uses.push_back(user);
    for (User *user : uses) {
      auto *mask = dyn_cast<BinaryOperator>(user);
      if (!mask || mask->getOpcode() != Instruction::And || mask->use_empty()) {
        valid = false; break;
      }
      Value *other = mask->getOperand(copies.contains(mask->getOperand(0)) ? 1 : 0);
      auto *bit = dyn_cast<ConstantInt>(other);
      if (!bit || bit->getZExtValue() != 512) { valid = false; break; }
      for (User *test : mask->users()) {
        auto *condition = dyn_cast<ICmpInst>(test);
        if (!condition || condition->use_empty() ||
            (condition->getPredicate() != ICmpInst::ICMP_EQ &&
             condition->getPredicate() != ICmpInst::ICMP_NE)) {
          valid = false; break;
        }
        Value *zero = condition->getOperand(condition->getOperand(0) == mask ? 1 : 0);
        if (!isa<ConstantInt>(zero) || !cast<ConstantInt>(zero)->isZero()) {
          valid = false; break;
        }
        for (User *use : condition->users()) {
          auto *guard = dyn_cast<BranchInst>(use);
          if (!guard || !guard->isConditional() ||
              !dominance.dominates(disable, guard)) { valid = false; break; }
          unsigned enabled = condition->getPredicate() == ICmpInst::ICMP_NE ? 0 : 1;
          BasicBlock *enable = guard->getSuccessor(enabled);
          BasicBlock *join = guard->getSuccessor(1 - enabled);
          if (enable->getSinglePredecessor() != guard->getParent()) {
            valid = false; break;
          }
          // Preserve an effectful IF-enabled arm. It must be a closed CFG
          // region with one STI, and every completing path must pass it.
          SmallPtrSet<BasicBlock *, 32> arm;
          SmallVector<BasicBlock *> pending{enable};
          CallInst *sti = nullptr;
          bool fold = true;
          while (!pending.empty() && valid) {
            BasicBlock *block = pending.pop_back_val();
            if (block == join || !arm.insert(block).second) continue;
            if (block == guard->getParent() || succ_empty(block)) {
              valid = false; break;
            }
            for (Instruction &instruction : *block) {
              if (instruction.isDebugOrPseudoInst() || instruction.isTerminator()) continue;
              auto *call = dyn_cast<CallInst>(&instruction);
              if (irqOpcode(call, "STI")) {
                if (sti) { valid = false; break; }
                sti = call;
              } else fold = false;
            }
            for (BasicBlock *next : successors(block)) pending.push_back(next);
          }
          if (!valid || !sti || !postDominance.dominates(sti->getParent(), enable)) {
            valid = false; break;
          }
          auto *finish = dyn_cast<BranchInst>(sti->getParent()->getTerminator());
          if (!finish || !finish->isUnconditional() || finish->getSuccessor(0) != join ||
              sti->getNextNonDebugInstruction() != finish) { valid = false; break; }
          for (BasicBlock *block : arm)
            for (BasicBlock *pred : predecessors(block))
              if (!arm.contains(pred) &&
                  !(block == enable && pred == guard->getParent())) valid = false;
          fold &= arm.size() == 1;
          // Different PHI values also require keeping the original IF branch.
          for (PHINode &phi : join->phis()) {
            int bypass = phi.getBasicBlockIndex(guard->getParent());
            int enabled = phi.getBasicBlockIndex(sti->getParent());
            fold &= bypass >= 0 && enabled >= 0 &&
                    phi.getIncomingValue(bypass) == phi.getIncomingValue(enabled);
          }
          if (!valid || (!fold && !flagsBtfId)) { valid = false; break; }
          region.restores.push_back({guard, join, sti, fold});
        }
        if (!valid) break;
      }
      if (!valid) break;
    }
    if (!valid || region.restores.empty()) continue;
    SmallPtrSet<BasicBlock *, 8> guards;
    for (Restore restore : region.restores)
      guards.insert(restore.guard->getParent());
    // Every completion path from CLI must cross one of these restore guards.
    // Revisiting the save block would overwrite a live verifier IRQ token.
    SmallPtrSet<BasicBlock *, 32> visited;
    SmallVector<BasicBlock *> pending{disable->getParent()};
    while (!pending.empty() && valid) {
      BasicBlock *block = pending.pop_back_val();
      if (!visited.insert(block).second || guards.contains(block)) continue;
      if (succ_empty(block)) { valid = false; break; }
      for (BasicBlock *next : successors(block)) {
        if (next == disable->getParent()) { valid = false; break; }
        pending.push_back(next);
      }
    }
    if (!valid) continue;
    // A consumed token must not reach another restore without a fresh save.
    // Loops that begin another complete region can reuse its stack slot.
    for (Restore restore : region.restores) {
      visited.clear(); pending = {restore.join};
      while (!pending.empty() && valid) {
        BasicBlock *block = pending.pop_back_val();
        if (!visited.insert(block).second || block == flags->getParent()) continue;
        if (guards.contains(block)) { valid = false; break; }
        for (BasicBlock *next : successors(block)) pending.push_back(next);
      }
      if (!valid) break;
    }
    if (valid) regions.push_back(std::move(region));
  }
  if (regions.empty()) return 0;
  Module &module = *function.getParent();
  unsigned saveId=koperation_data::descriptorId(module,"cli_save");
  unsigned restoreId=koperation_data::descriptorId(module,"irq_restore_if");
  // Keep the prior source-call graph when the configured image lacks this
  // descriptor. Those real helper bodies remain closure obligations; this
  // does not bind them to native execution or claim the new lowering.
  if (!saveId || !restoreId) {
    LLVMContext &context = module.getContext();
    auto *type = FunctionType::get(Type::getVoidTy(context),
                                  {PointerType::getUnqual(context)}, false);
    auto save = module.getOrInsertFunction("bpf_local_irq_save", type);
    auto restore = module.getOrInsertFunction("bpf_local_irq_restore", type);
    DIBuilder debug(module, true);
    auto *file = debug.createFile("irq_regions", ".");
    auto *word = debug.createBasicType("unsigned long", 64, dwarf::DW_ATE_unsigned);
    auto *prototype = debug.createSubroutineType(debug.getOrCreateTypeArray(
        {nullptr, debug.createPointerType(word, 64)}));
    for (FunctionCallee callee : {save, restore}) {
      auto *declaration = cast<Function>(callee.getCallee());
      if (!declaration->getSubprogram())
        declaration->setSubprogram(debug.createFunction(file, declaration->getName(),
            declaration->getName(), file, 0, prototype, 0, DINode::FlagPrototyped,
            DISubprogram::SPFlagZero));
    }
    debug.finalize();
  }
  auto emitIrq=[&](IRBuilder<> &at,unsigned id,Value *slot,bool writing) {
    if (saveId && restoreId)
      koperation_data::emitKoperation(at,id,id,{slot},64,true,8,writing);
    else
      at.CreateCall(module.getFunction(writing?"bpf_local_irq_save":"bpf_local_irq_restore"),{slot});
  };
  for (Region region : regions) {
    IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
    auto *slot = entry.CreateAlloca(entry.getInt64Ty(), nullptr, "irq.flags");
    IRBuilder<> begin(region.disable);
    begin.SetCurrentDebugLocation(region.disable->getDebugLoc());
    emitIrq(begin,saveId,slot,true);
    bool retainIf = false;
    SmallVector<WeakTrackingVH> dead;
    for (User *user : region.flags->users()) dead.push_back(user);
    for (Restore restore : region.restores) {
      if (restore.fold) {
        IRBuilder<> end(restore.guard);
        end.SetCurrentDebugLocation(restore.guard->getDebugLoc());
        emitIrq(end,restoreId,slot,false);
        end.CreateBr(restore.join);
        restore.guard->eraseFromParent();
      } else {
        retainIf = true;
        IRBuilder<> at(restore.sti);
        at.SetCurrentDebugLocation(restore.sti->getDebugLoc());
        emitIrq(at,restoreId,slot,false);
        restore.sti->eraseFromParent();
        // The bypass saved IF=0, but still owns a token that must be consumed.
        BasicBlock *bypass = SplitEdge(restore.guard->getParent(), restore.join);
        IRBuilder<> end(bypass->getTerminator());
        emitIrq(end,restoreId,slot,false);
      }
    }
    if (retainIf) {
      // Only IF is observable here. Its MC-bound read remains before CLI;
      // no flags-slot load or assumption that the caller enabled IRQs.
      auto *assembly = cast<InlineAsm>(region.flags->getCalledOperand());
      liftPushfPopKoperation(region.flags, assembly, flagsBtfId);
    } else {
      region.flags->replaceAllUsesWith(ConstantInt::get(region.flags->getType(), 0));
      region.flags->eraseFromParent();
    }
    region.disable->eraseFromParent();
    for (WeakTrackingVH value : dead)
      if (auto *inst = dyn_cast_or_null<Instruction>(value))
        RecursivelyDeleteTriviallyDeadInstructions(inst);
    errs() << "P_ASM_IRQ_REGION\t" << function.getName() << '\t'
           << region.restores.size() << '\n';
  }
  EliminateUnreachableBlocks(function);
  return regions.size();
}

// Bind an address-only INVLPG through its MC identity and memory operands.
// The KOperation proof accepts the original scalar linear address; no host
// pointer dereference or fabricated BPF pointer is involved.
static bool matchInvlpgKoperation(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects() ||
      !call->getType()->isVoidTy() || call->arg_size() != 1 ||
      !call->getArgOperand(0)->getType()->isIntegerTy(64))
    return false;
  auto constraints = assembly->ParseConstraints();
  bool input = false;
  for (const auto &constraint : constraints) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return false;
    } else if (constraint.Type == InlineAsm::isInput && !input &&
               !constraint.isIndirect && !constraint.isMultipleAlternative &&
               constraint.Codes.size() == 1 &&
               (constraint.Codes.front() == "r" ||
                constraint.Codes.front() == "q" ||
                constraint.Codes.front() == "er")) {
      input = true;
    } else {
      return false;
    }
  }
  if (!input) return false;
  asm_lifter::BoundOperand bound{"%r11", "R11", call->getArgOperand(0)};
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), {bound}, expanded))
    return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  const koperation_data::OpcodeRecipe *recipe = nullptr;
  auto bind = [&](const MCInst &instruction, const MCInstrInfo &info,
                  const MCRegisterInfo &registerInfo, MCContext &context,
                  const MCSubtargetInfo &subtarget, const Target &target) {
    if (info.getName(instruction.getOpcode()) != "INVLPG" ||
        instruction.getFlags() || instruction.getNumOperands() != 5 ||
        !instruction.getOperand(0).isReg() ||
        StringRef(registerInfo.getName(instruction.getOperand(0).getReg())) != "R11" ||
        !instruction.getOperand(1).isImm() || instruction.getOperand(1).getImm() != 1 ||
        !instruction.getOperand(2).isReg() || instruction.getOperand(2).getReg() != 0 ||
        !instruction.getOperand(3).isImm() || instruction.getOperand(3).getImm() != 0 ||
        !instruction.getOperand(4).isReg() || instruction.getOperand(4).getReg() != 0)
      return;
    recipe = bindKoperationRegisterAbi(instruction, 0, "RDI", info, registerInfo,
                                       context, subtarget, target);
  };
  return asm_lifter::parse(expanded, instructions, registers, opcodes, bind) &&
         instructions.size() == 1 && recipe && recipe->id == "INVLPG";
}

static bool liftInvlpgKoperation(CallBase *call, InlineAsm *assembly,
                                unsigned btfId) {
  if (!btfId || !matchInvlpgKoperation(call, assembly))
    return false;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  emitKoperation(builder, btfId, btfId, {call->getArgOperand(0)}, 64);
  call->eraseFromParent();
  return true;
}

// LLVM uses MOV64rc for every control-register read. The bound source CR
// register, not the opcode name alone, selects one reviewed descriptor.
static int matchReadCrKoperation(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects() ||
      !call->getType()->isIntegerTy(64) || call->arg_size() != 0)
    return -1;
  // Most scalar-output asm is unrelated. Besides avoiding unnecessary MC
  // parses, this keeps non-CR operand modifiers out of this narrow binder.
  if (!StringRef(assembly->getAsmString()).contains_insensitive("cr"))
    return -1;
  auto constraints = assembly->ParseConstraints();
  bool output = false;
  for (const auto &constraint : constraints) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return -1;
    } else if (constraint.Type == InlineAsm::isOutput && !output &&
               !constraint.isIndirect && !constraint.isMultipleAlternative &&
               constraint.Codes.size() == 1 &&
               (constraint.Codes.front() == "r" ||
                constraint.Codes.front() == "q" ||
                constraint.Codes.front() == "er")) {
      output = true;
    } else {
      return -1;
    }
  }
  if (!output) return -1;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(),
                          {{"%r10", "R10", nullptr}}, expanded))
    return -1;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  const koperation_data::OpcodeRecipe *recipe = nullptr;
  auto bind = [&](const MCInst &instruction, const MCInstrInfo &info,
                  const MCRegisterInfo &registerInfo, MCContext &context,
                  const MCSubtargetInfo &subtarget, const Target &target) {
    if (info.getName(instruction.getOpcode()) != "MOV64rc" ||
        instruction.getFlags() || instruction.getNumOperands() != 2 ||
        !instruction.getOperand(0).isReg() ||
        !instruction.getOperand(1).isReg() ||
        StringRef(registerInfo.getName(instruction.getOperand(0).getReg())) != "R10")
      return;
    recipe = bindKoperationRegisterAbi(instruction, 0, "RAX", info, registerInfo,
                                       context, subtarget, target);
  };
  if (!asm_lifter::parse(expanded, instructions, registers, opcodes, bind) ||
      instructions.size() != 1 || !recipe)
    return -1;
  for (int number : {0, 2, 3, 4})
    if (recipe->kfunc == ("read_cr" + std::to_string(number))) return number;
  return -1;
}

static bool liftReadCrKoperation(CallBase *call, InlineAsm *assembly,
                                const unsigned *btfIds) {
  int number = matchReadCrKoperation(call, assembly);
  if (number < 0 || !btfIds[number]) return false;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  Value *value = emitKoperation(builder, btfIds[number], btfIds[number], {}, 64);
  call->replaceAllUsesWith(value);
  call->eraseFromParent();
  return true;
}

// One MOV64cr is safe only when its entire source is the immediately
// preceding MOV64rc from this CPU. The KOperation reads CR3 again at the
// write point, so no BPF scalar can select a page table.
static bool matchCombinedReloadCr3Koperation(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !call->getType()->isVoidTy() || call->arg_size() ||
      call->getNumOperandBundles() || !assembly->hasSideEffects() ||
      assembly->canThrow() || assembly->getDialect()!=InlineAsm::AD_ATT)
    return false;
  std::set<unsigned> clobbered;
  for (const auto &constraint:assembly->ParseConstraints()) {
    if (constraint.Type!=InlineAsm::isClobber || constraint.Codes.size()!=1 ||
        constraint.isIndirect || constraint.isMultipleAlternative) return false;
    StringRef code=constraint.Codes.front();
    if ((ebpfos::asmPseudoClobber(code))) continue;
    if (!code.consume_front("{") || !code.consume_back("}")) return false;
    auto reg=asm_lifter::machineRegister(code.upper());
    if (!reg) return false;
    clobbered.insert(reg->index);
  }
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  if (!asm_lifter::parse(assembly->getAsmString(),instructions,registers,opcodes,{},true,true) ||
      instructions.size()!=2) return false;
  const auto &read=instructions[0], &write=instructions[1];
  if (opcodes->getName(read.getOpcode())!="MOV64rc" ||
      opcodes->getName(write.getOpcode())!="MOV64cr" ||
      read.getFlags() || write.getFlags() ||
      read.getNumOperands()!=2 || write.getNumOperands()!=2) return false;
  for (const auto *inst:{&read,&write})
    for (const auto &operand:*inst) if (!operand.isReg()) return false;
  auto temporary=asm_lifter::machineRegister(registers->getName(read.getOperand(0).getReg()));
  return temporary && temporary->bits==64 && temporary->index!=4 &&
      clobbered.count(temporary->index) &&
      StringRef(registers->getName(read.getOperand(1).getReg()))=="CR3" &&
      StringRef(registers->getName(write.getOperand(0).getReg()))=="CR3" &&
      read.getOperand(0).getReg()==write.getOperand(1).getReg();
}

static bool liftCombinedReloadCr3Koperation(CallBase *call, InlineAsm *assembly,
                                          unsigned btfId) {
  if (!btfId || !matchCombinedReloadCr3Koperation(call,assembly)) return false;
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  emitKoperation(builder,btfId,btfId,{},64);
  call->eraseFromParent();
  return true;
}

static CallBase *matchReloadCr3Koperation(CallBase *read, InlineAsm *assembly) {
  if (matchReadCrKoperation(read, assembly) != 3) return nullptr;
  auto *write = dyn_cast_or_null<CallBase>(read->getNextNonDebugInstruction());
  if (!write || !isa<CallInst>(write) || !write->getType()->isVoidTy() ||
      write->arg_size() != 1 || write->getArgOperand(0) != read)
    return nullptr;
  auto *writeAsm = dyn_cast<InlineAsm>(write->getCalledOperand());
  if (!writeAsm || !writeAsm->hasSideEffects())
    return nullptr;
  bool input = false;
  for (const auto &constraint : writeAsm->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return nullptr;
    } else if (constraint.Type == InlineAsm::isInput && !input &&
               !constraint.isIndirect && !constraint.isMultipleAlternative &&
               constraint.Codes.size() == 1 &&
               (constraint.Codes.front() == "r" ||
                constraint.Codes.front() == "q" ||
                constraint.Codes.front() == "er")) {
      input = true;
    } else {
      return nullptr;
    }
  }
  if (!input) return nullptr;
  for (User *user : read->users())
    if (user != write && !isa<DbgInfoIntrinsic>(user)) return nullptr;
  std::string expanded;
  if (!asm_lifter::expand(writeAsm->getAsmString(),
                          {{"%r10", "R10", read}}, expanded))
    return nullptr;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  const koperation_data::OpcodeRecipe *recipe = nullptr;
  auto bind = [&](const MCInst &instruction, const MCInstrInfo &info,
                  const MCRegisterInfo &registerInfo, MCContext &context,
                  const MCSubtargetInfo &subtarget, const Target &target) {
    if (info.getName(instruction.getOpcode()) != "MOV64cr" ||
        instruction.getFlags() || instruction.getNumOperands() != 2 ||
        !instruction.getOperand(0).isReg() ||
        !instruction.getOperand(1).isReg() ||
        StringRef(registerInfo.getName(instruction.getOperand(1).getReg())) != "R10")
      return;
    recipe = bindKoperationRegisterAbi(instruction, 1, "RAX", info, registerInfo,
                                       context, subtarget, target);
  };
  if (!asm_lifter::parse(expanded, instructions, registers, opcodes, bind) ||
      instructions.size() != 1 || !recipe || StringRef(recipe->id) != "RELOAD_CR3")
    return nullptr;
  return write;
}

static bool liftReloadCr3Koperation(CallBase *read, InlineAsm *assembly,
                                   unsigned btfId,
                                   std::set<Instruction *> &pendingWrites) {
  if (!btfId) return false;
  CallBase *write = matchReloadCr3Koperation(read, assembly);
  if (!write) return false;
  IRBuilder<> builder(read);
  builder.SetCurrentDebugLocation(read->getDebugLoc());
  emitKoperation(builder, btfId, btfId, {}, 64);
  pendingWrites.insert(write);
  read->replaceAllUsesWith(PoisonValue::get(read->getType()));
  read->eraseFromParent();
  return true;
}

// RDSEED64r returns a scalar and CF. The byte output gives the stock
// verifier a concrete writable location for CF while MC binds the source
// instruction's destination register to the descriptor's RAX ABI.
static bool matchRdseed64Koperation(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects() ||
      call->arg_size() != 0)
    return false;
  auto *result = dyn_cast<StructType>(call->getType());
  if (!result || result->getNumElements() != 2 ||
      !result->getElementType(0)->isIntegerTy(8) ||
      !result->getElementType(1)->isIntegerTy(64))
    return false;
  auto constraints = assembly->ParseConstraints();
  unsigned outputs = 0;
  for (const auto &constraint : constraints) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{memory}"))
        return false;
      continue;
    }
    if (constraint.Type != InlineAsm::isOutput || constraint.isIndirect ||
        constraint.isMultipleAlternative || constraint.Codes.size() != 1)
      return false;
    StringRef code = constraint.Codes.front();
    if ((outputs == 0 && code != "{@ccc}") ||
        (outputs == 1 && code != "r") || outputs > 1)
      return false;
    ++outputs;
  }
  if (outputs != 2) return false;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(),
                          {{"", "", nullptr}, {"%rax", "RAX", nullptr}},
                          expanded))
    return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  const koperation_data::OpcodeRecipe *recipe = nullptr;
  auto inspect = [&](const MCInst &instruction, const MCInstrInfo &info,
                     const MCRegisterInfo &registerInfo, MCContext &context,
                     const MCSubtargetInfo &subtarget, const Target &target) {
    if (instruction.getFlags() || instruction.getNumOperands() != 1 ||
        !instruction.getOperand(0).isReg() ||
        StringRef(registerInfo.getName(instruction.getOperand(0).getReg())) != "RAX")
      return;
    auto emitter = std::unique_ptr<MCCodeEmitter>(target.createMCCodeEmitter(info, context));
    auto binding = koperation_data::bindMCInstruction(instruction, info, *emitter, subtarget);
    if (!binding) { consumeError(binding.takeError()); return; }
    recipe = *binding;
  };
  if (!asm_lifter::parse(expanded, instructions, registers, opcodes, inspect) ||
      instructions.size() != 1 ||
      !recipe || StringRef(recipe->id) != "RDSEED64")
    return false;
  return true;
}

static bool liftRdseed64Koperation(CallBase *call, InlineAsm *assembly,
                                  unsigned btfId) {
  if (!btfId || !matchRdseed64Koperation(call, assembly))
    return false;
  IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
  Value *successAddress = entry.CreateAlloca(entry.getInt8Ty());
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  builder.CreateStore(builder.getInt8(0), successAddress);
  Value *value = emitKoperation(builder, btfId, btfId,
                                {successAddress}, 64);
  Value *success = builder.CreateLoad(builder.getInt8Ty(), successAddress);
  Value *result = PoisonValue::get(call->getType());
  result = builder.CreateInsertValue(result, success, 0);
  result = builder.CreateInsertValue(result, value, 1);
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

// CPUID has implicit EAX/ECX inputs and EAX/EBX/ECX/EDX outputs. Validate
// those fixed-register constraints before binding the operand-free MCInst.
static bool matchCpuidKoperation(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects() ||
      call->arg_size() != 2 ||
      !call->getArgOperand(0)->getType()->isIntegerTy(32) ||
      !call->getArgOperand(1)->getType()->isIntegerTy(32))
    return false;
  auto *result = dyn_cast<StructType>(call->getType());
  if (!result || result->getNumElements() != 4)
    return false;
  for (Type *element : result->elements())
    if (!element->isIntegerTy(32)) return false;
  unsigned operand = 0;
  const StringRef codes[] = {"{ax}", "{bx}", "{cx}", "{dx}", "0", "2"};
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}" &&
           constraint.Codes.front() != "{memory}"))
        return false;
      continue;
    }
    if (operand >= 6 || constraint.isIndirect || constraint.isCommutative ||
        constraint.isMultipleAlternative || constraint.Codes.size() != 1 ||
        constraint.Type != (operand < 4 ? InlineAsm::isOutput : InlineAsm::isInput) ||
        constraint.Codes.front() != codes[operand])
      return false;
    ++operand;
  }
  if (operand != 6) return false;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), {}, expanded))
    return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  const koperation_data::OpcodeRecipe *recipe = nullptr;
  auto inspect = [&](const MCInst &instruction, const MCInstrInfo &info,
                     const MCRegisterInfo &, MCContext &context,
                     const MCSubtargetInfo &subtarget, const Target &target) {
    if (instruction.getFlags() || instruction.getNumOperands()) return;
    auto emitter = std::unique_ptr<MCCodeEmitter>(target.createMCCodeEmitter(info, context));
    auto binding = koperation_data::bindMCInstruction(instruction, info, *emitter, subtarget);
    if (!binding) { consumeError(binding.takeError()); return; }
    recipe = *binding;
  };
  return asm_lifter::parse(expanded, instructions, registers, opcodes, inspect) &&
         instructions.size() == 1 && recipe && StringRef(recipe->id) == "CPUID";
}

static bool liftCpuidKoperation(CallBase *call, InlineAsm *assembly,
                               unsigned btfId) {
  if (!btfId || !matchCpuidKoperation(call, assembly)) return false;
  IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
  Value *output = entry.CreateAlloca(entry.getInt64Ty(), nullptr, "kop.cpuid.cd");
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  builder.CreateStore(builder.getInt64(0), output);
  Value *ab = emitKoperation(builder, btfId, btfId,
                            {call->getArgOperand(0), call->getArgOperand(1), output}, 64);
  Value *cd = builder.CreateLoad(builder.getInt64Ty(), output);
  Value *words[] = {ab, builder.CreateLShr(ab, 32), cd, builder.CreateLShr(cd, 32)};
  Value *result = PoisonValue::get(call->getType());
  for (unsigned i = 0; i < 4; ++i)
    result = builder.CreateInsertValue(result,
        builder.CreateTrunc(words[i], builder.getInt32Ty()), i);
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

// TSC instructions write EAX/EDX and optionally ECX. Even with 64-bit
// source outputs, each register result is a zero-extended 32-bit word.
static const koperation_data::OpcodeRecipe *matchTimestampKoperation(
    CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects() || !call->arg_empty())
    return nullptr;
  auto *result = dyn_cast<StructType>(call->getType());
  if (!result || (result->getNumElements() != 2 && result->getNumElements() != 3))
    return nullptr;
  unsigned bits = result->getElementType(0)->isIntegerTy(32) ? 32 : 64;
  for (Type *element : result->elements())
    if (!element->isIntegerTy(bits)) return nullptr;
  const StringRef codes[] = {"{ax}", "{dx}", "{cx}"};
  unsigned outputs = 0;
  bool ecxClobber = false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1) return nullptr;
      StringRef code = constraint.Codes.front();
      if (code == "{ecx}") ecxClobber = true;
      else if (!ebpfos::asmPseudoClobber(code))
        return nullptr;
      continue;
    }
    if (outputs >= result->getNumElements() ||
        constraint.Type != InlineAsm::isOutput || constraint.isIndirect ||
        constraint.isMultipleAlternative || constraint.Codes.size() != 1 ||
        constraint.Codes.front() != codes[outputs])
      return nullptr;
    ++outputs;
  }
  if (outputs != result->getNumElements()) return nullptr;
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), {}, expanded)) return nullptr;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  const koperation_data::OpcodeRecipe *recipe = nullptr;
  auto inspect = [&](const MCInst &instruction, const MCInstrInfo &info,
                     const MCRegisterInfo &, MCContext &context,
                     const MCSubtargetInfo &subtarget, const Target &target) {
    if (instruction.getFlags() || instruction.getNumOperands()) return;
    auto emitter = std::unique_ptr<MCCodeEmitter>(target.createMCCodeEmitter(info, context));
    auto binding = koperation_data::bindMCInstruction(instruction, info, *emitter, subtarget);
    if (!binding) { consumeError(binding.takeError()); return; }
    recipe = *binding;
  };
  if (!asm_lifter::parse(expanded, instructions, registers, opcodes, inspect) ||
      instructions.size() != 1 || !recipe) return nullptr;
  if (recipe->id == "RDTSC" && outputs == 2) return recipe;
  if (recipe->id == "RDTSCP" &&
      (outputs == 3 || (outputs == 2 && ecxClobber))) return recipe;
  return nullptr;
}

static bool liftTimestampKoperation(CallBase *call, InlineAsm *assembly,
                                   const unsigned *btfIds) {
  const auto *recipe = matchTimestampKoperation(call, assembly);
  if (!recipe) return false;
  bool serial = recipe->id == "RDTSCP";
  unsigned btfId = btfIds[serial];
  if (!btfId) return false;
  IRBuilder<> builder(call);
  builder.SetCurrentDebugLocation(call->getDebugLoc());
  SmallVector<Value *> arguments;
  Value *aux = nullptr;
  if (serial) {
    IRBuilder<> entry(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
    aux = entry.CreateAlloca(builder.getInt32Ty(), nullptr, "kop.tsc.aux");
    builder.CreateStore(builder.getInt32(0), aux);
    arguments.push_back(aux);
  }
  Value *timestamp = emitKoperation(builder, btfId, btfId, arguments, 64);
  Value *words[] = {timestamp, builder.CreateLShr(timestamp, 32),
                    serial ? builder.CreateLoad(builder.getInt32Ty(), aux) : nullptr};
  auto *type = cast<StructType>(call->getType());
  Value *result = PoisonValue::get(type);
  for (unsigned i = 0; i < type->getNumElements(); ++i) {
    Value *word = builder.CreateZExtOrTrunc(words[i], builder.getInt32Ty());
    result = builder.CreateInsertValue(result,
        builder.CreateZExtOrTrunc(word, type->getElementType(i)), i);
  }
  call->replaceAllUsesWith(result);
  call->eraseFromParent();
  return true;
}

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
    // Direct source-component compilation can reach these intrinsics without
    // the earlier whole-image descriptor pass. Use that same ABI matcher;
    // a supplied binding table remains authoritative, including missing IDs.
    if (x86Source && !M.getNamedMetadata("ebpfos.koperation.bindings")) {
      bool frames=false;
      for (Function &function:M) {
        for (Instruction &instruction:instructions(function))
          if (auto *call=dyn_cast<IntrinsicInst>(&instruction))
            frames |= call->getIntrinsicID()==Intrinsic::frameaddress ||
                      call->getIntrinsicID()==Intrinsic::returnaddress;
        if (frames)break;
      }
      if (frames)if (const char *path=std::getenv("EBPFOS_TYPE_BTF")) {
        ebpfos::BTF image(path);
        if (image.data)koperation_data::bindDescriptors(M,image);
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
    unsigned pushf64BtfId = koperation_data::descriptorId(M, "pushf64");
    unsigned changed = variadicCalls + unusedNativeTails + nativeVaLists + ebpfos::lowerBufferSuffixSets(M), unmapped = 0;
    if (x86Source) changed += x86_effects::lowerFrameAddresses(M);
    if (x86Source) changed += runtime_constants::lower(M);
    if (x86Source)
      for (Function &function : M)
        if (!function.isDeclaration())
          changed += asm_lifter::liftUserWindows(function,
              machineFeatures?&*machineFeatures:nullptr);
    // Native definitions retain their original IRQ instructions. Replacing
    // a whole IRQ region with a synthetic save/restore KOperation changes
    // the source call path and names a composite operation, not one opcode.
    // Keep the standalone proof-recipe lowering for its explicit IR inputs.
    bool nativeDefinitions = llvm::any_of(M, [](const Function &function) {
      return function.hasFnAttribute(ebpfos::NativeSection);
    });
    if (x86Source && !nativeDefinitions)
      for (Function &function : M)
        if (!function.isDeclaration())
          changed += asm_irq_exports::liftEffectLeaf(function,
              matchPushfPopKoperation, irqOpcode);
    if (x86Source && !nativeDefinitions)
      for (Function &function : M)
        if (!function.isDeclaration())
          changed += liftLocalIrqRegions(function, pushf64BtfId);
    unsigned invlpgBtfId = koperation_data::descriptorId(M, "invlpg");
    unsigned rdseed64BtfId = koperation_data::descriptorId(M, "rdseed64");
    unsigned cpuidBtfId = koperation_data::descriptorId(M, "cpuid");
    unsigned timestampBtfIds[2] = {};
    for (unsigned i = 0; i < 2; ++i) {
      timestampBtfIds[i] = koperation_data::descriptorId(M, i ? "rdtscp" : "rdtsc");
    }
    unsigned readCrBtfIds[5] = {};
    for (unsigned number : {0, 2, 3, 4}) {
      readCrBtfIds[number] = koperation_data::descriptorId(M,
          "read_cr" + std::to_string(number));
    }
    unsigned reloadCr3BtfId = koperation_data::descriptorId(M, "reload_cr3");
    unsigned pauseBtfId = koperation_data::descriptorId(M, "compiler_barrier");
    SmallVector<Instruction *> deadRegisterOps;
    std::set<Instruction *> pendingReloadWrites;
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
          if (pendingReloadWrites.erase(&I)) {
            I.eraseFromParent();
            continue;
          }
          auto *call = dyn_cast<CallBase>(&I);
          if (!call) continue;
          if (x86Source && lowerKoperationIntrinsic(call)) {
            ++changed; continue;
          }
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
          // Compiler-emitted BPF proof calls already have an instruction ABI.
          // Do not feed the new helper's calls back to the x86 source lifter.
          if (ebpfos::koperationFunction(*call) || ebpfos::protectedCallTarget(*call)) continue;
          if (x86Source && liftPushfPopKoperation(call, assembly, pushf64BtfId)) {
            ++changed; continue;
          }
          if (x86Source && liftInvlpgKoperation(call, assembly, invlpgBtfId)) {
            ++changed; continue;
          }
          if (x86Source && liftReloadCr3Koperation(call, assembly, reloadCr3BtfId,
                                                  pendingReloadWrites)) {
            ++changed; continue;
          }
          if (x86Source && liftCombinedReloadCr3Koperation(call, assembly, reloadCr3BtfId)) {
            ++changed; continue;
          }
          if (x86Source && liftReadCrKoperation(call, assembly, readCrBtfIds)) {
            ++changed; continue;
          }
          if (x86Source && liftRdseed64Koperation(call, assembly, rdseed64BtfId)) {
            ++changed; continue;
          }
          if (x86Source && liftCpuidKoperation(call, assembly, cpuidBtfId)) {
            ++changed; continue;
          }
          if (x86Source && liftTimestampKoperation(call, assembly, timestampBtfIds)) {
            ++changed; continue;
          }
          std::string mcFailure;
          asm_lifter::InstructionRefusal mcRefusal;
          call->setMetadata("ebpfos.asm.mc-refusal",nullptr);
          if (asm_lifter::liftFaultLoad(call, assembly) ||
              asm_lifter::liftNarrowLockedBits(call, assembly) ||
              asm_lifter::liftLockedMemoryBitUpdate(call, assembly) ||
              asm_lifter::liftMemoryBitUpdate(call, assembly, &privateBitAccesses) ||
              asm_lifter::liftLocalMemoryBitUpdate(call, assembly) ||
              (x86Source && pauseBtfId && asm_lifter::liftPause(call, assembly,
                  [&](IRBuilder<> &builder) {
                    emitKoperation(builder, pauseBtfId,
                        (uint64_t(pauseBtfId) << 8) | 2, {}, 64);
                  })) ||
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
    // Preserve signed i32 constants for the shared backend's reciprocal
    // expansion. Keep the magnitude fallback for other widths and variable
    // divisors, including targets without signed hardware division. MinSize
    // can retain hardware DIV despite the cost policy, so keep its fallback.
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
          if (type->getBitWidth() == 32 && !F.hasMinSize())
            if (auto *divisor = dyn_cast<ConstantInt>(operation->getOperand(1));
                divisor && !divisor->isZero())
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
                if (name == "p-x86-koperation-data") {
                  MPM.addPass(EmitKoperationData()); return true;
                }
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
