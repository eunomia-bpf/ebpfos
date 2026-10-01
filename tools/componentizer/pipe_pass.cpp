// SPDX-License-Identifier: GPL-2.0
#include "llvm/IR/Instructions.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Module.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/Path.h"
#include "llvm/Transforms/IPO/ExtractGV.h"

#include <cstdlib>
#include <fstream>
#include <functional>
#include <memory>
#include <map>
#include <optional>
#include <set>
#include <sstream>
#include <vector>

using namespace llvm;

namespace {
StringRef unitName(const Module &module) {
  StringRef source = module.getSourceFileName();
  if (source.ends_with("/fs/eventfd.c")) return "eventfd";
  if (source.ends_with("/fs/pipe.c")) return "pipe";
  return {};
}

StringRef objectClass(Type *type) {
  auto *record = dyn_cast<StructType>(type);
  if (!record || !record->hasName()) return {};
  StringRef name = record->getName();
  if (name.starts_with("struct.")) name = name.drop_front(7);
  if (name == "pipe_inode_info" || name.starts_with("pipe_inode_info."))
    return "pipe_inode_info";
  if (name == "pipe_buffer" || name.starts_with("pipe_buffer."))
    return "pipe_buffer";
  if (name == "pipe_buf_operations" || name.starts_with("pipe_buf_operations."))
    return "pipe_buf_operations";
  if (name == "eventfd_ctx" || name.starts_with("eventfd_ctx."))
    return "eventfd_ctx";
  if (name == "file" || name.starts_with("file.")) return "file";
  if (name == "inode" || name.starts_with("inode.")) return "inode";
  if (name == "task_struct" || name.starts_with("task_struct.")) return "task_struct";
  if (name == "page" || name.starts_with("page.")) return "page";
  if (name == "folio" || name.starts_with("folio.")) return "folio";
  return {};
}

bool owned(StringRef unit, StringRef name) {
  if (unit == "eventfd") return name == "eventfd_ctx";
  return name == "pipe_inode_info" || name == "pipe_buffer" ||
         name == "pipe_buf_operations";
}

std::optional<unsigned> fieldIndex(Module &module, StringRef cls,
                                   StringRef field) {
  DebugInfoFinder finder;
  finder.processModule(module);
  std::optional<uint64_t> bitOffset;
  for (DIType *type : finder.types()) {
    auto *record = dyn_cast<DICompositeType>(type);
    if (!record || record->getName() != cls) continue;
    for (DINode *element : record->getElements()) {
      auto *member = dyn_cast<DIDerivedType>(element);
      if (member && member->getName() == field) {
        bitOffset = member->getOffsetInBits();
        break;
      }
    }
    if (bitOffset) break;
  }
  if (!bitOffset || *bitOffset % 8) return std::nullopt;
  for (StructType *type : module.getIdentifiedStructTypes()) {
    if (objectClass(type) != cls || type->isOpaque()) continue;
    const StructLayout *layout = module.getDataLayout().getStructLayout(type);
    for (unsigned index = 0; index < type->getNumElements(); ++index)
      if (layout->getElementOffset(index) == *bitOffset / 8)
        return index;
  }
  return std::nullopt;
}

class OwnedArenaPass : public PassInfoMixin<OwnedArenaPass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    StringRef unit = unitName(module);
    const char *fieldsPath = std::getenv("Z_OWNED_FIELDS");
    const char *anchorClass = std::getenv("Z_ANCHOR_CLASS");
    const char *anchorField = std::getenv("Z_ANCHOR_FIELD");
    if (unit.empty() || !fieldsPath || !anchorClass || !anchorField)
      return PreservedAnalyses::all();
    std::optional<unsigned> anchorIndex =
        fieldIndex(module, anchorClass, anchorField);
    if (!anchorIndex) {
      errs() << "componentizer: missing typed anchor " << anchorClass << '.'
             << anchorField << '\n';
      return PreservedAnalyses::all();
    }
    std::set<std::pair<std::string, unsigned>> selectedFields;
    std::ifstream input(fieldsPath);
    for (std::string line; std::getline(input, line); ) {
      std::stringstream cells(line);
      std::string object, cls, field;
      std::getline(cells, object, '\t');
      std::getline(cells, cls, '\t');
      std::getline(cells, field, '\t');
      if (object != unit || !owned(unit, cls)) continue;
      if (auto index = fieldIndex(module, cls, field))
        selectedFields.emplace(cls, *index);
    }
    if (selectedFields.empty()) {
      errs() << "componentizer: no owned fields mapped from " << fieldsPath
             << '\n';
      return PreservedAnalyses::all();
    }
    LLVMContext &ctx = module.getContext();
    Type *i64 = Type::getInt64Ty(ctx);
    PointerType *arenaPointer = PointerType::get(ctx, 1);
    FunctionCallee current = module.getOrInsertFunction(
        "bpf_ebpfos_effect_current_handle",
        FunctionType::get(i64, {}, false));
    cast<Function>(current.getCallee())->setSection(".ksyms");
    FunctionCallee lookup = module.getOrInsertFunction(
        "z_component_arena_root_offset",
        FunctionType::get(i64, {i64}, false));
    // LLVM 18's BPF backend does not lower addrspacecast. This is the
    // upstream arena address-space cast instruction, emitted at IR codegen.
    std::string castBytes = ".byte 0xbf; ";
    for (unsigned reg = 0; reg < 10; ++reg)
      castBytes += ".ifc $0, r" + std::to_string(reg) + "; .byte 0x" +
                   (reg ? std::to_string(reg) + std::to_string(reg) : "00") +
                   "; .endif; ";
    castBytes += ".short 1; .long 1";
    FunctionType *castType = FunctionType::get(arenaPointer, {arenaPointer}, false);
    InlineAsm *castArena = InlineAsm::get(castType, castBytes, "=r,0", true);
    std::unique_ptr<raw_fd_ostream> file;
    if (const char *dir = std::getenv("Z_COMPONENTIZER_DIR")) {
      SmallString<256> path(dir);
      sys::path::append(path, (unit + "-arena.tsv").str());
      std::error_code error;
      file = std::make_unique<raw_fd_ostream>(path, error, sys::fs::OF_None);
      if (error) file.reset();
    }
    raw_ostream &report = file ? *file : errs();
    report << "function\tclass\tfield_index\tresult\tlocation\n";
    SmallVector<GetElementPtrInst *, 64> sites;
    for (Function &function : module)
      if (!function.isDeclaration())
        for (Instruction &instruction : instructions(function))
          if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction))
            if (owned(unit, objectClass(gep->getSourceElementType())))
              sites.push_back(gep);
    unsigned converted = 0;
    std::map<Function *, Value *> roots;
    for (GetElementPtrInst *gep : sites) {
      StringRef cls = objectClass(gep->getSourceElementType());
      auto *field = gep->getNumIndices() == 2 ?
          dyn_cast<ConstantInt>(gep->getOperand(2)) : nullptr;
      if (!field || !selectedFields.count({cls.str(),
                                            (unsigned)field->getZExtValue()}))
        continue;
      auto *root = dyn_cast<LoadInst>(gep->getPointerOperand());
      auto *anchor = root ? dyn_cast<GetElementPtrInst>(
          root->getPointerOperand()->stripPointerCasts()) : nullptr;
      bool validAnchor = anchor &&
          objectClass(anchor->getSourceElementType()) == anchorClass &&
          anchor->getNumIndices() == 2 &&
          isa<ConstantInt>(anchor->getOperand(2)) &&
          cast<ConstantInt>(anchor->getOperand(2))->getZExtValue() ==
              *anchorIndex;
      bool memoryOnly = validAnchor;
      Type *resultType = gep->getFunction()->getReturnType();
      if (!resultType->isVoidTy() && !resultType->isIntegerTy() &&
          !resultType->isPointerTy())
        memoryOnly = false;
      for (User *user : gep->users())
        if ((!isa<LoadInst>(user) ||
             cast<LoadInst>(user)->getPointerOperand() != gep) &&
            (!isa<StoreInst>(user) ||
             cast<StoreInst>(user)->getPointerOperand() != gep))
          memoryOnly = false;
      DebugLoc location = gep->getDebugLoc();
      report << gep->getFunction()->getName() << '\t' << cls << '\t'
             << field->getZExtValue() << '\t';
      if (!memoryOnly) {
        report << "needs_import";
      } else {
        Value *arena = roots[gep->getFunction()];
        if (!arena) {
          Function *function = gep->getFunction();
          Instruction *first = &*function->getEntryBlock().getFirstInsertionPt();
          while (isa<AllocaInst>(first) || first->isDebugOrPseudoInst())
            first = first->getNextNode();
          IRBuilder<> entry(first);
          Value *handle = entry.CreateCall(current);
          Value *offset = entry.CreateCall(lookup, {handle});
          BasicBlock *start = first->getParent();
          BasicBlock *ready = start->splitBasicBlock(first, "z.arena.ready");
          BasicBlock *missing = BasicBlock::Create(ctx, "z.arena.missing",
                                                   function, ready);
          start->getTerminator()->eraseFromParent();
          IRBuilder<> check(start);
          check.CreateCondBr(check.CreateICmpNE(offset,
                                                ConstantInt::get(i64, 0)),
                             ready, missing);
          IRBuilder<> fail(missing);
          if (resultType->isVoidTy())
            fail.CreateRetVoid();
          else if (resultType->isIntegerTy())
            fail.CreateRet(ConstantInt::getSigned(resultType, -2));
          else
            fail.CreateRet(Constant::getNullValue(resultType));
          IRBuilder<> inReady(&*ready->getFirstInsertionPt());
          arena = inReady.CreateCall(
              castArena, {inReady.CreateIntToPtr(offset, arenaPointer)});
          roots[function] = arena;
        }
        IRBuilder<> after(gep);
        SmallVector<Value *, 4> indices(gep->idx_begin(), gep->idx_end());
        Value *arenaField = after.CreateGEP(gep->getSourceElementType(),
                                            arena, indices);
        SmallVector<Instruction *, 8> uses;
        for (User *user : gep->users())
          uses.push_back(cast<Instruction>(user));
        for (Instruction *use : uses) {
          IRBuilder<> at(use);
          if (auto *load = dyn_cast<LoadInst>(use)) {
            LoadInst *replacement = at.CreateLoad(load->getType(), arenaField);
            replacement->setVolatile(load->isVolatile());
            replacement->setAlignment(load->getAlign());
            replacement->setDebugLoc(load->getDebugLoc());
            load->replaceAllUsesWith(replacement);
          } else if (auto *store = dyn_cast<StoreInst>(use)) {
            StoreInst *replacement = at.CreateStore(store->getValueOperand(),
                                                     arenaField);
            replacement->setVolatile(store->isVolatile());
            replacement->setAlignment(store->getAlign());
            replacement->setDebugLoc(store->getDebugLoc());
          }
          use->eraseFromParent();
        }
        gep->eraseFromParent();
        ++converted;
        report << "arena_as1";
      }
      report << '\t';
      if (location)
        report << location->getFilename() << ':' << location.getLine();
      else report << "<no-debug>";
      report << '\n';
    }
    errs() << "componentizer: moved " << converted << " owned field GEPs to arena AS1\n";
    return converted ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

