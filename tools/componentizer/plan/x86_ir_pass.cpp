// SPDX-License-Identifier: GPL-2.0-only
// Inventory target-dependent calls in normal x86 Kbuild IR.
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Intrinsics.h"
#include "llvm/IR/Metadata.h"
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
#include "asm_string_store.h"
#include "asm_stack_call.h"
#include "koperation_data.h"
#include "koperation_result.h"
#include <cstdlib>
#include <cstdio>
#include <fstream>
#include <map>
#include <memory>
#include <set>
#include <string>

using namespace llvm;

namespace source_caller {
using namespace llvm;

static unsigned lower(Module &module) {
  const char *name = std::getenv("EBPFOS_ROUTE_SYMBOL");
  Function *source = name ? module.getFunction(name) : nullptr;
  if (!source || source->isDeclaration() ||
      source->hasFnAttribute("ebpfos.source-caller")) return 0;
  // Only the selected native entry has the corresponding invocation scope.
  // A returnaddress in a separately called helper names a different caller.
  bool entry = false;
  for (User *user : source->users()) {
    auto *call = dyn_cast<CallInst>(user);
    MDNode *record = call ? call->getFunction()->getMetadata("ebpfos.route.entry") : nullptr;
    // Publishing can fold the ABI forwarder into the checked native-context
    // entry. That entry still owns this source's original caller scope.
    if (!record && call)
      record = call->getFunction()->getMetadata("ebpfos.route.context.entry");
    auto *root = record && record->getNumOperands() >= 3 ?
        dyn_cast<MDString>(record->getOperand(2)) : nullptr;
    if (!root || root->getString() != source->getName() ||
        call->getCalledFunction() != source) return 0;
    entry = true;
  }
  if (!entry) return 0;
  SmallVector<IntrinsicInst *> sites;
  for (Instruction &inst : instructions(*source))
    if (auto *call = dyn_cast<IntrinsicInst>(&inst))
      if (call->getIntrinsicID() == Intrinsic::returnaddress)
        if (auto *depth = dyn_cast<ConstantInt>(call->getArgOperand(0));
            depth && depth->isZero()) sites.push_back(call);
  if (sites.empty()) return 0;

  LLVMContext &context = module.getContext();
  auto *pointer = PointerType::getUnqual(context);
  auto *word = Type::getInt64Ty(context);
  auto *integer = Type::getInt32Ty(context);
  auto query = module.getOrInsertFunction("bpf_ebpfos_component_caller",
      FunctionType::get(integer, {pointer, integer, pointer}, false));
  auto *service = cast<Function>(query.getCallee());
  service->setSection(".ksyms");
  if (!service->getSubprogram()) {
    DIBuilder debug(module, true);
    auto *units = module.getNamedMetadata("llvm.dbg.cu");
    auto *unit = units && units->getNumOperands() ?
        dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
    auto *file = unit ? unit->getFile() : debug.createFile("source_caller.c", ".");
    auto *u64 = debug.createBasicType("unsigned long long", 64, dwarf::DW_ATE_unsigned);
    auto *u32 = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
    auto *i32 = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
    auto *aux = debug.createStructType(file, "bpf_prog_aux", file, 0, 0, 0,
        DINode::FlagZero, nullptr, debug.getOrCreateArray({}));
    service->setSubprogram(debug.createFunction(file, service->getName(),
        service->getName(), file, 0, debug.createSubroutineType(
            debug.getOrCreateTypeArray({i32, debug.createPointerType(u64, 64),
                u32, debug.createPointerType(aux, 64)})), 0,
        DINode::FlagPrototyped, DISubprogram::SPFlagZero));
    debug.finalize();
  }
  BasicBlock *body = &source->getEntryBlock();
  BasicBlock *begin = BasicBlock::Create(context, "caller.entry", source, body);
  BasicBlock *missing = BasicBlock::Create(context, "caller.missing", source);
  IRBuilder<> builder(begin);
  builder.SetCurrentDebugLocation(sites.front()->getDebugLoc());
  auto *storage = builder.CreateAlloca(word, nullptr, "source.caller");
  builder.CreateStore(builder.getInt64(0), storage);
  Value *valid = builder.CreateCall(query, {storage, builder.getInt32(8),
      ConstantPointerNull::get(pointer)});
  Value *bits = builder.CreateLoad(word, storage);
  Value *address = builder.CreateIntToPtr(bits, pointer);
  builder.CreateCondBr(builder.CreateICmpNE(valid, builder.getInt32(0)), body, missing);
  builder.SetInsertPoint(missing);
  if (source->getReturnType()->isVoidTy()) builder.CreateRetVoid();
  else builder.CreateRet(Constant::getNullValue(source->getReturnType()));
  for (auto *site : sites) {
    // Keep address observations scalar. An inttoptr/ptrtoint round trip
    // otherwise looks like a live borrowed pointer to the checkpoint pass.
    for (User *user : make_early_inc_range(site->users()))
      if (auto *cast = dyn_cast<PtrToIntInst>(user)) {
        IRBuilder<> at(cast);
        cast->replaceAllUsesWith(at.CreateZExtOrTrunc(bits, cast->getType()));
        cast->eraseFromParent();
      }
    site->replaceAllUsesWith(address);
    site->eraseFromParent();
  }
  // Static composition must not call this body under another root's caller
  // scope. Reuse the entry-only contract already consumed by the linker.
  auto *boundary = MDNode::get(context, {
      ConstantAsMetadata::get(ConstantInt::get(integer, 1)),
      MDString::get(context, source->getName())});
  source->setLinkage(GlobalValue::InternalLinkage);
  source->removeFnAttr(Attribute::NoInline);
  source->addFnAttr(Attribute::AlwaysInline);
  source->setMetadata("ebpfos.component.implementation", boundary);
  for (User *user : source->users())
    cast<CallInst>(user)->getFunction()->setMetadata("ebpfos.component.entry-only", boundary);
  SmallVector<Function *> callers{source};
  SmallPtrSet<Function *, 8> visited;
  while (!callers.empty()) {
    Function *function = callers.pop_back_val();
    if (!visited.insert(function).second) continue;
    for (auto attribute : {Attribute::Memory, Attribute::NoSync, Attribute::NoReturn,
                           Attribute::MustProgress, Attribute::WillReturn})
      function->removeFnAttr(attribute);
    for (User *user : function->users())
      if (auto *call = dyn_cast<CallBase>(user)) {
        for (auto attribute : {Attribute::Memory, Attribute::NoSync, Attribute::NoReturn,
                               Attribute::MustProgress, Attribute::WillReturn})
          call->removeFnAttr(attribute);
        callers.push_back(call->getFunction());
      }
  }
  source->addFnAttr("ebpfos.source-caller");
  errs() << "P_SOURCE_CALLER\t" << source->getName() << '\t' << sites.size() << '\n';
  return sites.size();
}
} // namespace source_caller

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

static void describeIoPortEffect(Module &M, FunctionCallee callee, bool read) {
  Function *effect = dyn_cast<Function>(callee.getCallee());
  if (!effect || effect->getSubprogram()) return;
  effect->setSection(".ksyms");
  NamedMDNode *units = M.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("port effect requires BTF debug metadata");

  DIBuilder debug(M, true);
  DIFile *file = unit->getFile();
  DIType *byte = debug.createBasicType("unsigned char", 8, dwarf::DW_ATE_unsigned_char);
  DIType *port = debug.createBasicType("unsigned short", 16, dwarf::DW_ATE_unsigned);
  SmallVector<Metadata *> types = read ? SmallVector<Metadata *>{byte, port} :
      SmallVector<Metadata *>{nullptr, byte, port};
  auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray(types));
  auto *subprogram = debug.createFunction(
      file, effect->getName(), effect->getName(), file, 0, type, 0,
      DINode::FlagPrototyped, DISubprogram::SPFlagOptimized);
  effect->setSubprogram(subprogram);
  debug.finalize();
}

static void describeVoidEffect(Module &M, FunctionCallee callee, bool noReturn) {
  Function *effect = dyn_cast<Function>(callee.getCallee());
  if (!effect || effect->getSubprogram()) return;
  effect->setSection(".ksyms");
  if (noReturn) effect->addFnAttr(Attribute::NoReturn);
  NamedMDNode *units = M.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("void effect requires BTF debug metadata");
  DIBuilder debug(M, true);
  DIFile *file = unit->getFile();
  auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr}));
  auto *subprogram = debug.createFunction(
      file, effect->getName(), effect->getName(), file, 0, type, 0,
      DINode::FlagPrototyped, DISubprogram::SPFlagOptimized);
  effect->setSubprogram(subprogram);
  debug.finalize();
}

static void describeTimeEffect(Module &M, FunctionCallee callee) {
  Function *effect = dyn_cast<Function>(callee.getCallee());
  if (!effect || effect->getSubprogram()) return;
  effect->setSection(".ksyms");
  NamedMDNode *units = M.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("time effect requires BTF debug metadata");
  DIBuilder debug(M, true);
  DIFile *file = unit->getFile();
  DIType *ptr = debug.createPointerType(nullptr, 64);
  DIType *word = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  auto *type = debug.createSubroutineType(
      debug.getOrCreateTypeArray({nullptr, ptr, word, word}));
  effect->setSubprogram(debug.createFunction(
      file, effect->getName(), effect->getName(), file, 0, type, 0,
      DINode::FlagPrototyped, DISubprogram::SPFlagOptimized));
  debug.finalize();
}

static void describePkruEffect(Module &M, FunctionCallee callee) {
  Function *effect = dyn_cast<Function>(callee.getCallee());
  if (!effect || effect->getSubprogram()) return;
  effect->setSection(".ksyms");
  NamedMDNode *units = M.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("PKRU effect requires BTF debug metadata");
  DIBuilder debug(M, true);
  DIFile *file = unit->getFile();
  DIType *value = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray({value}));
  effect->setSubprogram(debug.createFunction(
      file, effect->getName(), effect->getName(), file, 0, type, 0,
      DINode::FlagPrototyped, DISubprogram::SPFlagOptimized));
  debug.finalize();
}

