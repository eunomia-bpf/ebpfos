// SPDX-License-Identifier: GPL-2.0-only
// Recover data still named by a census result codec after ordinary LLVM DCE.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Bitcode/BitcodeReader.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/GlobalIFunc.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/IPO/StripSymbols.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <set>
using namespace llvm;

static bool names(StringRef text, std::set<std::string> &result) {
  while (!text.empty()) {
    if (text.consume_front("N;")) continue;
    if (text.consume_front("A")) {
      auto [index, rest] = text.split(';');
      unsigned value;
      if (!rest.data() || index.getAsInteger(10, value)) return false;
      text = rest;
      continue;
    }
    auto [number, rest] = text.split(':');
    uint64_t length, offset;
    if (!rest.data() || number.getAsInteger(10, length) || !length || length >= rest.size())
      return false;
    auto name = rest.take_front(length);
    rest = rest.drop_front(length);
    if (!rest.consume_front(":")) return false;
    auto [position, tail] = rest.split(';');
    if (!tail.data() || position.getAsInteger(10, offset)) return false;
    result.insert(name.str());
    text = tail;
  }
  return true;
}

static bool plainData(const Constant *value) {
  if (isa<ConstantInt, ConstantFP, ConstantDataSequential, ConstantAggregateZero,
          ConstantPointerNull>(value)) return true;
  if (!isa<ConstantArray, ConstantStruct, ConstantVector>(value)) return false;
  for (const Use &operand : value->operands())
    if (!plainData(cast<Constant>(operand.get()))) return false;
  return true;
}

int main(int argc, char **argv) {
  if (argc != 3) return 2;
  auto input = MemoryBuffer::getFile(argv[2]);
  auto parsed = input ? json::parse((*input)->getBuffer()) : Expected<json::Value>(
      createStringError(inconvertibleErrorCode(), "requests unavailable"));
  auto *requests = parsed ? parsed->getAsArray() : nullptr;
  if (!requests) return 2;
  std::set<std::string> requested;
  SMDiagnostic diagnostic;
  for (const json::Value &request : *requests) {
    auto *row = request.getAsObject();
    auto source = row ? row->getString("input") : std::nullopt;
    if (!source) return 2;
    LLVMContext context;
    auto unit = parseIRFile(*source, diagnostic, context);
    if (!unit) { diagnostic.print(argv[0], errs()); return 2; }
    for (Function &function : *unit) {
      auto marker = function.getFnAttribute("ebpfos.symbol.results");
      if (marker.isStringAttribute() && !names(marker.getValueAsString(), requested)) return 1;
    }
  }
  auto originalContext = std::make_unique<LLVMContext>();
  auto original = parseIRFile(argv[1], diagnostic, *originalContext);
  if (!original) { diagnostic.print(argv[0], errs()); return 2; }
  std::set<std::string> available, copyable;
  for (const std::string &name : requested)
    if (auto *global = original->getNamedGlobal(name)) {
      available.insert(name);
      if (global->hasInitializer() && global->isConstant() &&
          global->hasGlobalUnnamedAddr() && plainData(global->getInitializer()))
        copyable.insert(name);
    }
  // Keep a small data provider before opening further units. LLVM contexts
  // retain uniqued metadata even when their individual modules are released.
  for (Function &function : *original) function.dropAllReferences();
  for (GlobalVariable &global : original->globals())
    if (!available.count(global.getName().str())) global.dropAllReferences();
    else if (!copyable.count(global.getName().str())) global.setInitializer(nullptr);
  for (GlobalAlias &alias : original->aliases()) alias.dropAllReferences();
  while (!original->alias_empty()) original->alias_begin()->eraseFromParent();
  for (GlobalIFunc &indirect : original->ifuncs()) indirect.dropAllReferences();
  while (!original->ifunc_empty()) original->ifunc_begin()->eraseFromParent();
  original->getFunctionList().clear();
  for (auto it = original->global_begin(); it != original->global_end();) {
    GlobalVariable &global = *it++;
    if (!available.count(global.getName().str())) global.eraseFromParent();
    else {
      global.setLinkage(GlobalValue::ExternalLinkage);
      global.setVisibility(GlobalValue::DefaultVisibility);
      global.setComdat(nullptr);
      if (!global.hasInitializer()) {
        global.setSection(".ksyms");
        global.setDSOLocal(false);
      }
    }
  }
  original->setModuleInlineAsm("");
  for (auto it = original->named_metadata_begin(); it != original->named_metadata_end();) {
    NamedMDNode &node = *it++;
    if (node.getName() != "llvm.dbg.cu" && node.getName() != "llvm.module.flags")
      original->eraseNamedMetadata(&node);
  }
  if (auto *units = original->getNamedMetadata("llvm.dbg.cu"))
    for (MDNode *node : units->operands())
      if (auto *cu = dyn_cast<DICompileUnit>(node)) {
        cu->replaceEnumTypes(nullptr);cu->replaceRetainedTypes(nullptr);
        cu->replaceGlobalVariables(nullptr);cu->replaceImportedEntities(nullptr);
        cu->replaceMacros(nullptr);
      }
  ModuleAnalysisManager analyses;
  StripDeadDebugInfoPass().run(*original, analyses);
  SmallVector<char, 0> providerBytes;
  raw_svector_ostream providerStream(providerBytes);
  WriteBitcodeToFile(*original, providerStream);
  original.reset();originalContext.reset();
  for (const json::Value &request : *requests) {
    auto *row = request.getAsObject();
    auto source = row ? row->getString("input") : std::nullopt;
    auto output = row ? row->getString("output") : std::nullopt;
    if (!source || !output) return 2;
    LLVMContext context;
    auto unit = parseIRFile(*source, diagnostic, context);
    if (!unit) { diagnostic.print(argv[0], errs()); return 2; }
    std::set<std::string> requested;
    for (Function &function : *unit) {
      auto marker = function.getFnAttribute("ebpfos.symbol.results");
      if (marker.isStringAttribute() && !names(marker.getValueAsString(), requested)) return 1;
    }
    auto decoded = parseBitcodeFile(MemoryBufferRef(
        StringRef(providerBytes.data(), providerBytes.size()), "source constants"), context);
    if (!decoded) { consumeError(decoded.takeError()); return 1; }
    auto provider = std::move(*decoded);
    SmallVector<GlobalValue *, 16> retained;
    for (const std::string &name : requested) {
      if (unit->getNamedGlobal(name)) continue;
      auto *global = provider->getNamedGlobal(name);
      // Copyable data keeps its source bytes. Other objects are declarations
      // of their native allocation, resolved by the ordinary typed loader.
      if (!global) continue;
      auto *declaration = new GlobalVariable(*unit, global->getValueType(), global->isConstant(),
          GlobalValue::ExternalLinkage, nullptr, name, nullptr, global->getThreadLocalMode(),
          global->getAddressSpace());
      declaration->copyAttributesFrom(global);
      declaration->copyMetadata(global, 0);
      retained.push_back(declaration);
    }
    unsigned recovered = retained.size();
    if (recovered) {
      provider->setTargetTriple(unit->getTargetTriple());
      provider->setDataLayout(unit->getDataLayout());
      appendToCompilerUsed(*unit, retained);
      if (Linker::linkModules(*unit, std::move(provider), Linker::Flags::LinkOnlyNeeded)) return 1;
    }
    if (verifyModule(*unit, &errs())) return 1;
    std::error_code error;
    raw_fd_ostream stream(*output, error);
    if (error) return 2;
    WriteBitcodeToFile(*unit, stream);
    outs() << *source << '\t' << recovered << '\n';
    outs().flush();
  }
}