class ImportLoweringPass : public PassInfoMixin<ImportLoweringPass> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    StringRef unit = unitName(module);
    if (unit.empty()) return PreservedAnalyses::all();
    LLVMContext &ctx = module.getContext();
    Type *i64 = Type::getInt64Ty(ctx);
    Type *i32 = Type::getInt32Ty(ctx);
    PointerType *ptr = PointerType::get(ctx, 0);
    FunctionCallee current = module.getOrInsertFunction(
        "bpf_ebpfos_effect_current_handle",
        FunctionType::get(i64, {}, false));
    FunctionCallee copyToIter = module.getOrInsertFunction(
        "bpf_ebpfos_effect_copy_to_iter",
        FunctionType::get(i64, {i64, ptr, i32}, false));
    FunctionCallee fileFlags = module.getOrInsertFunction(
        "bpf_ebpfos_effect_file_flags",
        FunctionType::get(i32, {i64}, false));
    cast<Function>(current.getCallee())->setSection(".ksyms");
    cast<Function>(copyToIter.getCallee())->setSection(".ksyms");
    cast<Function>(fileFlags.getCallee())->setSection(".ksyms");
    SmallVector<CallInst *, 8> sites;
    for (Function &function : module)
      if (!function.isDeclaration())
        for (Instruction &instruction : instructions(function)) {
          auto *call = dyn_cast<CallInst>(&instruction);
          if (call && call->getCalledFunction() &&
              call->getCalledFunction()->getName() == "_copy_to_iter")
            sites.push_back(call);
        }
    std::unique_ptr<raw_fd_ostream> file;
    if (const char *dir = std::getenv("Z_COMPONENTIZER_DIR")) {
      SmallString<256> path(dir);
      sys::path::append(path, (unit + "-imports.tsv").str());
      std::error_code error;
      file = std::make_unique<raw_fd_ostream>(path, error, sys::fs::OF_None);
      if (error) file.reset();
    }
    raw_ostream &report = file ? *file : errs();
    report << "function\timport\tresult\n";
    unsigned converted = 0;
    for (CallInst *call : sites) {
      auto *size = call->arg_size() == 3 ?
          dyn_cast<ConstantInt>(call->getArgOperand(1)) : nullptr;
      report << call->getFunction()->getName() << "\t_copy_to_iter\t";
      if (!size || size->getZExtValue() > 256) {
        report << "needs_bounded_size\n";
        continue;
      }
      IRBuilder<> builder(call);
      Value *handle = builder.CreateCall(current);
      CallInst *replacement = builder.CreateCall(copyToIter,
          {handle, call->getArgOperand(0),
           ConstantInt::get(i32, size->getZExtValue())});
      replacement->setDebugLoc(call->getDebugLoc());
      call->replaceAllUsesWith(replacement);
      call->eraseFromParent();
      report << "scoped_kfunc\n";
      ++converted;
    }
    std::set<std::string> flagReaders;
    if (const char *crossings = std::getenv("Z_CROSSINGS")) {
      std::ifstream input(crossings);
      for (std::string line; std::getline(input, line); ) {
        std::stringstream cells(line);
        std::string object, kind, source, function, cls, field;
        std::getline(cells, object, '\t');
        std::getline(cells, kind, '\t');
        std::getline(cells, source, '\t');
        std::getline(cells, function, '\t');
        std::getline(cells, cls, '\t');
        std::getline(cells, field, '\t');
        if (object == unit && kind == "shared_core" && cls == "file" &&
            field == "f_flags")
          flagReaders.insert(function);
      }
    }
    if (auto index = fieldIndex(module, "file", "f_flags")) {
      SmallVector<GetElementPtrInst *, 8> fields;
      for (Function &function : module)
        if (flagReaders.count(function.getName().str()))
          for (Instruction &instruction : instructions(function)) {
            auto *gep = dyn_cast<GetElementPtrInst>(&instruction);
            if (!gep || objectClass(gep->getSourceElementType()) != "file" ||
                gep->getNumIndices() != 2)
              continue;
            auto *field = dyn_cast<ConstantInt>(gep->getOperand(2));
            if (field && field->getZExtValue() == *index)
              fields.push_back(gep);
          }
      for (GetElementPtrInst *gep : fields) {
        SmallVector<LoadInst *, 4> loads;
        for (User *user : gep->users())
          if (auto *load = dyn_cast<LoadInst>(user))
            if (load->getPointerOperand() == gep && load->getType() == i32)
              loads.push_back(load);
        for (LoadInst *load : loads) {
          IRBuilder<> builder(load);
          Value *handle = builder.CreateCall(current);
          CallInst *replacement = builder.CreateCall(fileFlags, {handle});
          replacement->setDebugLoc(load->getDebugLoc());
          load->replaceAllUsesWith(replacement);
          load->eraseFromParent();
          report << gep->getFunction()->getName()
                 << "\tfile.f_flags\tscoped_kfunc\n";
          ++converted;
        }
        if (gep->use_empty()) gep->eraseFromParent();
      }
    }
    errs() << "componentizer: lowered " << converted
           << " scoped iterator imports\n";
    return converted ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};