static void describeAtomic8Effect(Module &M, FunctionCallee callee,
                                  bool returnsSign = false) {
  Function *effect = dyn_cast<Function>(callee.getCallee());
  if (!effect || effect->getSubprogram()) return;
  effect->setSection(".ksyms");
  NamedMDNode *units = M.getNamedMetadata("llvm.dbg.cu");
  auto *unit = units && units->getNumOperands() ?
      dyn_cast<DICompileUnit>(units->getOperand(0)) : nullptr;
  if (!unit) report_fatal_error("byte atomic effect requires BTF debug metadata");
  DIBuilder debug(M, true);
  DIFile *file = unit->getFile();
  DIType *ptr = debug.createPointerType(nullptr, 64);
  DIType *size = debug.createBasicType("unsigned int", 32, dwarf::DW_ATE_unsigned);
  DIType *byte = debug.createBasicType("unsigned char", 8, dwarf::DW_ATE_unsigned_char);
  auto *type = debug.createSubroutineType(
      debug.getOrCreateTypeArray({returnsSign ? byte : nullptr, ptr, size, byte}));
  effect->setSubprogram(debug.createFunction(
      file, effect->getName(), effect->getName(), file, 0, type, 0,
      DINode::FlagPrototyped, DISubprogram::SPFlagOptimized));
  debug.finalize();
}

static bool matchPushfPopKoperation(CallBase *call, InlineAsm *assembly);
static bool matchInvlpgKoperation(CallBase *call, InlineAsm *assembly);
static bool matchRdseed64Koperation(CallBase *call, InlineAsm *assembly);
static bool matchCpuidKoperation(CallBase *call, InlineAsm *assembly);
static const koperation_data::OpcodeRecipe *matchTimestampKoperation(
    CallBase *call, InlineAsm *assembly);
