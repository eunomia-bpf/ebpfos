// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../componentizer/native_import_names.h"
#include "../componentizer/native_set/kernel_symbol_addresses.h"
#include "../componentizer/native_set/native_symbol_relocations.h"
#include "../componentizer/idioms/constant_copy_bytes.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/IPO/ExtractGV.h"
#include <set>

namespace aot {
// A generated callee absent from native Linux is supplied by its retained
// compiler output. Close these dependencies before native import spelling;
// the verifier and JIT then see the actual bodies and ordinary call ABI.
inline bool linkSourceImports(llvm::Module &target, const llvm::json::Object *providers,
                              const std::set<std::string> &native,
                              bool *imported = nullptr, llvm::StringRef objectSource = {}) {
  using namespace llvm;
  auto *module = &target;
  ebpfos::native_set::normalizeNativeFunctionAddressNames(target);
  SMDiagnostic diagnostic;
  std::unique_ptr<Module> objects;
  if (!objectSource.empty()) {
    objects = parseIRFile(objectSource, diagnostic, target.getContext());
    if (!objects) { diagnostic.print("AOT source objects", errs()); return false; }
    // This is the same globals-only LLVM extraction used by the census.
    // Keep the original source file authoritative for the actual definition.
    std::vector<GlobalValue *> functions;
    for (Function &function : *objects) functions.push_back(&function);
    ModuleAnalysisManager analyses;
    ExtractGVPass(functions, true).run(*objects, analyses);
    bool definitions = false;
    for (GlobalValue &value : objects->global_values())
      definitions |= !isa<Function>(value) && !value.isDeclarationForLinker();
    if (!definitions) objects.reset();
  }
  if (!providers && !objects) return true;
  auto provider = [&](StringRef name) -> std::optional<StringRef> {
    if (objects)
      if (auto *value = objects->getNamedValue(name))
        if (!isa<Function>(value) && !value->isDeclarationForLinker()) return objectSource;
    return providers ? providers->getString(name) : std::nullopt;
  };
  std::set<std::string> attempted;
  bool progress = true;
  while (progress) {
    progress = false;
    SmallVector<std::string, 16> constants;
    for (GlobalVariable &global : module->globals())
      if (global.isDeclaration() && !global.use_empty() &&
          provider(global.getName()) &&
          !attempted.count(global.getName().str()))
        constants.push_back(global.getName().str());
    for (auto &name : constants) {
      attempted.insert(name);
      auto *declaration = module->getGlobalVariable(name, true);
      if (!declaration || !declaration->isDeclaration()) continue;
      auto source = parseIRFile(*provider(name), diagnostic, module->getContext());
      if (!source) { diagnostic.print("AOT source constants", errs()); return false; }
      auto *definition = source->getGlobalVariable(name, true);
      // Only the original LLVM definition can permit another allocation.
      // Named or mutable storage retains its ordinary native binding.
      if (!definition || !ebpfos::permitsConstantPoolCopy(*definition)) continue;
      // A constant provider supplies data, never native machine bodies or
      // compiler flags governing such bodies. Preserve address-significant
      // dependencies as declarations instead of copying their allocation.
      source->setModuleInlineAsm("");
      for (Function &function : *source) function.deleteBody();
      SmallVector<std::string, 16> copied;
      for (GlobalVariable &global : source->globals()) {
        if (!ebpfos::permitsConstantPoolCopy(global)) global.setInitializer(nullptr);
        else {
          copied.push_back(global.getName().str());
          if (auto *pending = module->getGlobalVariable(global.getName(), true))
            if (pending->isDeclaration()) pending->setSection(global.getSection());
        }
        global.setLinkage(GlobalValue::ExternalLinkage);
        global.setComdat(nullptr);
      }
      if (auto *flags = source->getModuleFlagsMetadata()) source->eraseNamedMetadata(flags);
      ebpfos::native_set::normalizeNativeFunctionAddressNames(*source);
      if (Linker::linkModules(*module, std::move(source), Linker::Flags::LinkOnlyNeeded))
        return false;
      auto *resolved = module->getGlobalVariable(name, true);
      if (!resolved || !resolved->hasInitializer()) return false;
      for (auto &constant : copied)
        if (auto *global = module->getGlobalVariable(constant, true))
          if (global->hasInitializer()) {
            global->setLinkage(GlobalValue::InternalLinkage);
            global->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);
          }
      if (imported) *imported = true;
      errs() << "linked source constant: " << name << '\n';
      progress = true;
    }
    SmallVector<std::string, 16> missing;
    for (Function &function : *module) {
      if (!function.isDeclaration() || function.isIntrinsic()) continue;
      auto name = function.getName().str();
      auto essential = ebpfos::nativeEssentialName(name).str();
      // A lifted assembly declaration names a C-callable view, even when
      // native ELF has the original entry with a different register ABI.
      // Its retained definition must close the call just like a generated
      // helper; importing the native entry would change the call contract.
      // A compiler-private convention also belongs in its caller. An ELF
      // spelling does not establish a native C interface: the native optimizer
      // can specialize its registers and omit its BTF FUNC entirely.
      bool privateABI = function.getCallingConv() != CallingConv::C ||
                        function.hasFnAttribute("ebpfos.asm.register-abi");
      if ((!native.count(name) || privateABI) &&
          (privateABI || !(function.getSection() == ".ksyms" && native.count(essential))) &&
          !attempted.count(name))
        missing.push_back(function.getName().str());
    }
    for (auto &name : missing) {
      attempted.insert(name);
      // One retained module can supply several pending declarations.
      // LinkOnlyNeeded may have resolved this one with an earlier callee.
      auto *declaration = module->getFunction(name);
      if (declaration && !declaration->isDeclaration()) continue;
      StringRef essential = name;
      auto path = provider(essential);
      if (!path) {
        essential = ebpfos::nativeEssentialName(name);
        path = provider(essential);
      }
      if (!path) continue;
      auto source = parseIRFile(*path, diagnostic, module->getContext());
      if (!source) { diagnostic.print("AOT source imports", errs()); return false; }
      // Import the C body without its provider's native machine assembly.
      // A BPF provider retains its own target assembly.
      if (!Triple(source->getTargetTriple()).isBPF())
        source->setModuleInlineAsm("");
      auto *definition = source->getFunction(essential);
      if (!definition || definition->isDeclaration() || !declaration ||
          !declaration->isDeclaration() ||
          definition->getFunctionType() != declaration->getFunctionType() ||
          definition->getCallingConv() != declaration->getCallingConv()) {
        errs() << "AOT pipeline bug: source import ABI differs: " << name << '\n';
        return false;
      }
      SmallVector<Function *, 4> callers;
      for (Function &function : *source)
        if (function.getName().starts_with("__wk_load_test")) callers.push_back(&function);
      for (Function *function : callers) {
        if (!function->use_empty()) return false;
        function->eraseFromParent();
      }
      if (auto *license = source->getNamedGlobal("__wk_license")) {
        if (!license->use_empty()) return false;
        license->eraseFromParent();
      }
      // The caller can retain unused source initializers as witnesses. A
      // composed callee's native storage declaration must not bind to such
      // a private copy merely because LLVM prefers a definition at link.
      for (GlobalVariable &global : source->globals()) {
        if (!global.isDeclaration() || global.getSection() != ".ksyms") continue;
        auto *witness = module->getGlobalVariable(global.getName(), true);
        if (!witness || !witness->hasInitializer()) continue;
        witness->setInitializer(nullptr);
        witness->setLinkage(global.getLinkage());
        witness->copyAttributesFrom(&global);
        witness->setComdat(nullptr);
        witness->clearMetadata();
        witness->copyMetadata(&global, 0);
      }
      if (name != essential) definition->setName(name);
      ebpfos::native_set::normalizeNativeFunctionAddressNames(*source);
      if (Linker::linkModules(*module, std::move(source), Linker::Flags::LinkOnlyNeeded))
        return false;
      auto *resolved = module->getFunction(name);
      if (!resolved || resolved->isDeclaration()) return false;
      if (imported) *imported = true;
      errs() << "linked census body: " << name << '\n';
      progress = true;
    }
  }
  // A retained provider may itself contain an older composed initializer.
  // Rebind newly reached Linux allocations after closing the entire body,
  // independent of the order in which provider modules are refreshed.
  // Source-permitted constant pools retain their existing copy semantics.
  auto storage = ebpfos::native_set::importNativeSymbolRelocations(
      target, nullptr, /*preserveConstantPools=*/true);
  if (imported && !storage.empty()) *imported = true;
  return !verifyModule(target, &errs());
}
}