class PipeInventory : public PassInfoMixin<PipeInventory> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &) {
    StringRef unit = unitName(module);
    if (unit.empty()) return PreservedAnalyses::all();
    std::unique_ptr<raw_fd_ostream> file;
    raw_ostream *out = &errs();
    if (const char *dir = std::getenv("Z_COMPONENTIZER_DIR")) {
      SmallString<256> path(dir);
      sys::path::append(path, (unit + "-inventory.tsv").str());
      std::error_code error;
      file = std::make_unique<raw_fd_ostream>(path, error, sys::fs::OF_None);
      if (error) {
        errs() << "componentizer: " << error.message() << '\n';
        return PreservedAnalyses::all();
      }
      out = file.get();
      SmallString<256> layoutPath(dir);
      sys::path::append(layoutPath, (unit + "-layout.tsv").str());
      std::error_code layoutError;
      raw_fd_ostream layouts(layoutPath, layoutError, sys::fs::OF_None);
      if (!layoutError) {
        layouts << "llvm_type\tclass\tbytes\talign\n";
        const DataLayout &data = module.getDataLayout();
        for (StructType *type : module.getIdentifiedStructTypes()) {
          StringRef cls = objectClass(type);
          if (cls.empty() || type->isOpaque()) continue;
          layouts << type->getName() << '\t' << cls << '\t'
                  << data.getTypeAllocSize(type).getFixedValue() << '\t'
                  << data.getABITypeAlign(type).value() << '\n';
        }
      }
    }
    *out << "kind\tfunction\tclass\taddress_space\tlocation\n";
    for (Function &function : module) {
      if (function.isDeclaration()) continue;
      for (Instruction &instruction : instructions(function)) {
        StringRef kind, cls;
        unsigned addressSpace = 0;
        if (auto *gep = dyn_cast<GetElementPtrInst>(&instruction)) {
          cls = objectClass(gep->getSourceElementType());
          if (cls.empty()) continue;
          kind = owned(unit, cls) ? "owned_gep" : "import_candidate_gep";
          addressSpace = gep->getPointerAddressSpace();
        } else if (auto *call = dyn_cast<CallBase>(&instruction)) {
          Function *callee = call->getCalledFunction();
          if (!callee) continue;
          StringRef name = callee->getName();
          if (name.contains("kzalloc") || name.contains("kmalloc")) {
            kind = "allocation_candidate";
            cls = "unknown";
          } else if (name.contains("mutex_") || name.contains("spin_") ||
                     name.contains("rcu_")) {
            kind = "sync_candidate";
            cls = "unknown";
          } else continue;
        } else continue;
        *out << kind << '\t' << function.getName() << '\t' << cls << '\t'
             << addressSpace << '\t';
        if (DebugLoc loc = instruction.getDebugLoc())
          *out << loc->getFilename() << ':' << loc.getLine();
        else *out << "<no-debug>";
        *out << '\n';
      }
    }
    return PreservedAnalyses::all();
  }
};