static int matchReadCrKoperation(CallBase *call, InlineAsm *assembly);
static CallBase *matchReloadCr3Koperation(CallBase *read, InlineAsm *assembly);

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
    unsigned pushf64BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_PUSHF64_BTF_ID"))
      pushf64BtfId = std::strtoul(id, nullptr, 10);
    unsigned invlpgBtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_INVLPG_BTF_ID"))
      invlpgBtfId = std::strtoul(id, nullptr, 10);
    unsigned rdseed64BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_RDSEED64_BTF_ID"))
      rdseed64BtfId = std::strtoul(id, nullptr, 10);
    unsigned cpuidBtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_CPUID_BTF_ID"))
      cpuidBtfId = std::strtoul(id, nullptr, 10);
    unsigned timestampBtfIds[2] = {};
    for (unsigned i = 0; i < 2; ++i) {
      const char *key = i ? "P_X86_KOP_RDTSCP_BTF_ID" : "P_X86_KOP_RDTSC_BTF_ID";
      if (const char *id = std::getenv(key))
        timestampBtfIds[i] = std::strtoul(id, nullptr, 10);
    }
    unsigned readCrBtfIds[5] = {};
    for (unsigned number : {0, 2, 3, 4}) {
      std::string name = "P_X86_KOP_READ_CR" + std::to_string(number) + "_BTF_ID";
      if (const char *id = std::getenv(name.c_str()))
        readCrBtfIds[number] = std::strtoul(id, nullptr, 10);
    }
    unsigned reloadCr3BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_RELOAD_CR3_BTF_ID"))
      reloadCr3BtfId = std::strtoul(id, nullptr, 10);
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
            if (reloadCr3BtfId) {
              auto *prior = dyn_cast_or_null<CallBase>(
                  call->getPrevNonDebugInstruction());
              if (prior)
                if (auto *priorAsm = dyn_cast<InlineAsm>(prior->getCalledOperand()))
                  reloadWrite = matchReloadCr3Koperation(prior, priorAsm) == call;
            }
            if (ready && ((timestamp && timestampBtfIds[timestamp->id == "RDTSCP"]) ||
                          reloadRead || reloadWrite ||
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

std::string formKey(StringRef kind, StringRef form, StringRef constraints,
                    StringRef signature, StringRef sideEffect, StringRef callKind) {
  return (kind + "\t" + form + "\t" + constraints + "\t" + signature + "\t" +
          sideEffect + "\t" + callKind).str();
}

bool stackRegister(CallInst *call) {
  if (!call || !call->getCalledFunction() || call->arg_empty()) return false;
  StringRef name = call->getCalledFunction()->getName();
  if (!name.starts_with("llvm.read_register") &&
      !name.starts_with("llvm.write_register")) return false;
  auto *metadata = dyn_cast<MetadataAsValue>(call->getArgOperand(0));
  auto *node = metadata ? dyn_cast<MDNode>(metadata->getMetadata()) : nullptr;
  auto *label = node && node->getNumOperands() == 1 ?
                dyn_cast<MDString>(node->getOperand(0)) : nullptr;
  return label && label->getString() == "rsp";
}

// Linux exposes current's numeric address through the ordinary scalar helper.
// Retain the typed value for pointer uses, including ordinary pointer offsets.
// Bit operations and numeric hashes need the scalar address. ptrtoint alone
// does not change the verifier's pointer type.
static Value *lowerCurrentTaskAddressUses(CallBase *source, IRBuilder<> &builder) {
  if (!source->getType()->isIntegerTy(64)) return nullptr;
  SmallVector<Use *> uses;
  for (Use &use : source->uses())
    if (auto *operation = dyn_cast<BinaryOperator>(use.getUser()))
      if (operation->getType()->isIntegerTy(64))
        switch (operation->getOpcode()) {
        case Instruction::And: case Instruction::Or: case Instruction::Xor:
        case Instruction::Shl: case Instruction::LShr: case Instruction::AShr:
        case Instruction::Mul: case Instruction::UDiv: case Instruction::SDiv:
        case Instruction::URem: case Instruction::SRem:
          uses.push_back(&use); break;
        default: break;
        }
  if (uses.empty()) return nullptr;
  FunctionType *type = FunctionType::get(builder.getInt64Ty(), false);
  Value *helper = ConstantExpr::getIntToPtr(builder.getInt64(35), builder.getPtrTy());
  Value *address = builder.CreateCall(type, helper, {}, "current.address");
  for (Use *use : uses) use->set(address);
  return address;
}

static Value *emitKoperation(IRBuilder<> &builder, unsigned btfId, uint64_t payload,
                             ArrayRef<Value *> arguments, unsigned bits) {
  unsigned char bytes[] = {
      0xb7, static_cast<unsigned char>(0x30 | (payload & 15)),
      static_cast<unsigned char>((payload >> 4) & 255),
      static_cast<unsigned char>((payload >> 12) & 255),
      static_cast<unsigned char>((payload >> 20) & 255),
      static_cast<unsigned char>((payload >> 28) & 255),
      static_cast<unsigned char>((payload >> 36) & 255),
      static_cast<unsigned char>((payload >> 44) & 255),
      0x85, 0x40, 0, 0,
      static_cast<unsigned char>(btfId & 255),
      static_cast<unsigned char>((btfId >> 8) & 255),
      static_cast<unsigned char>((btfId >> 16) & 255),
      static_cast<unsigned char>((btfId >> 24) & 255),
  };
  std::string body;
  char byte[16];
  for (unsigned i = 0; i < sizeof(bytes); ++i) {
    std::snprintf(byte, sizeof(byte), "%s0x%02x", i % 8 ? "," : ".byte ", bytes[i]);
    body += byte;
    if (i == 7) body += "\n";
  }
  if (!arguments.empty()) {
    body += "\n# $1";
    if (arguments.size() >= 2) body += " $2";
    if (arguments.size() == 3) body += " $3";
  }
  SmallVector<Type *> types;
  for (Value *argument : arguments) types.push_back(argument->getType());
  Type *result = builder.getIntNTy(bits);
  SmallVector<Type *> outputs{result};
  outputs.append(types.begin(), types.end());
  Type *returnType = arguments.empty() ? result :
      StructType::get(builder.getContext(), outputs);
  FunctionType *type = FunctionType::get(returnType, types, false);
  // A BPF call overwrites r1-r5, including its input registers. Tied outputs
  // make LLVM spill values live across the call; plain input constraints do not.
  std::string constraints = "={r0}";
  for (unsigned i = 1; i <= arguments.size(); ++i)
    constraints += ",={r" + std::to_string(i) + "}";
  for (unsigned i = 1; i <= arguments.size(); ++i)
    constraints += "," + std::to_string(i);
  for (unsigned i = arguments.size() + 1; i <= 5; ++i)
    constraints += ",~{r" + std::to_string(i) + "}";
  constraints += ",~{memory}";
  InlineAsm *operation = InlineAsm::get(type, body, constraints, true);
  CallInst *call = builder.CreateCall(operation, arguments);
  ebpfos::describeKoperation(*call, btfId);
  return arguments.empty() ? call : builder.CreateExtractValue(call, 0);
}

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
static bool matchPushfPopKoperation(CallBase *call, InlineAsm *assembly) {
  if (!isa<CallInst>(call) || !assembly->hasSideEffects() ||
      !call->getType()->isIntegerTy(64) || call->arg_size() != 0)
    return false;
  auto constraints = assembly->ParseConstraints();
  bool output = false;
  for (const auto &constraint : constraints) {
    if (constraint.Type == InlineAsm::isClobber) {
      if (constraint.Codes.size() != 1 ||
          (constraint.Codes.front() != "{memory}" &&
           constraint.Codes.front() != "{dirflag}" &&
           constraint.Codes.front() != "{fpsr}" &&
           constraint.Codes.front() != "{flags}"))
        return false;
    } else if (constraint.Type == InlineAsm::isOutput && !output &&
               !constraint.isIndirect && !constraint.isMultipleAlternative &&
               constraint.Codes.size() == 1 &&
               (constraint.Codes.front() == "r" ||
                constraint.Codes.front() == "q" ||
                constraint.Codes.front() == "er")) {
      output = true;
    } else {
      return false;
    }
  }
  if (!output) return false;
  asm_lifter::BoundOperand bound{"%r11", "R11", nullptr};
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), {bound}, expanded))
    return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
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
  if (!asm_lifter::parse(expanded, instructions, registers, opcodes, inspect) ||
      instructions.size() != 2 ||
      !recipe || StringRef(recipe->id) != "PUSHF64" ||
      opcodes->getName(instructions[1].getOpcode()) != "POP64r" ||
      instructions[0].getFlags() || instructions[0].getNumOperands() != 0 ||
      instructions[1].getFlags() || instructions[1].getNumOperands() != 1 ||
      !instructions[1].getOperand(0).isReg() ||
      StringRef(registers->getName(instructions[1].getOperand(0).getReg())) !=
          "R11")
    return false;
  return true;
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
  if (!assembly || !assembly->hasSideEffects() || !call->arg_empty() ||
      !call->getType()->isVoidTy()) return false;
  for (const auto &constraint : assembly->ParseConstraints()) {
    if (constraint.Type != InlineAsm::isClobber || constraint.Codes.size() != 1)
      return false;
    StringRef code = constraint.Codes.front();
    if (code != "{memory}" && code != "{dirflag}" && code != "{fpsr}" &&
        code != "{flags}" && code != "{cc}") return false;
  }
  std::string expanded;
  if (!asm_lifter::expand(assembly->getAsmString(), {}, expanded)) return false;
  SmallVector<MCInst> instructions;
  std::unique_ptr<MCRegisterInfo> registers;
  std::unique_ptr<MCInstrInfo> opcodes;
  return asm_lifter::parse(expanded, instructions, registers, opcodes, {}, true) &&
         instructions.size() == 1 && !instructions[0].getFlags() &&
         !instructions[0].getNumOperands() &&
         opcodes->getName(instructions[0].getOpcode()) == opcode;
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
    // Flags may feed several exit guards, but may not escape or be observed
    // except for the original IF restore test. Keep native calls using flags.
    for (User *user : flags->users()) {
      auto *mask = dyn_cast<BinaryOperator>(user);
      if (!mask || mask->getOpcode() != Instruction::And || mask->use_empty()) {
        valid = false; break;
      }
      Value *other = mask->getOperand(mask->getOperand(0) == flags ? 1 : 0);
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
    declaration->setSection(".ksyms");
    if (!declaration->getSubprogram())
      declaration->setSubprogram(debug.createFunction(file, declaration->getName(),
          declaration->getName(), file, 0, prototype, 0, DINode::FlagPrototyped,
          DISubprogram::SPFlagZero));
  }
  debug.finalize();
  for (Region region : regions) {
    IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
    auto *slot = entry.CreateAlloca(entry.getInt64Ty(), nullptr, "irq.flags");
    IRBuilder<> begin(region.disable);
    begin.SetCurrentDebugLocation(region.disable->getDebugLoc());
    begin.CreateCall(save, {slot});
    bool retainIf = false;
    SmallVector<WeakTrackingVH> dead;
    for (User *user : region.flags->users()) dead.push_back(user);
    for (Restore restore : region.restores) {
      if (restore.fold) {
        IRBuilder<> end(restore.guard);
        end.SetCurrentDebugLocation(restore.guard->getDebugLoc());
        end.CreateCall(module.getFunction("bpf_local_irq_restore"), {slot});
        end.CreateBr(restore.join);
        restore.guard->eraseFromParent();
      } else {
        retainIf = true;
        IRBuilder<> at(restore.sti);
        at.SetCurrentDebugLocation(restore.sti->getDebugLoc());
        at.CreateCall(module.getFunction("bpf_local_irq_restore"), {slot});
        restore.sti->eraseFromParent();
        // The bypass saved IF=0, but still owns a token that must be consumed.
        BasicBlock *bypass = SplitEdge(restore.guard->getParent(), restore.join);
        IRBuilder<> end(bypass->getTerminator());
        end.CreateCall(module.getFunction("bpf_local_irq_restore"), {slot});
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
      else if (code != "{dirflag}" && code != "{fpsr}" &&
               code != "{flags}" && code != "{memory}")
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
    const char *path = std::getenv("P_X86_TABLE");
    if (!path) report_fatal_error("P_X86_TABLE is required");
    auto buffer = MemoryBuffer::getFile(path);
    if (!buffer) report_fatal_error(Twine("cannot read table ") + path);
    std::map<std::string, std::string> rules;
    SmallVector<StringRef> lines;
    buffer.get()->getBuffer().split(lines, '\n');
    for (StringRef line : lines) {
      if (line.empty() || line.starts_with("id\t")) continue;
      SmallVector<StringRef> cells;
      line.split(cells, '\t');
      if (cells.size() != 12) report_fatal_error("malformed x86 asm table row");
      rules[formKey(cells[1], cells[3], cells[4], cells[5], cells[6], cells[7])] =
          cells[11].str();
    }
    SmallVector<StringRef> moduleLines;
    StringRef(M.getModuleInlineAsm()).split(moduleLines, '\n');
    bool metadataOnly = true;
    for (StringRef line : moduleLines)
      if (!line.empty() && rules[formKey("module_asm", encodeBase64(line), "", "",
                                         "1", "module")] != "module_export_metadata")
        metadataOnly = false;
    if (metadataOnly) M.setModuleInlineAsm("");
    const DataLayout before = M.getDataLayout();
    DataLayout bpf("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
    for (StructType *type : M.getIdentifiedStructTypes()) {
      if (type->isOpaque() || !type->isSized()) continue;
      const StructLayout *old = before.getStructLayout(type);
      const StructLayout *next = bpf.getStructLayout(type);
      if (old->getSizeInBytes() != next->getSizeInBytes()) {
        report_fatal_error(Twine("layout mismatch ") + type->getName());
      }
      for (unsigned i = 0; i < type->getNumElements(); ++i)
        if (old->getElementOffset(i) != next->getElementOffset(i)) {
          report_fatal_error(Twine("layout mismatch ") + type->getName() + " field " + Twine(i));
        }
    }
    const bool x86Source = Triple(M.getTargetTriple()).getArch() == Triple::x86_64;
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
    unsigned pushf64BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_PUSHF64_BTF_ID"))
      pushf64BtfId = std::strtoul(id, nullptr, 10);
    unsigned changed = source_caller::lower(M), unmapped = 0;
    if (x86Source)
      for (Function &function : M)
        if (!function.isDeclaration())
          changed += liftLocalIrqRegions(function, pushf64BtfId);
    unsigned kopBtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_XADD64_BTF_ID"))
      kopBtfId = std::strtoul(id, nullptr, 10);
    unsigned atomic64BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_ATOMIC64_BTF_ID"))
      atomic64BtfId = std::strtoul(id, nullptr, 10);
    unsigned atomic32BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_ATOMIC32_BTF_ID"))
      atomic32BtfId = std::strtoul(id, nullptr, 10);
    unsigned barrierBtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_COMPILER_BARRIER_BTF_ID"))
      barrierBtfId = std::strtoul(id, nullptr, 10);
    unsigned load32BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_LOAD32_BTF_ID"))
      load32BtfId = std::strtoul(id, nullptr, 10);
    unsigned currentTaskBtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_CURRENT_TASK_BTF_ID"))
      currentTaskBtfId = std::strtoul(id, nullptr, 10);
    unsigned invlpgBtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_INVLPG_BTF_ID"))
      invlpgBtfId = std::strtoul(id, nullptr, 10);
    unsigned rdseed64BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_RDSEED64_BTF_ID"))
      rdseed64BtfId = std::strtoul(id, nullptr, 10);
    unsigned cpuidBtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_CPUID_BTF_ID"))
      cpuidBtfId = std::strtoul(id, nullptr, 10);
    unsigned timestampBtfIds[2] = {};
    for (unsigned i = 0; i < 2; ++i) {
      const char *key = i ? "P_X86_KOP_RDTSCP_BTF_ID" : "P_X86_KOP_RDTSC_BTF_ID";
      if (const char *id = std::getenv(key))
        timestampBtfIds[i] = std::strtoul(id, nullptr, 10);
    }
    unsigned readCrBtfIds[5] = {};
    for (unsigned number : {0, 2, 3, 4}) {
      std::string name = "P_X86_KOP_READ_CR" + std::to_string(number) + "_BTF_ID";
      if (const char *id = std::getenv(name.c_str()))
        readCrBtfIds[number] = std::strtoul(id, nullptr, 10);
    }
    unsigned reloadCr3BtfId = 0;
    if (const char *id = std::getenv("P_X86_KOP_RELOAD_CR3_BTF_ID"))
      reloadCr3BtfId = std::strtoul(id, nullptr, 10);
    SmallVector<Instruction *> deadRegisterOps;
    std::set<Instruction *> pendingReloadWrites;
    // String stores split blocks. Snapshot source calls before changing the
    // CFG; the following per-block instruction traversal must not cross a
    // moved block's end iterator.
    SmallVector<CallInst *> stringStores;
    for (Function &F : M)
      for (Instruction &I : instructions(F))
        if (auto *call = dyn_cast<CallInst>(&I))
          if (isa<InlineAsm>(call->getCalledOperand())) stringStores.push_back(call);
    for (CallInst *call : stringStores)
      if (asm_lifter::liftStackCall(call) ||
          asm_lifter::liftStringStore(call,
              cast<InlineAsm>(call->getCalledOperand()))) ++changed;
    for (Function &F : M)
      for (BasicBlock &B : F)
        for (Instruction &I : make_early_inc_range(B)) {
          if (pendingReloadWrites.erase(&I)) {
            I.eraseFromParent();
            continue;
          }
          auto *call = dyn_cast<CallBase>(&I);
          if (!call) continue;
          if (x86Source && lowerKoperationIntrinsic(call)) {
            ++changed; continue;
          }
          // The probe entry must still invoke the selected source body.
          if (auto *callee = call->getCalledFunction();
              callee && call->getFunction()->getName() != "f_probe_entry" &&
              isa<CallInst>(call) && call->arg_size() == 1 &&
              call->getType()->isVoidTy() &&
              call->getArgOperand(0)->getType()->isPointerTy()) {
            unsigned mode = 3;
            if (callee->getName() == "ktime_get_real_ts64") mode = 0;
            else if (callee->getName() == "ktime_get_real_ts64_mg") mode = 1;
            else if (callee->getName() == "ktime_get_coarse_real_ts64_mg") mode = 2;
            if (mode != 3) {
              IRBuilder<> builder(call);
              builder.SetCurrentDebugLocation(call->getDebugLoc());
              FunctionCallee effect = M.getOrInsertFunction(
                  "bpf_ebpfos_effect_time_real_ts64",
                  FunctionType::get(builder.getVoidTy(),
                      {builder.getPtrTy(), builder.getInt32Ty(),
                       builder.getInt32Ty()}, false));
              describeTimeEffect(M, effect);
              builder.CreateCall(effect,
                  {call->getArgOperand(0), builder.getInt32(16),
                   builder.getInt32(mode)});
              call->eraseFromParent(); ++changed; continue;
            }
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
          if (asm_lifter::lift(call, assembly)) { ++changed; continue; }
          std::string signature;
          raw_string_ostream sig(signature);
          call->getFunctionType()->print(sig);
          StringRef originalAsm = assembly->getAsmString();
          if (MDNode *record = call->getMetadata("u.original.asm"))
            if (record->getNumOperands() == 1)
              if (auto *saved = dyn_cast<MDString>(record->getOperand(0)))
                originalAsm = saved->getString();
          std::string key = formKey("asm", encodeBase64(originalAsm),
                                    encodeBase64(assembly->getConstraintString()),
                                    encodeBase64(sig.str()),
                                    assembly->hasSideEffects() ? "1" : "0",
                                    isa<CallBrInst>(call) ? "callbr" : "call");
          StringRef rule = rules[key];
          IRBuilder<> builder(call);
          Value *replacement = nullptr;
          if (rule == "ir_nofault_scalar_load" && isa<CallBrInst>(call) &&
              call->arg_size() == 1 && call->getArgOperand(0)->getType()->isPointerTy() &&
              call->getType()->isIntegerTy() &&
              (call->getType()->getIntegerBitWidth() == 8 ||
               call->getType()->getIntegerBitWidth() == 16 ||
               call->getType()->getIntegerBitWidth() == 32 ||
               call->getType()->getIntegerBitWidth() == 64)) {
            auto *branch = cast<CallBrInst>(call);
            if (branch->getNumIndirectDests() == 1) {
              IRBuilder<> slots(&*F.getEntryBlock().getFirstInsertionPt());
              Value *slot = slots.CreateAlloca(call->getType());
              builder.CreateStore(Constant::getNullValue(call->getType()), slot);
              FunctionType *helper = FunctionType::get(builder.getInt64Ty(),
                  {builder.getPtrTy(), builder.getInt32Ty(), builder.getPtrTy()}, false);
              Value *number = ConstantExpr::getIntToPtr(
                  builder.getInt64(113), builder.getPtrTy());
              Value *error = builder.CreateCall(helper, number,
                  {slot, builder.getInt32(call->getType()->getIntegerBitWidth() / 8),
                   call->getArgOperand(0)});
              call->replaceAllUsesWith(builder.CreateLoad(call->getType(), slot));
              builder.CreateCondBr(builder.CreateICmpNE(error, builder.getInt64(0)),
                                   branch->getIndirectDest(0), branch->getDefaultDest());
              branch->eraseFromParent(); ++changed; continue;
            }
          }
          if (rule == "effect_fpu_wait" && isa<CallInst>(call) &&
              call->getType()->isVoidTy() && call->arg_empty()) {
            FunctionCallee effect = M.getOrInsertFunction(
                "bpf_ebpfos_effect_fpu_wait",
                FunctionType::get(builder.getVoidTy(), false));
            describeVoidEffect(M, effect, false);
            builder.CreateCall(effect);
            call->eraseFromParent(); ++changed; continue;
          }
          if (rule == "ir_prefetch_hint" && isa<CallInst>(call) &&
              call->getType()->isVoidTy() && call->arg_size() == 2 &&
              call->getArgOperand(0)->getType()->isIntegerTy(32) &&
              call->getArgOperand(1)->getType()->isPointerTy()) {
            call->eraseFromParent(); ++changed; continue;
          }
          if (rule == "ir_zeropad_load64" && isa<CallInst>(call) &&
              call->getType()->isIntegerTy(64) && call->arg_size() == 1 &&
              call->getArgOperand(0)->getType()->isPointerTy()) {
            // Read bytes separately: a page-crossing fault leaves the bytes
            // before the boundary intact and zeroes the unavailable suffix.
            IRBuilder<> slots(&*F.getEntryBlock().getFirstInsertionPt());
            Value *byteSlot = slots.CreateAlloca(builder.getInt8Ty());
            FunctionType *helper = FunctionType::get(builder.getInt64Ty(),
                {builder.getPtrTy(), builder.getInt32Ty(), builder.getPtrTy()}, false);
            Value *number = ConstantExpr::getIntToPtr(
                builder.getInt64(113), builder.getPtrTy());
            Value *word = builder.getInt64(0);
            for (unsigned offset = 0; offset < 8; ++offset) {
              builder.CreateStore(builder.getInt8(0), byteSlot);
              Value *source = builder.CreateConstGEP1_64(
                  builder.getInt8Ty(), call->getArgOperand(0), offset);
              builder.CreateCall(helper, number,
                  {byteSlot, builder.getInt32(1), source});
              Value *byte = builder.CreateZExt(
                  builder.CreateLoad(builder.getInt8Ty(), byteSlot), builder.getInt64Ty());
              word = builder.CreateOr(word, builder.CreateShl(byte,
                  builder.getInt64(8 * offset)));
            }
            replacement = word;
          }
          if (rule == "ir_clear_page4k" && isa<CallInst>(call) &&
              call->arg_size() == 4 && call->getType()->isStructTy() &&
              call->getType()->getStructNumElements() == 3 &&
              call->getType()->getStructElementType(0)->isIntegerTy(64) &&
              call->getType()->getStructElementType(1)->isPointerTy() &&
              call->getType()->getStructElementType(2)->isIntegerTy(64) &&
              isa<ConstantInt>(call->getArgOperand(0)) &&
              cast<ConstantInt>(call->getArgOperand(0))->isZero() &&
              isa<ConstantInt>(call->getArgOperand(1)) &&
              cast<ConstantInt>(call->getArgOperand(1))->equalsInt(4096) &&
              call->getArgOperand(2)->getType()->isPointerTy()) {
            auto *read = dyn_cast<CallInst>(call->getArgOperand(3));
            SmallVector<CallInst *> writes;
            bool matched = stackRegister(read) && read->hasOneUse();
            for (User *use : call->users()) {
              auto *extract = dyn_cast<ExtractValueInst>(use);
              if (!extract || extract->getNumIndices() != 1) {
                matched = false; break;
              }
              if (extract->getIndices()[0] != 2) continue;
              for (User *writeUse : extract->users()) {
                auto *write = dyn_cast<CallInst>(writeUse);
                if (!stackRegister(write) || write->arg_size() != 2 ||
                    write->getArgOperand(1) != extract || !write->use_empty()) {
                  matched = false; break;
                }
                writes.push_back(write);
              }
            }
            if (matched) {
              // All CPU alternatives clear this aligned one-page range.
              Value *address = call->getArgOperand(2);
              FunctionType *barrierType = FunctionType::get(builder.getVoidTy(), false);
              InlineAsm *barrier = InlineAsm::get(barrierType, "", "~{memory}", true);
              builder.CreateCall(barrier);
              for (uint64_t offset = 0; offset < 4096; offset += 8) {
                Value *slot = builder.CreateConstGEP1_64(
                    builder.getInt8Ty(), address, offset);
                StoreInst *store = builder.CreateAlignedStore(
                    builder.getInt64(0), slot, Align(8));
                store->setVolatile(true);
              }
              builder.CreateCall(barrier);
              Value *result = PoisonValue::get(call->getType());
              result = builder.CreateInsertValue(result, builder.getInt64(0), 0);
              result = builder.CreateInsertValue(result,
                  builder.CreateConstGEP1_64(builder.getInt8Ty(), address, 4096), 1);
              replacement = builder.CreateInsertValue(result, builder.getInt64(0), 2);
              deadRegisterOps.push_back(read);
              for (CallInst *write : writes) deadRegisterOps.push_back(write);
            }
          }
          if (rule == "annotation_nop" && isa<CallInst>(call) && call->use_empty() &&
              all_of(call->args(), [](const Use &arg) { return isa<Constant>(arg.get()); })) {
            call->eraseFromParent(); ++changed; continue;
          }
          if (rule == "effect_fatal_bug" && isa<CallInst>(call) &&
              call->arg_empty() && call->getType()->isVoidTy() &&
              isa<UnreachableInst>(call->getNextNode())) {
            FunctionCallee effect = M.getOrInsertFunction(
                "bpf_ebpfos_effect_fatal_bug",
                FunctionType::get(builder.getVoidTy(), false));
            describeVoidEffect(M, effect, true);
            builder.CreateCall(effect);
            call->eraseFromParent(); ++changed; continue;
          }
          if (rule == "kop_compiler_barrier" &&
              isa<CallInst>(call) &&
              barrierBtfId && call->arg_empty() && call->getType()->isVoidTy()) {
            emitKoperation(builder, barrierBtfId, barrierBtfId, {}, 64);
            call->eraseFromParent(); ++changed; continue;
          } else if (rule == "kop_load32" && isa<CallInst>(call) &&
                     load32BtfId && call->arg_size() == 1 &&
                     call->getType()->isIntegerTy(32) &&
                     call->getArgOperand(0)->getType()->isPointerTy()) {
            replacement = emitKoperation(builder, load32BtfId,
                load32BtfId, {call->getArgOperand(0)}, 32);
          } else if (rule == "effect_io_port_read8" && isa<CallInst>(call) &&
                     call->arg_size() == 1 && call->getType()->isIntegerTy(8) &&
                     call->getArgOperand(0)->getType()->isIntegerTy(16)) {
            FunctionCallee effect = M.getOrInsertFunction(
                "bpf_ebpfos_effect_io_port_read8",
                FunctionType::get(builder.getInt8Ty(), {builder.getInt16Ty()}, false));
            describeIoPortEffect(M, effect, true);
            replacement = builder.CreateCall(effect, {call->getArgOperand(0)});
          } else if (rule == "effect_pkru_read" && isa<CallInst>(call) &&
                     call->arg_size() == 1 &&
                     isa<ConstantInt>(call->getArgOperand(0)) &&
                     cast<ConstantInt>(call->getArgOperand(0))->isZero() &&
                     call->getType()->isStructTy() &&
                     call->getType()->getStructNumElements() == 2 &&
                     call->getType()->getStructElementType(0)->isIntegerTy(32) &&
                     call->getType()->getStructElementType(1)->isIntegerTy(32)) {
            FunctionCallee effect = M.getOrInsertFunction(
                "bpf_ebpfos_effect_pkru_read",
                FunctionType::get(builder.getInt32Ty(), false));
            describePkruEffect(M, effect);
            Value *result = PoisonValue::get(call->getType());
            result = builder.CreateInsertValue(result, builder.CreateCall(effect), 0);
            replacement = builder.CreateInsertValue(result, builder.getInt32(0), 1);
          } else if ((rule == "effect_atomic_or8" ||
                      rule == "effect_atomic_and8") && isa<CallInst>(call) &&
                     call->arg_size() == 3 && call->getType()->isVoidTy() &&
                     call->getArgOperand(0)->getType()->isPointerTy() &&
                     call->getArgOperand(1)->getType()->isIntegerTy(32) &&
                     call->getArgOperand(0) == call->getArgOperand(2)) {
            StringRef name = rule == "effect_atomic_or8" ?
                "bpf_ebpfos_effect_atomic_or8" :
                "bpf_ebpfos_effect_atomic_and8";
            FunctionCallee effect = M.getOrInsertFunction(
                name, FunctionType::get(builder.getVoidTy(),
                                        {builder.getPtrTy(), builder.getInt32Ty(),
                                         builder.getInt8Ty()}, false));
            describeAtomic8Effect(M, effect);
            builder.CreateCall(effect,
                {call->getArgOperand(0), builder.getInt32(1),
                 builder.CreateTrunc(call->getArgOperand(1), builder.getInt8Ty())});
            call->eraseFromParent(); ++changed; continue;
          } else if (rule == "effect_atomic_xor8_sign" &&
                     isa<CallInst>(call) && call->arg_size() == 3 &&
                     call->getType()->isIntegerTy(8) &&
                     call->getArgOperand(0)->getType()->isPointerTy() &&
                     call->getArgOperand(1)->getType()->isIntegerTy(8) &&
                     call->getArgOperand(0) == call->getArgOperand(2)) {
            FunctionCallee effect = M.getOrInsertFunction(
                "bpf_ebpfos_effect_atomic_xor8_sign",
                FunctionType::get(builder.getInt8Ty(),
                                  {builder.getPtrTy(), builder.getInt32Ty(),
                                   builder.getInt8Ty()}, false));
            describeAtomic8Effect(M, effect, true);
            replacement = builder.CreateCall(effect,
                {call->getArgOperand(0), builder.getInt32(1),
                 call->getArgOperand(1)});
          } else if (rule == "effect_atomic_xchg16" && isa<CallInst>(call) &&
                     call->arg_size() == 3 && call->getType()->isIntegerTy(16) &&
                     call->getArgOperand(0)->getType()->isPointerTy() &&
                     call->getArgOperand(1)->getType()->isIntegerTy(16) &&
                     call->getArgOperand(0)->stripPointerCasts() ==
                         call->getArgOperand(2)->stripPointerCasts()) {
            FunctionCallee effect = M.getOrInsertFunction(
                "bpf_ebpfos_effect_atomic_xchg16",
                FunctionType::get(builder.getInt16Ty(),
                                  {builder.getPtrTy(), builder.getInt32Ty(),
                                   builder.getInt16Ty()}, false));
            asm_lifter::describeAtomic16Effect(M, effect);
            replacement = builder.CreateCall(effect,
                {call->getArgOperand(0), builder.getInt32(2),
                 call->getArgOperand(1)});
          } else if (rule == "ir_bit32_set" && isa<CallInst>(call) &&
                     call->arg_size() == 3 && call->getType()->isIntegerTy(8) &&
                     call->getArgOperand(0)->getType()->isPointerTy() &&
                     call->getArgOperand(1)->getType()->isIntegerTy(32) &&
                     call->getArgOperand(0)->stripPointerCasts() ==
                         call->getArgOperand(2)->stripPointerCasts()) {
            Value *bit = call->getArgOperand(1);
            Value *word = builder.CreateGEP(builder.getInt32Ty(),
                call->getArgOperand(0), builder.CreateAShr(bit, builder.getInt32(5)));
            Value *mask = builder.CreateShl(builder.getInt32(1),
                builder.CreateAnd(bit, builder.getInt32(31)));
            Value *old = builder.CreateAtomicRMW(AtomicRMWInst::Or, word, mask,
                MaybeAlign(4), AtomicOrdering::SequentiallyConsistent);
            replacement = builder.CreateZExt(builder.CreateICmpNE(
                builder.CreateAnd(old, mask), builder.getInt32(0)),
                builder.getInt8Ty());
          } else if (rule == "effect_io_port_write8" && isa<CallInst>(call) &&
                     call->arg_size() == 2 && call->getType()->isVoidTy() &&
                     call->getArgOperand(0)->getType()->isIntegerTy(8) &&
                     call->getArgOperand(1)->getType()->isIntegerTy(16)) {
            FunctionCallee effect = M.getOrInsertFunction(
                "bpf_ebpfos_effect_io_port_write8",
                FunctionType::get(builder.getVoidTy(),
                                  {builder.getInt8Ty(), builder.getInt16Ty()}, false));
            describeIoPortEffect(M, effect, false);
            builder.CreateCall(effect,
                {call->getArgOperand(0), call->getArgOperand(1)});
            call->eraseFromParent(); ++changed; continue;
          } else if (rule == "kop_current_task" && isa<CallInst>(call) &&
                     currentTaskBtfId && call->arg_size() == 1 &&
                     call->getType()->isIntegerTy(64)) {
            auto *symbol = dyn_cast<GlobalVariable>(
                call->getArgOperand(0)->stripPointerCasts());
            if (symbol && symbol->getName() == "current_task") {
              Value *address = lowerCurrentTaskAddressUses(call, builder);
              replacement = address && call->use_empty() ? address :
                  emitKoperation(builder, currentTaskBtfId,
                      currentTaskBtfId, {}, 64);
            }
          } else if ((rule == "kop_compare_mask32" ||
                      rule == "kop_compare_mask64") && isa<CallInst>(call) &&
                     call->arg_size() == 2 &&
                     call->getType()->isIntegerTy(64)) {
            // x86 cmp right,left borrows exactly when right < left.
            unsigned width = rule == "kop_compare_mask32" ? 32 : 64;
            if (call->getArgOperand(0)->getType()->isIntegerTy(width) &&
                call->getArgOperand(1)->getType()->isIntegerTy(width))
              replacement = builder.CreateSelect(builder.CreateICmpULT(
                  call->getArgOperand(1), call->getArgOperand(0)),
                  builder.getInt64(-1), builder.getInt64(0));
          } else if (rule == "kop_xadd64" && isa<CallInst>(call) && kopBtfId &&
              call->arg_size() == 3 && call->getType()->isIntegerTy(64) &&
              call->getArgOperand(0)->stripPointerCasts() ==
                  call->getArgOperand(2)->stripPointerCasts()) {
            replacement = emitKoperation(builder, kopBtfId, kopBtfId,
                {call->getArgOperand(0), call->getArgOperand(1)}, 64);
          } else if (rule.starts_with("kop_atomic64_") && isa<CallInst>(call) &&
                     atomic64BtfId) {
            Value *memory = call->getArgOperand(0);
            Value *zero = builder.getInt64(0);
            unsigned op = 0;
            Value *value = zero, *expected = zero;
            if (rule == "kop_atomic64_xchg" && call->arg_size() == 3 &&
                call->getType()->isIntegerTy(64) &&
                memory->stripPointerCasts() ==
                    call->getArgOperand(2)->stripPointerCasts()) {
              op = 1; value = call->getArgOperand(1);
            } else if (rule == "kop_atomic64_cmpxchg_flag" &&
                       call->arg_size() == 4 &&
                       memory->stripPointerCasts() ==
                           call->getArgOperand(2)->stripPointerCasts() &&
                       call->getArgOperand(1)->getType()->isIntegerTy(64) &&
                       call->getArgOperand(3)->getType()->isIntegerTy(64)) {
              op = 2; value = call->getArgOperand(1);
              expected = call->getArgOperand(3);
            } else if ((rule == "kop_atomic64_add" ||
                        rule == "kop_atomic64_sub") && call->arg_size() == 3 &&
                       call->getArgOperand(1)->getType()->isIntegerTy(64) &&
                       memory->stripPointerCasts() ==
                           call->getArgOperand(2)->stripPointerCasts()) {
              op = 3;
              value = rule == "kop_atomic64_sub" ?
                  builder.CreateNeg(call->getArgOperand(1)) : call->getArgOperand(1);
            } else if ((rule == "kop_atomic64_inc" ||
                        rule == "kop_atomic64_dec") && call->arg_size() == 2 &&
                       memory->stripPointerCasts() ==
                           call->getArgOperand(1)->stripPointerCasts()) {
              op = rule == "kop_atomic64_inc" ? 4 : 5;
            } else if ((rule == "kop_atomic64_and" ||
                        rule == "kop_atomic64_or") && call->arg_size() == 3 &&
                       call->getType()->isVoidTy() &&
                       call->getArgOperand(1)->getType()->isIntegerTy(64) &&
                       memory->stripPointerCasts() ==
                           call->getArgOperand(2)->stripPointerCasts()) {
              op = rule == "kop_atomic64_and" ? 6 : 7;
              value = call->getArgOperand(1);
            }
            if (op) {
              Value *old = emitKoperation(builder, atomic64BtfId,
                  (uint64_t(atomic64BtfId) << 8) | op,
                  {memory, value, expected}, 64);
              if (call->getType()->isVoidTy()) {
                call->eraseFromParent(); ++changed; continue;
              }
              if (op == 1) {
                replacement = old;
              } else if (op == 2) {
                Value *success = builder.CreateZExt(builder.CreateICmpEQ(old, expected),
                                                    builder.getInt8Ty());
                Value *pair = PoisonValue::get(call->getType());
                pair = builder.CreateInsertValue(pair, success, 0);
                replacement = builder.CreateInsertValue(pair, old, 1);
              } else if (op == 3 && call->getType()->isIntegerTy(8)) {
                replacement = builder.CreateZExt(builder.CreateICmpEQ(
                    builder.CreateAdd(old, value), zero), builder.getInt8Ty());
              }
            }
          } else if (rule.starts_with("kop_atomic32_") && isa<CallInst>(call) &&
                     atomic32BtfId) {
            Value *memory = call->getArgOperand(0);
            Value *zero = builder.getInt32(0);
            unsigned op = 0;
            Value *value = zero, *expected = zero;
            bool flagged = false;
            if (rule == "kop_atomic32_xchg" && call->arg_size() == 3 &&
                call->getType()->isIntegerTy(32) &&
                memory->stripPointerCasts() ==
                    call->getArgOperand(2)->stripPointerCasts()) {
              op = 1; value = call->getArgOperand(1);
            } else if ((rule == "kop_atomic32_cmpxchg_old" ||
                        rule == "kop_atomic32_cmpxchg_flag") &&
                       call->arg_size() == 4) {
              flagged = rule == "kop_atomic32_cmpxchg_flag";
              Value *duplicate = call->getArgOperand(flagged ? 2 : 3);
              if (memory->stripPointerCasts() == duplicate->stripPointerCasts()) {
                op = 2; value = call->getArgOperand(1);
                expected = call->getArgOperand(flagged ? 3 : 2);
              }
            } else if ((rule == "kop_atomic32_add" ||
                        rule == "kop_atomic32_add_sign" ||
                        rule == "kop_atomic32_sub") && call->arg_size() == 3 &&
                       call->getArgOperand(1)->getType()->isIntegerTy(32) &&
                       memory->stripPointerCasts() ==
                           call->getArgOperand(2)->stripPointerCasts()) {
              op = 3;
              value = rule == "kop_atomic32_sub" ?
                  builder.CreateNeg(call->getArgOperand(1)) : call->getArgOperand(1);
            } else if ((rule == "kop_atomic32_inc" ||
                        rule == "kop_atomic32_dec") && call->arg_size() == 2 &&
                       memory->stripPointerCasts() ==
                           call->getArgOperand(1)->stripPointerCasts()) {
              op = rule == "kop_atomic32_inc" ? 4 : 5;
            } else if ((rule == "kop_atomic32_and" ||
                        rule == "kop_atomic32_or") && call->arg_size() == 3 &&
                       call->getType()->isVoidTy() &&
                       call->getArgOperand(1)->getType()->isIntegerTy(32) &&
                       memory->stripPointerCasts() ==
                           call->getArgOperand(2)->stripPointerCasts()) {
              op = rule == "kop_atomic32_and" ? 6 : 7;
              value = call->getArgOperand(1);
            }
            if (op) {
              Value *old = emitKoperation(builder, atomic32BtfId,
                  (uint64_t(atomic32BtfId) << 8) | op,
                  {memory, value, expected}, 32);
              if (call->getType()->isVoidTy()) {
                call->eraseFromParent(); ++changed; continue;
              }
              if (op == 1 || (op == 2 && !flagged) ||
                  (op == 3 && call->getType()->isIntegerTy(32))) {
                replacement = old;
              } else if (op == 2 && flagged) {
                Value *success = builder.CreateZExt(builder.CreateICmpEQ(old, expected),
                                                    builder.getInt8Ty());
                Value *pair = PoisonValue::get(call->getType());
                pair = builder.CreateInsertValue(pair, success, 0);
                replacement = builder.CreateInsertValue(pair, old, 1);
              } else if (op == 3 && call->getType()->isIntegerTy(8)) {
                Value *updated = builder.CreateAdd(old, value);
                replacement = rule == "kop_atomic32_add_sign" ?
                    builder.CreateTrunc(builder.CreateLShr(updated,
                                                           builder.getInt32(31)),
                                        builder.getInt8Ty()) :
                    builder.CreateZExt(builder.CreateICmpEQ(updated, zero),
                                       builder.getInt8Ty());
              } else if (op == 5 && call->getType()->isIntegerTy(8)) {
                replacement = builder.CreateZExt(builder.CreateICmpEQ(
                    builder.CreateSub(old, builder.getInt32(1)), zero),
                    builder.getInt8Ty());
              }
            }
          } else if (rule.starts_with("kop_bit64_") && isa<CallInst>(call) &&
                     (call->arg_size() == 2 || call->arg_size() == 3) &&
                     call->getArgOperand(1)->getType()->isIntegerTy(64) &&
                     (call->arg_size() == 2 ||
                      call->getArgOperand(0)->stripPointerCasts() ==
                          call->getArgOperand(2)->stripPointerCasts())) {
            bool test = rule == "kop_bit64_test";
            bool reset = rule == "kop_bit64_reset" ||
                         rule == "kop_bit64_reset_nolock";
            bool set = rule == "kop_bit64_set" ||
                       rule == "kop_bit64_set_nolock";
            bool nolock = rule.ends_with("_nolock");
            if (test || reset || set) {
              // Match x86's signed word displacement and low six bit index.
              Value *bit = call->getArgOperand(1);
              Value *word = builder.CreateGEP(builder.getInt64Ty(),
                  call->getArgOperand(0),
                  builder.CreateAShr(bit, builder.getInt64(6)));
              Value *mask = builder.CreateShl(builder.getInt64(1),
                  builder.CreateAnd(bit, builder.getInt64(63)));
              Value *old;
              if (test || nolock) {
                FunctionType *barrierType = FunctionType::get(
                    builder.getVoidTy(), false);
                InlineAsm *barrier = InlineAsm::get(barrierType, "",
                                                   "~{memory}", true);
                builder.CreateCall(barrier);
                LoadInst *load = builder.CreateAlignedLoad(
                    builder.getInt64Ty(), word, Align(8));
                load->setVolatile(true);
                old = load;
                if (nolock) {
                  StoreInst *store = builder.CreateAlignedStore(reset ?
                      builder.CreateAnd(old, builder.CreateNot(mask)) :
                      builder.CreateOr(old, mask), word, Align(8));
                  store->setVolatile(true);
                }
                builder.CreateCall(barrier);
              } else {
                old = builder.CreateAtomicRMW(reset ? AtomicRMWInst::And :
                    AtomicRMWInst::Or, word,
                    reset ? builder.CreateNot(mask) : mask, MaybeAlign(8),
                    AtomicOrdering::SequentiallyConsistent);
              }
              if (call->getType()->isVoidTy()) {
                call->eraseFromParent(); ++changed; continue;
              }
              replacement = builder.CreateZExt(builder.CreateICmpNE(
                  builder.CreateAnd(old, mask), builder.getInt64(0)),
                  builder.getInt8Ty());
            }
          } else if ((rule == "atomic_xadd32" || rule == "atomic_xadd64") &&
              isa<CallInst>(call) && call->arg_size() == 3 &&
              call->getArgOperand(0)->stripPointerCasts() ==
                  call->getArgOperand(2)->stripPointerCasts() &&
              call->getArgOperand(1)->getType() == call->getType()) {
            replacement = builder.CreateAtomicRMW(
                AtomicRMWInst::Add, call->getArgOperand(0), call->getArgOperand(1),
                MaybeAlign(rule == "atomic_xadd32" ? 4 : 8), AtomicOrdering::SequentiallyConsistent);
          } else if ((rule == "atomic_cmpxchg_old" || rule == "atomic_cmpxchg_flag") &&
                     isa<CallInst>(call) && call->arg_size() == 4) {
            bool flagged = rule == "atomic_cmpxchg_flag";
            Value *memory = call->getArgOperand(0);
            Value *duplicate = call->getArgOperand(flagged ? 2 : 3);
            Value *expected = call->getArgOperand(flagged ? 3 : 2);
            Value *desired = call->getArgOperand(1);
            if (memory->stripPointerCasts() == duplicate->stripPointerCasts() &&
                expected->getType() == desired->getType() &&
                expected->getType()->isFirstClassType()) {
              unsigned width = M.getDataLayout().getTypeStoreSize(expected->getType());
              auto *pair = builder.CreateAtomicCmpXchg(
                  memory, expected, desired, MaybeAlign(width),
                  AtomicOrdering::SequentiallyConsistent,
                  AtomicOrdering::SequentiallyConsistent);
              Value *old = builder.CreateExtractValue(pair, 0);
              if (flagged) {
                Value *ok = builder.CreateZExt(builder.CreateExtractValue(pair, 1),
                                              builder.getInt8Ty());
                Value *result = PoisonValue::get(call->getType());
                result = builder.CreateInsertValue(result, ok, 0);
                replacement = builder.CreateInsertValue(result, old, 1);
              } else {
                replacement = old;
              }
            }
          } else if (rule == "atomic_incdec" && isa<CallInst>(call) &&
                     call->arg_size() == 2 &&
                     call->getArgOperand(0)->stripPointerCasts() ==
                         call->getArgOperand(1)->stripPointerCasts()) {
            StringRef asmText = assembly->getAsmString();
            bool decrement = asmText.contains("decl") || asmText.contains("decq");
            bool wide = asmText.contains("incq") || asmText.contains("decq");
            Type *integer = wide ? builder.getInt64Ty() : builder.getInt32Ty();
            Value *one = ConstantInt::get(integer, 1);
            Value *old = builder.CreateAtomicRMW(
                decrement ? AtomicRMWInst::Sub : AtomicRMWInst::Add,
                call->getArgOperand(0), one, MaybeAlign(wide ? 8 : 4),
                AtomicOrdering::SequentiallyConsistent);
            if (call->getType()->isVoidTy()) {
              call->eraseFromParent(); ++changed; continue;
            }
            Value *next = decrement ? builder.CreateSub(old, one) :
                                      builder.CreateAdd(old, one);
            replacement = builder.CreateZExt(builder.CreateICmpEQ(
                next, ConstantInt::get(integer, 0)), builder.getInt8Ty());
          } else if (rule == "plain_incdec" && isa<CallInst>(call) &&
                     call->getType()->isVoidTy() && call->arg_size() == 2 &&
                     call->getArgOperand(0)->stripPointerCasts() ==
                         call->getArgOperand(1)->stripPointerCasts()) {
            StringRef asmText = assembly->getAsmString();
            bool decrement = asmText.contains("decl") || asmText.contains("decq");
            bool wide = asmText.contains("incq") || asmText.contains("decq");
            Type *integer = wide ? builder.getInt64Ty() : builder.getInt32Ty();
            Align alignment(wide ? 8 : 4);
            Value *address = call->getArgOperand(0);
            LoadInst *old = builder.CreateAlignedLoad(integer, address, alignment);
            old->setVolatile(true);
            StoreInst *next = builder.CreateAlignedStore(
                decrement ? builder.CreateSub(old, ConstantInt::get(integer, 1)) :
                            builder.CreateAdd(old, ConstantInt::get(integer, 1)),
                address, alignment);
            next->setVolatile(true);
            call->eraseFromParent(); ++changed; continue;
          } else if (rule == "atomic_bit_update" &&
                     isa<CallInst>(call) && call->arg_size() >= 2 &&
                     call->getArgOperand(1)->getType()->isIntegerTy(64) &&
                     (call->arg_size() == 2 ||
                      call->getArgOperand(0)->stripPointerCasts() ==
                          call->getArgOperand(2)->stripPointerCasts())) {
            Value *bit = call->getArgOperand(1);
            Value *word = builder.CreateGEP(builder.getInt64Ty(), call->getArgOperand(0),
                                            builder.CreateAShr(bit, builder.getInt64(6)));
            Value *mask = builder.CreateShl(builder.getInt64(1),
                                             builder.CreateAnd(bit, builder.getInt64(63)));
            Value *old;
            bool clear = StringRef(assembly->getAsmString()).contains("btrq");
            old = builder.CreateAtomicRMW(
                clear ? AtomicRMWInst::And : AtomicRMWInst::Or, word,
                clear ? builder.CreateNot(mask) : mask, MaybeAlign(8),
                AtomicOrdering::SequentiallyConsistent);
            if (call->getType()->isVoidTy()) {
              call->eraseFromParent(); ++changed; continue;
            }
            replacement = builder.CreateZExt(builder.CreateICmpNE(
                builder.CreateAnd(old, mask), builder.getInt64(0)), builder.getInt8Ty());
          } else if (rule == "atomic_byte_mask" && isa<CallInst>(call) &&
                     call->arg_size() == 3 && call->getType()->isVoidTy() &&
                     call->getArgOperand(0)->getType()->isPointerTy() &&
                     call->getArgOperand(1)->getType()->isIntegerTy() &&
                     call->getArgOperand(0)->stripPointerCasts() ==
                         call->getArgOperand(2)->stripPointerCasts()) {
            bool isAnd = StringRef(assembly->getAsmString()).contains("andb");
            StringRef name = isAnd ? "bpf_ebpfos_effect_atomic_and8" :
                                     "bpf_ebpfos_effect_atomic_or8";
            FunctionCallee effect = M.getOrInsertFunction(
                name, FunctionType::get(builder.getVoidTy(),
                                        {builder.getPtrTy(), builder.getInt32Ty(),
                                         builder.getInt8Ty()}, false));
            describeAtomic8Effect(M, effect);
            Value *mask = builder.CreateTrunc(call->getArgOperand(1), builder.getInt8Ty());
            builder.CreateCall(effect,
                {call->getArgOperand(0), builder.getInt32(1), mask});
            call->eraseFromParent(); ++changed; continue;
          } else if (rule == "atomic_xchg" && isa<CallInst>(call) &&
                     call->arg_size() == 3 &&
                     call->getArgOperand(0)->stripPointerCasts() ==
                         call->getArgOperand(2)->stripPointerCasts() &&
                     call->getArgOperand(1)->getType() == call->getType()) {
            replacement = builder.CreateAtomicRMW(
                AtomicRMWInst::Xchg, call->getArgOperand(0), call->getArgOperand(1),
                MaybeAlign(call->getType()->isIntegerTy(32) ? 4 : 8),
                AtomicOrdering::SequentiallyConsistent);
          } else if (rule == "count_trailing_zeros" && isa<CallInst>(call) &&
                     call->arg_size() == 1) {
            Function *cttz = Intrinsic::getDeclaration(&M, Intrinsic::cttz,
                                                       {call->getType()});
            replacement = builder.CreateCall(cttz,
                                              {call->getArgOperand(0), builder.getFalse()});
          } else if (rule == "ir_mul32_wide" && isa<CallInst>(call) &&
                     call->arg_size() == 2 &&
                     call->getType()->isStructTy() &&
                     call->getType()->getStructNumElements() == 2 &&
                     call->getType()->getStructElementType(0)->isIntegerTy(64) &&
                     call->getType()->getStructElementType(1)->isIntegerTy(64) &&
                     call->getArgOperand(0)->getType()->isIntegerTy(64) &&
                     call->getArgOperand(1)->getType()->isIntegerTy(64)) {
            Value *left = builder.CreateAnd(call->getArgOperand(0),
                                            builder.getInt64(0xffffffff));
            Value *right = builder.CreateAnd(call->getArgOperand(1),
                                             builder.getInt64(0xffffffff));
            Value *product = builder.CreateMul(left, right);
            Value *result = PoisonValue::get(call->getType());
            result = builder.CreateInsertValue(result,
                builder.CreateLShr(product, builder.getInt64(32)), 0);
            replacement = builder.CreateInsertValue(result,
                builder.CreateAnd(product, builder.getInt64(0xffffffff)), 1);
          } else if (rule == "ir_unsigned_pointer_clamp" &&
                     isa<CallInst>(call) && call->arg_size() == 2 &&
                     call->getType()->isPointerTy() &&
                     call->getArgOperand(0)->getType()->isIntegerTy(64) &&
                     call->getArgOperand(1)->getType()->isPointerTy()) {
            Value *limit = call->getArgOperand(0);
            Value *address = call->getArgOperand(1);
            Value *above = builder.CreateICmpUGT(
                builder.CreatePtrToInt(address, builder.getInt64Ty()), limit);
            replacement = builder.CreateSelect(above,
                builder.CreateIntToPtr(limit, call->getType()), address);
          } else if (rule == "user_put_import" && isa<CallInst>(call) &&
                     call->arg_size() == 4 &&
                     call->getArgOperand(2)->getType()->isIntegerTy(64)) {
            auto *read = dyn_cast<CallInst>(call->getArgOperand(3));
            SmallVector<CallInst *> writes;
            bool matched = stackRegister(read) && read->hasOneUse();
            for (User *use : call->users()) {
              auto *extract = dyn_cast<ExtractValueInst>(use);
              if (!extract || extract->getNumIndices() != 1) { matched = false; break; }
              if (extract->getIndices()[0] != 1) continue;
              for (User *writeUse : extract->users()) {
                auto *write = dyn_cast<CallInst>(writeUse);
                if (!stackRegister(write) || write->arg_size() != 2 ||
                    write->getArgOperand(1) != extract || !write->use_empty()) {
                  matched = false; break;
                }
                writes.push_back(write);
              }
            }
            if (matched) {
              Value *value = call->getArgOperand(1);
              IRBuilder<> slots(&*F.getEntryBlock().getFirstInsertionPt());
              Value *valueSlot = slots.CreateAlloca(value->getType());
              builder.CreateStore(value, valueSlot);
              Value *bytes = builder.CreateTrunc(call->getArgOperand(2), builder.getInt32Ty());
              FunctionType *helper = FunctionType::get(builder.getInt64Ty(),
                  {builder.getPtrTy(), builder.getPtrTy(), builder.getInt32Ty()}, false);
              Value *number = ConstantExpr::getIntToPtr(
                  ConstantInt::get(builder.getInt64Ty(), 36), builder.getPtrTy());
              Value *error = builder.CreateCall(helper, number,
                  {call->getArgOperand(0), valueSlot, bytes});
              Value *errorPointer = builder.CreateIntToPtr(error, builder.getPtrTy());
              Value *result = PoisonValue::get(call->getType());
              result = builder.CreateInsertValue(result, errorPointer, 0);
              replacement = builder.CreateInsertValue(result, builder.getInt64(0), 1);
              deadRegisterOps.push_back(read);
              for (CallInst *write : writes) deadRegisterOps.push_back(write);
            }
          } else if (rule == "user_get_import" && isa<CallInst>(call) &&
                     call->arg_size() == 3 &&
                     call->getArgOperand(1)->getType()->isIntegerTy(64)) {
            auto *read = dyn_cast<CallInst>(call->getArgOperand(2));
            SmallVector<CallInst *> writes;
            bool matched = stackRegister(read) && read->hasOneUse();
            for (User *use : call->users()) {
              auto *extract = dyn_cast<ExtractValueInst>(use);
              if (!extract || extract->getNumIndices() != 1) { matched = false; break; }
              if (extract->getIndices()[0] != 2) continue;
              for (User *writeUse : extract->users()) {
                auto *write = dyn_cast<CallInst>(writeUse);
                if (!stackRegister(write) || write->arg_size() != 2 ||
                    write->getArgOperand(1) != extract || !write->use_empty()) {
                  matched = false; break;
                }
                writes.push_back(write);
              }
            }
            if (matched) {
              Type *valueType = cast<StructType>(call->getType())->getElementType(1);
              IRBuilder<> slots(&*F.getEntryBlock().getFirstInsertionPt());
              Value *valueSlot = slots.CreateAlloca(valueType);
              builder.CreateStore(Constant::getNullValue(valueType), valueSlot);
              Value *bytes = builder.CreateTrunc(call->getArgOperand(1), builder.getInt32Ty());
              FunctionType *helper = FunctionType::get(builder.getInt64Ty(),
                  {builder.getPtrTy(), builder.getInt32Ty(), builder.getPtrTy()}, false);
              Value *number = ConstantExpr::getIntToPtr(
                  ConstantInt::get(builder.getInt64Ty(), 112), builder.getPtrTy());
              Value *error = builder.CreateCall(helper, number,
                  {valueSlot, bytes, call->getArgOperand(0)});
              Value *errorPointer = builder.CreateIntToPtr(error, builder.getPtrTy());
              Value *result = PoisonValue::get(call->getType());
              result = builder.CreateInsertValue(result, errorPointer, 0);
              result = builder.CreateInsertValue(result, builder.CreateLoad(valueType, valueSlot), 1);
              replacement = builder.CreateInsertValue(result, builder.getInt64(0), 2);
              deadRegisterOps.push_back(read);
              for (CallInst *write : writes) deadRegisterOps.push_back(write);
            }
          } else if (rule == "current_task" && isa<CallInst>(call) && call->arg_size() == 1) {
            auto *G = dyn_cast<GlobalValue>(call->getArgOperand(0)->stripPointerCasts());
            if (G && G->getName() == "current_task") {
              Value *address = lowerCurrentTaskAddressUses(call, builder);
              if (address && call->use_empty()) replacement = address;
              else {
                FunctionType *helper = FunctionType::get(builder.getPtrTy(), false);
                Value *number = ConstantExpr::getIntToPtr(
                    ConstantInt::get(builder.getInt64Ty(), 158), builder.getPtrTy());
                CallInst *pointer = builder.CreateCall(helper, number);
                ebpfos::describeNativeVariableResult(*pointer, G->getName());
                replacement = builder.CreatePtrToInt(pointer, builder.getInt64Ty());
              }
            }
          } else if (rule == "static_key_import" && isa<CallBrInst>(call) &&
                     call->arg_size() == 2) {
            auto *branch = cast<CallBrInst>(call);
            if (branch->getNumIndirectDests() == 1) {
              FunctionCallee effect = M.getOrInsertFunction(
                  "bpf_ebpfos_effect_static_key_enabled",
                  FunctionType::get(builder.getInt1Ty(), {builder.getPtrTy()}, false));
              Value *enabled = builder.CreateCall(effect, {call->getArgOperand(0)});
              Value *take = builder.CreateXor(enabled, call->getArgOperand(1));
              builder.CreateCondBr(take, branch->getIndirectDest(0), branch->getDefaultDest());
              branch->eraseFromParent(); ++changed; continue;
            }
          } else if ((rule == "effect_mb" || rule == "full_barrier_import") &&
                     isa<CallInst>(call) && call->arg_empty() &&
                     call->getType()->isVoidTy()) {
            FunctionCallee effect = M.getOrInsertFunction(
                "bpf_ebpfos_effect_mb", FunctionType::get(builder.getVoidTy(), false));
            describeVoidEffect(M, effect, false);
            builder.CreateCall(effect);
            call->eraseFromParent(); ++changed; continue;
          } else if (rule.starts_with("import:") && isa<CallInst>(call)) {
            FunctionCallee effect = M.getOrInsertFunction(
                rule.drop_front(sizeof("import:") - 1), call->getFunctionType());
            SmallVector<Value *> args;
            for (Use &arg : call->args()) args.push_back(arg.get());
            replacement = builder.CreateCall(effect, args);
          }
          if (replacement) {
            call->replaceAllUsesWith(replacement);
            call->eraseFromParent(); ++changed;
          } else if (rule != "empty_compiler_asm") {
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
        expandMemSetAsLoop(set);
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
    errs() << "P_X86_LOWER changed=" << changed << " unmapped=" << unmapped << '\n';
    return PreservedAnalyses::none();
  }
};

struct AggregateImports : PassInfoMixin<AggregateImports> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    unsigned changed = 0;
    for (Function &F : M)
      for (BasicBlock &B : F)
        for (Instruction &I : make_early_inc_range(B)) {
          auto *call = dyn_cast<CallInst>(&I);
          if (!call) continue;
          Function *target = call->getCalledFunction();
          if (!target || !target->isDeclaration() || target->isIntrinsic() ||
              target->isVarArg()) continue;
          bool byValue = call->getType()->isAggregateType();
          for (Value *arg : call->args()) byValue |= arg->getType()->isAggregateType();
          if (!byValue) continue;
          IRBuilder<> builder(call);
          IRBuilder<> slots(&*F.getEntryBlock().getFirstInsertionPt());
          SmallVector<Type *> parameterTypes;
          SmallVector<Value *> arguments;
          for (Value *arg : call->args()) {
            if (arg->getType()->isAggregateType()) {
              Value *slot = slots.CreateAlloca(arg->getType());
              builder.CreateStore(arg, slot);
              parameterTypes.push_back(builder.getPtrTy());
              arguments.push_back(slot);
            } else {
              parameterTypes.push_back(arg->getType());
              arguments.push_back(arg);
            }
          }
          Value *resultSlot = nullptr;
          Type *resultType = call->getType();
          if (resultType->isAggregateType()) {
            resultSlot = slots.CreateAlloca(resultType);
            parameterTypes.push_back(builder.getPtrTy());
            arguments.push_back(resultSlot);
          }
          FunctionCallee import = M.getOrInsertFunction(
              ("__ebpfos_byval_" + target->getName()).str(),
              FunctionType::get(resultSlot ? builder.getVoidTy() : resultType,
                                parameterTypes, false));
          Value *replacement = builder.CreateCall(import, arguments);
          if (resultSlot) replacement = builder.CreateLoad(resultType, resultSlot);
          if (!call->getType()->isVoidTy()) call->replaceAllUsesWith(replacement);
          call->eraseFromParent();
          ++changed;
        }
    errs() << "P_X86_BYVAL changed=" << changed << '\n';
    return PreservedAnalyses::none();
  }
};

struct VariadicImports : PassInfoMixin<VariadicImports> {
  PreservedAnalyses run(Module &M, ModuleAnalysisManager &) {
    std::ofstream record;
    if (const char *path = std::getenv("P_X86_VARIADIC_RECORD")) {
      record.open(path);
      if (!record) report_fatal_error("cannot write variadic import contract");
      record << "symbol\tnative_symbol\tfixed_signature\targument_offsets\n";
    }
    unsigned changed = 0;
    for (Function &F : M)
      for (BasicBlock &B : F)
        for (Instruction &I : make_early_inc_range(B)) {
          auto *call = dyn_cast<CallInst>(&I);
          if (!call || call->arg_size() <= 5) continue;
          Function *target = call->getCalledFunction();
          if (!target || !target->isDeclaration() || !target->isVarArg() ||
              target->isIntrinsic() || call->getType()->isAggregateType()) continue;
          SmallVector<Type *> types;
          SmallVector<Value *> args;
          for (Use &arg : call->args()) {
            types.push_back(arg->getType());
            args.push_back(arg.get());
          }
          FunctionType *fixed = FunctionType::get(call->getType(), types, false);
          std::string signature;
          raw_string_ostream output(signature);
          fixed->print(output);
          output.flush();
          uint64_t hash = 14695981039346656037ULL;
          for (char byte : signature) {
            hash ^= static_cast<unsigned char>(byte);
            hash *= 1099511628211ULL;
          }
          std::string name = ("__ebpfos_variadic_" + target->getName()).str() +
                             "_" + std::to_string(hash);
          if (record) {
            StructType *shape = StructType::get(M.getContext(), types);
            const StructLayout *layout = M.getDataLayout().getStructLayout(shape);
            record << name << '\t' << target->getName().str() << '\t' << signature << '\t';
            for (unsigned index = 0; index < types.size(); ++index)
              record << (index ? "," : "") << layout->getElementOffset(index);
            record << '\n';
          }
          FunctionCallee import = M.getOrInsertFunction(name, fixed);
          IRBuilder<> builder(call);
          CallInst *replacement = builder.CreateCall(import, args);
          replacement->setDebugLoc(call->getDebugLoc());
          if (!call->getType()->isVoidTy()) call->replaceAllUsesWith(replacement);
          call->eraseFromParent();
          ++changed;
        }
    errs() << "P_X86_VARIADIC changed=" << changed << '\n';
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
                if (name == "p-x86-bug-flags") { MPM.addPass(BugFlags()); return true; }
                if (name == "p-x86-closure") { MPM.addPass(Closure()); return true; }
                if (name == "p-x86-lower") { MPM.addPass(Lower()); return true; }
                if (name == "p-x86-aggregate-imports") { MPM.addPass(AggregateImports()); return true; }
                if (name == "p-x86-variadic-imports") { MPM.addPass(VariadicImports()); return true; }
                if (name == "p-x86-coalesce-line-locations") { MPM.addPass(CoalesceLineLocations()); return true; }
                return false;
              }); }};
}