class PipePackage : public PassInfoMixin<PipePackage> {
public:
  PreservedAnalyses run(Module &module, ModuleAnalysisManager &analyses) {
    StringRef unit = unitName(module);
    if (unit.empty()) return PreservedAnalyses::all();
    SmallPtrSet<GlobalValue *, 32> seen;
    std::vector<GlobalValue *> selected;
    std::function<void(Value *)> visit = [&](Value *value) {
      value = value->stripPointerCasts();
      if (auto *global = dyn_cast<GlobalValue>(value)) {
        if (!seen.insert(global).second) return;
        if (auto *function = dyn_cast<Function>(global)) {
          if (function->isDeclaration()) return;
          selected.push_back(function);
          for (Instruction &instruction : instructions(function))
            for (Value *operand : instruction.operands())
              if (isa<GlobalValue>(operand) || isa<Constant>(operand)) visit(operand);
        } else if (auto *variable = dyn_cast<GlobalVariable>(global)) {
          if (!variable->hasInitializer()) return;
          selected.push_back(variable);
          visit(variable->getInitializer());
        }
      } else if (auto *constant = dyn_cast<Constant>(value)) {
        for (Value *operand : constant->operands()) visit(operand);
      }
    };
    SmallVector<StringRef, 4> entries;
    if (unit == "eventfd")
      entries = {"eventfd_read", "eventfd_write", "eventfd_poll", "eventfd_release"};
    else
      entries = {"anon_pipe_read", "anon_pipe_write", "pipe_poll", "pipe_release"};
    for (StringRef name : entries) {
      Function *entry = module.getFunction(name);
      if (!entry || entry->isDeclaration()) {
        errs() << "componentizer: missing " << unit << " entry " << name << '\n';
        return PreservedAnalyses::all();
      }
      visit(entry);
    }
    if (const char *dir = std::getenv("Z_COMPONENTIZER_DIR")) {
      if (unit == "eventfd") {
        SmallString<256> rootsPath(dir);
        sys::path::append(rootsPath, "eventfd-roots.tsv");
        std::error_code rootsError;
        raw_fd_ostream roots(rootsPath, rootsError, sys::fs::OF_None);
        if (!rootsError) {
          roots << "function\tfield_index\troot\tlocation\n";
          for (GlobalValue *global : selected) {
            auto *function = dyn_cast<Function>(global);
            if (!function) continue;
            for (Instruction &instruction : instructions(function)) {
              auto *gep = dyn_cast<GetElementPtrInst>(&instruction);
              if (!gep || objectClass(gep->getSourceElementType()) != "eventfd_ctx")
                continue;
              StringRef root = "unknown";
              Value *base = gep->getPointerOperand()->stripPointerCasts();
              if (auto *load = dyn_cast<LoadInst>(base)) {
                auto *origin = dyn_cast<GetElementPtrInst>(
                    load->getPointerOperand()->stripPointerCasts());
                if (origin && objectClass(origin->getSourceElementType()) == "file" &&
                    origin->getNumIndices() == 2) {
                  if (auto *field = dyn_cast<ConstantInt>(origin->getOperand(2));
                      field && field->getZExtValue() == 4)
                    root = "native_file.private_data";
                }
              } else if (isa<Argument>(base)) root = "function_argument";
              else if (isa<CallBase>(base)) root = "call_result";
              roots << function->getName() << '\t';
              if (gep->getNumIndices() == 2)
                if (auto *field = dyn_cast<ConstantInt>(gep->getOperand(2)))
                  roots << field->getZExtValue();
              roots << '\t' << root << '\t';
              if (DebugLoc loc = instruction.getDebugLoc())
                roots << loc->getFilename() << ':' << loc.getLine();
              else roots << "<no-debug>";
              roots << '\n';
            }
          }
        }
      }
      SmallString<256> path(dir);
      sys::path::append(path, (unit + "-package.tsv").str());
      std::error_code error;
      raw_fd_ostream report(path, error, sys::fs::OF_None);
      if (!error) {
        report << "kind\tfunction\ttarget\tlocation\n";
        for (GlobalValue *global : selected) {
          auto *function = dyn_cast<Function>(global);
          if (!function) continue;
          report << "definition\t" << function->getName() << "\t-\t-\n";
          for (Instruction &instruction : instructions(function)) {
            auto *call = dyn_cast<CallBase>(&instruction);
            if (!call) continue;
            Function *callee = call->getCalledFunction();
            if (callee && (!callee->isDeclaration() || callee->isIntrinsic()))
              continue;
            report << (callee ? "external" : "indirect") << '\t'
                   << function->getName() << '\t'
                   << (callee ? callee->getName() : StringRef("<unknown>")) << '\t';
            if (DebugLoc loc = instruction.getDebugLoc())
              report << loc->getFilename() << ':' << loc.getLine();
            else report << "<no-debug>";
            report << '\n';
          }
        }
      }
    }
    errs() << "componentizer: package retains " << selected.size()
           << " definitions from " << module.getSourceFileName() << '\n';
    ExtractGVPass extract(selected, false, false);
    return extract.run(module, analyses);
  }
};
} // namespace

extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION, "z-componentizer", LLVM_VERSION_STRING,
          [](PassBuilder &builder) {
            builder.registerPipelineStartEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  passes.addPass(PipeInventory());
                });
            builder.registerOptimizerLastEPCallback(
                [](ModulePassManager &passes, OptimizationLevel) {
                  if (std::getenv("Z_COMPONENT_ARENA"))
                    passes.addPass(OwnedArenaPass());
                  if (std::getenv("Z_COMPONENT_IMPORTS"))
                    passes.addPass(ImportLoweringPass());
                  if (std::getenv("Z_COMPONENT_PACKAGE"))
                    passes.addPass(PipePackage());
                });
            builder.registerPipelineParsingCallback(
                [](StringRef name, ModulePassManager &passes,
                   ArrayRef<PassBuilder::PipelineElement>) {
                  if (name == "z-componentizer") passes.addPass(PipeInventory());
                  else if (name == "z-arena") passes.addPass(OwnedArenaPass());
                  else if (name == "z-imports") passes.addPass(ImportLoweringPass());
                  else if (name == "z-package") passes.addPass(PipePackage());
                  else return false;
                  return true;
                });
          }};
}
