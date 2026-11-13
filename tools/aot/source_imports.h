// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../componentizer/native_import_names.h"
#include "../componentizer/native_set/kernel_symbol_addresses.h"
#include "../componentizer/native_set/native_entry_convention.h"
#include "../componentizer/native_set/native_symbol_relocations.h"
#include "../componentizer/idioms/constant_copy_bytes.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/IPO/ExtractGV.h"
#include "llvm/Transforms/Utils/Local.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <algorithm>
#include <fstream>
#include <map>
#include <set>
#include <functional>

namespace aot {
// One register of an IR value type, compared across LLVM contexts.
inline bool sameRegister(llvm::Type *left, llvm::Type *right) {
  if (left->getTypeID()!=right->getTypeID()) return false;
  if (left->isPointerTy())
    return left->getPointerAddressSpace()==right->getPointerAddressSpace();
  if (left->isIntegerTy()) return left->getIntegerBitWidth()==right->getIntegerBitWidth();
  return left->isVoidTy() || left->isFloatingPointTy();
}
// The image optimizer can eliminate a source object whose only purpose was an
// unused native argument (for example a disabled lockdep key). Recover that
// same dead operand from the image's original source unit, not from a proposed
// replacement, readnone attributes, or the spelling/size of the object. Native
// storage that is read, compared, returned or escaped keeps its real binding.
inline bool discardUnusedNativeArguments(llvm::Module &module,
    const llvm::json::Object *providers, const std::set<std::string> &native) {
  using namespace llvm;
  auto *units=providers ? providers->getObject("units") : nullptr;
  auto root=providers ? providers->getString("source_root") : std::nullopt;
  if (!units || !root) return false;
  bool changed=false;
  SmallVector<WeakTrackingVH,16> dead;
  // Many declarations answer from one source unit, and a unit is tens of
  // megabytes. Parse each file once and keep it while it is being consulted;
  // the cache is bounded so a wide chain cannot retain the whole corpus. One
  // unit of the 830 MB pread chain has 192 declarations and grew about 0.7 GB
  // per second while every one of them re-parsed the same file (2026-11-12,
  // twice OOM-killed the container).
  struct SourceUnit { std::unique_ptr<LLVMContext> context; std::unique_ptr<Module> module; };
  std::map<std::string, SourceUnit> unitCache;
  constexpr size_t unitCacheLimit = 16;
  for (Function &function:module) {
    if (!function.isDeclaration() || function.isIntrinsic() || function.isVarArg() ||
        function.getCallingConv()!=CallingConv::C) continue;
    StringRef name=ebpfos::nativeImportTarget(function);
    if (!native.count(name.str())) continue;
    auto *unit=units->getArray(name);
    if (!unit || unit->empty() || !(*unit)[0].getAsString()) continue;
    SmallVector<CallBase *,8> calls;
    for (User *user:function.users())
      if (auto *call=dyn_cast<CallBase>(user);call &&
          call->getCalledFunction()==&function && !call->isMustTailCall() &&
          call->getCallingConv()==CallingConv::C &&
          call->getFunctionType()==function.getFunctionType()) calls.push_back(call);
    if (calls.empty()) continue;
    SmallString<256> path(*root);
    sys::path::append(path,*(*unit)[0].getAsString(),"source.bc");
    // Reading optional original IR must not add metadata kinds or identified
    // structs to the candidate's LLVMContext, even when no operand changes.
    // The unit keeps its own context, as before; only the number of parses
    // changes.
    auto cached = unitCache.find(path.str().str());
    if (cached == unitCache.end()) {
      if (unitCache.size() >= unitCacheLimit) unitCache.clear();
      SMDiagnostic parseError;
      auto context = std::make_unique<LLVMContext>();
      auto parsed = parseIRFile(path, parseError, *context);
      if (!parsed) continue; // Optional optimization, never an admission gate.
      cached = unitCache.emplace(path.str().str(),
                                 SourceUnit{std::move(context), std::move(parsed)}).first;
    }
    auto *definition=cached->second.module->getFunction(name);
    auto registerType=sameRegister;
    if (!definition || !definition->hasExactDefinition() || definition->isVarArg() ||
        definition->getCallingConv()!=function.getCallingConv() ||
        definition->arg_size()!=function.arg_size() ||
        !registerType(definition->getReturnType(),function.getReturnType())) continue;
    bool sameRegisters=true;
    for (unsigned i=0;i<function.arg_size();++i)
      sameRegisters &= registerType(definition->getArg(i)->getType(),function.getArg(i)->getType());
    if (!sameRegisters) continue;
    for (Argument &argument:definition->args()) {
      unsigned index=argument.getArgNo();
      if (!argument.getType()->isPointerTy() || !argument.use_empty()) continue;
      auto physical=[&](AttributeList attributes) {
        for (auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,
             Attribute::InAlloca,Attribute::Preallocated,Attribute::InReg,
             Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
          if (attributes.hasParamAttr(index,kind)) return true;
        return false;
      };
      if (physical(definition->getAttributes()) || physical(function.getAttributes())) continue;
      // Only these facts are needed past this point, and they belong to the
      // candidate module, so the parsed unit can be released now.
      SmallVector<unsigned, 8> unusedArguments;
      for (Argument &argument : definition->args())
        if (argument.getType()->isPointerTy() && argument.use_empty())
          unusedArguments.push_back(argument.getArgNo());
      bool conflict = false;
      for (unsigned index : unusedArguments) {
        for (CallBase *call : calls) {
          if (call->getAttributes().hasParamAttr(index, Attribute::ByVal) ||
              call->getAttributes().hasParamAttr(index, Attribute::ByRef) ||
              call->getAttributes().hasParamAttr(index, Attribute::StructRet) ||
              call->getAttributes().hasParamAttr(index, Attribute::InAlloca) ||
              call->getAttributes().hasParamAttr(index, Attribute::Preallocated) ||
              call->hasOperandBundles()) { conflict = true; break; }
        }
        if (conflict) break;
      }
      if (conflict) continue;
      for (CallBase *call:calls) {
        if (physical(call->getAttributes()) || call->hasOperandBundles()) continue;
        auto *value=call->getArgOperand(index);
        if (isa<ConstantPointerNull>(value)) continue;
        // Inferred call-site pointer promises must not turn the dead NULL
        // register into LLVM poison. The native body never observes the word.
        for (auto kind:{Attribute::NonNull,Attribute::Dereferenceable,
                        Attribute::DereferenceableOrNull,Attribute::Alignment}) {
          call->removeParamAttr(index,kind);
          function.removeParamAttr(index,kind);
        }
        call->setArgOperand(index,ConstantPointerNull::get(cast<PointerType>(value->getType())));
        if (isa<Instruction>(value)) dead.emplace_back(value);
        changed=true;
      }
    }
  }
  // With no operand change, preserve the original provider module exactly.
  // In particular, automatic and explicit provider tables must not differ
  // merely because one supplied optional original-source metadata.
  if (!changed) return false;
  for (auto &value:dead)
    if (auto *instruction=dyn_cast_or_null<Instruction>(value))
      RecursivelyDeleteTriviallyDeadInstructions(instruction);
  // Metadata-only source witnesses do not require a .ksyms relocation. Remove
  // declarations only after all executable/initializer uses have disappeared.
  for (GlobalVariable &global:make_early_inc_range(module.globals())) {
    global.removeDeadConstantUsers();
    if (global.isDeclaration() && global.use_empty() && global.getSection()==".ksyms")
      global.eraseFromParent();
  }
  return changed;
}
// Full LTO gives the image's internal functions fastcc. On x86-64 Linux
// fastcc assigns argument and return registers exactly as C does, so such a
// Native entry is a C entry when the image body keeps its complete source
// signature (NativeEntryConvention::sourceSignature: source arity, register
// types and argument bindings, a normal DWARF convention, at most six
// arguments) and the caller's declaration has the same registers. The body is
// the callee's Source unit, extracted from the Native linked IR before any
// lowering, read in its own context as for discarded native arguments.
inline bool nativeSourceEntry(llvm::Function &declaration, const llvm::json::Object *providers,
                              const std::set<std::string> &native) {
  using namespace llvm;
  auto name=declaration.getName().str();
  auto *units=providers ? providers->getObject("units") : nullptr;
  auto root=providers ? providers->getString("source_root") : std::nullopt;
  auto *unit=units ? units->getArray(name) : nullptr;
  // The native call binds the entry by its symbol name. A name LLVM made
  // unique ('.' and a number, never a C identifier) or one the ksym
  // convention reads as a flavor ('___', nativeEssentialName) resolves to no
  // kernel symbol at load, so that body stays with its callers.
  if (declaration.getCallingConv()!=CallingConv::Fast || declaration.isVarArg() ||
      declaration.hasFnAttribute("ebpfos.asm.register-abi") || !native.count(name) ||
      name.find('.')!=std::string::npos || ebpfos::nativeEssentialName(name)!=name ||
      !root || !unit || unit->empty() || !(*unit)[0].getAsString()) return false;
  SmallString<256> path(*root);
  sys::path::append(path,*(*unit)[0].getAsString(),"source.bc");
  LLVMContext originalContext;
  SMDiagnostic diagnostic;
  auto source=parseIRFile(path,diagnostic,originalContext);
  auto *definition=source ? source->getFunction(name) : nullptr;
  if (!definition || definition->isDeclaration() || !definition->hasExactDefinition() ||
      (definition->getCallingConv()!=CallingConv::Fast &&
       definition->getCallingConv()!=CallingConv::C) ||
      definition->arg_size()!=declaration.arg_size() ||
      !sameRegister(definition->getReturnType(),declaration.getReturnType()) ||
      !ebpfos::native_set::NativeEntryConvention::sourceSignature(*definition)) return false;
  // The caller extends a narrow register only as its declaration says; the
  // image body reads it as its own definition says.
  auto extension=[](AttributeList attributes,unsigned index) {
    return std::make_pair(attributes.hasAttributeAtIndex(index,Attribute::ZExt),
                          attributes.hasAttributeAtIndex(index,Attribute::SExt));
  };
  if (extension(definition->getAttributes(),AttributeList::ReturnIndex)!=
      extension(declaration.getAttributes(),AttributeList::ReturnIndex)) return false;
  for (unsigned i=0;i<declaration.arg_size();++i)
    if (!sameRegister(definition->getArg(i)->getType(),declaration.getArg(i)->getType()) ||
        extension(definition->getAttributes(),AttributeList::FirstArgIndex+i)!=
        extension(declaration.getAttributes(),AttributeList::FirstArgIndex+i)) return false;
  return true;
}
// A generated callee absent from native Linux is supplied by its retained
// compiler output. Close these dependencies before native import spelling;
// the verifier and JIT then see the actual bodies and ordinary call ABI.
inline bool linkSourceImports(llvm::Module &target, const llvm::json::Object *providers,
                              const std::set<std::string> &native,
                              bool *imported = nullptr, llvm::StringRef objectSource = {},
                              std::function<std::unique_ptr<llvm::Module>(llvm::StringRef,
                                  llvm::StringRef)> loadProvider = {}) {
  using namespace llvm;
  auto *module = &target;
  ebpfos::native_set::normalizeNativeFunctionAddressNames(target);
  SMDiagnostic diagnostic;
  std::unique_ptr<Module> objects;
  auto literal = [](const GlobalVariable &value) {
    auto *array = dyn_cast<ArrayType>(value.getValueType());
    return array && array->getElementType()->isIntegerTy(8) &&
           ebpfos::permitsConstantPoolCopy(value);
  };
  auto link = [&](std::unique_ptr<Module> source) {
    // A provider's private initializer and a caller's native declaration can
    // denote the same original allocation. Reuse the existing native binding
    // before LLVM renames a local definition to avoid the collision. Otherwise
    // an asm operand can acquire a compiler-local suffix that kallsyms cannot
    // resolve. Only the original source's identical initializer permits this
    // substitution: a replacement's changed literal stays private even when
    // its local spelling happens to collide. The opposite direction keeps a retained caller witness
    // from replacing the provider's native storage with a private copy.
    auto bind = [](GlobalVariable &copy, const GlobalVariable &binding) {
      copy.setInitializer(nullptr);
      copy.setLinkage(binding.getLinkage());
      copy.copyAttributesFrom(&binding);
      copy.setComdat(nullptr);
      copy.clearMetadata();
      copy.copyMetadata(&binding, 0);
    };
    for (GlobalVariable &global : source->globals()) {
      auto *here = module->getGlobalVariable(global.getName(), true);
      if (!here) continue;
      auto *original = objects ? objects->getGlobalVariable(global.getName(), true) : nullptr;
      // An imported private literal owns its initializer. Its earlier opaque
      // .ksyms declaration is not a resident kernel allocation to bind to.
      if (here->isDeclaration() && here->getSection() == ".ksyms" && literal(global)) {
        here->setSection("");
        continue;
      }
      if (here->isDeclaration() && here->getSection() == ".ksyms" &&
          ebpfos::permitsConstantPoolCopy(global) && original && original->hasInitializer() &&
          original->getInitializer() == global.getInitializer())
        bind(global, *here);
      else if (global.isDeclaration() && global.getSection() == ".ksyms" &&
               here->hasInitializer() && !literal(*here))
        bind(*here, global);
    }
    return !Linker::linkModules(*module, std::move(source), Linker::Flags::LinkOnlyNeeded);
  };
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
  auto provider = [&](StringRef name) -> std::optional<std::string> {
    if (objects)
      if (auto *value = objects->getNamedValue(name))
        if (!isa<Function>(value) && !value->isDeclarationForLinker()) return objectSource.str();
    if (!providers) return std::nullopt;
    if (auto *units = providers->getObject("units"))
      if (auto *unit = units->getArray(name)) {
        SmallString<256> path(*providers->getString("source_root"));
        sys::path::append(path, *(*unit)[0].getAsString(), "lowered.bc");
        return path.str().str();
      }
    if (auto path = providers->getString(name)) return path->str();
    return std::nullopt;
  };
  struct PendingImport {
    bool constant;
    std::string name, essential;
    std::optional<std::string> path;
  };
  std::set<std::string> attempted;
  std::map<std::string, bool> sourceEntries;
  // Once, before the import rounds. The scan parses one source unit per
  // unmatched declaration, so running it on every round re-parsed every one
  // of them again; a unit of the 830 MB pread chain grew about 0.7 GB per
  // second and reached 24 GB before it was killed (2026-11-12).
  if (discardUnusedNativeArguments(target,providers,native)) {
    if (imported) *imported=true;
  }
  bool progress = true;
  while (progress) {
    progress = false;
    SmallVector<PendingImport, 16> pending;
    for (GlobalVariable &global : module->globals()) {
      auto name = global.getName().str();
      if (global.getSection() == ".ksyms") {
        auto *original = objects ? objects->getGlobalVariable(name, true) : nullptr;
        if (!original || !literal(*original)) continue;
        // The original object, not the address-only declaration, supplies
        // copy permission and the full byte-array allocation.
        global.setSection("");
      }
      // A bound kernel object already has its allocation and optional typed
      // view. Offering its x86 initializer as a constant provider can replace
      // that view with an address-only declaration during the merge.
      if (!global.isDeclaration() ||
          global.use_empty() || attempted.count(name)) continue;
      if (auto path = provider(name)) pending.push_back({true, name, name, path});
    }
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
      // The image optimizer's fastcc on a body that keeps its C source
      // signature is a C entry (nativeSourceEntry): the call takes the
      // ordinary native import, like any C-convention Native entry. Only
      // direct calls name it; an address use keeps the old rule. The change
      // counts as an import, so a refreshed package is written again.
      if (privateABI && function.getCallingConv() == CallingConv::Fast &&
          !function.hasFnAttribute("ebpfos.asm.register-abi") &&
          all_of(function.uses(), [](Use &use) {
            auto *call = dyn_cast<CallBase>(use.getUser());
            return call && &use == &call->getCalledOperandUse();
          })) {
        auto [cached, fresh] = sourceEntries.try_emplace(name, false);
        if (fresh) cached->second = nativeSourceEntry(function, providers, native);
        if (cached->second) {
          for (User *user : function.users())
            if (auto *call = dyn_cast<CallBase>(user);
                call && call->getCalledOperand() == &function &&
                call->getCallingConv() == CallingConv::Fast)
              call->setCallingConv(CallingConv::C);
          function.setCallingConv(CallingConv::C);
          privateABI = false;
          if (imported) *imported = true;
        }
      }
      if ((!native.count(name) || privateABI) &&
          (privateABI || !(function.getSection() == ".ksyms" && native.count(essential))) &&
          !attempted.count(name)) {
        auto body = name;
        auto path = provider(body);
        if (!path) {
          body = essential;
          path = provider(body);
        }
        pending.push_back({false, name, body, path});
      }
    }
    // Group by provider file and link each file once. A file answers several
    // names (this chain's unit has 636 external names from 80 files, offered
    // as 1,088 imports), and every link merges that file's whole type graph
    // into the target's context, where LLVM keeps it. Linking once per file
    // is the same modules, offered in the order that pays for each graph
    // once. Order within a file is kept, because a later name can depend on
    // an earlier one having been resolved.
    std::stable_sort(pending.begin(), pending.end(),
                     [](const PendingImport &a, const PendingImport &b) {
                       return (a.path ? *a.path : std::string()) <
                              (b.path ? *b.path : std::string());
                     });
    // Constants from one file are linked together, once. The candidate
    // declares 444 external constants in this chain and each of them linked
    // the same 1,558-global source module, so its type graph entered the
    // candidate's context 444 times (measured: 6.1 GB and a segfault). Name
    // every wanted constant on one link instead. The set is removed from
    // `pending` before the per-item loop runs, so the loop skips them.
    {
      std::map<std::string, std::vector<const PendingImport *>> byFile;
      for (auto &item : pending)
        if (item.constant && item.path) byFile[*item.path].push_back(&item);
      for (auto &[path, items] : byFile) {
        bool any = false;
        for (auto *item : items) {
          auto *declaration = module->getGlobalVariable(item->name, true);
          if (declaration && declaration->isDeclaration()) { any = true; break; }
        }
        if (!any) continue;
        std::unique_ptr<Module> source;
        if (objects && path == objectSource) {
          source = CloneModule(*objects);
          source->setModuleIdentifier(objects->getModuleIdentifier());
        } else {
          source = parseIRFile(path, diagnostic, module->getContext());
        }
        if (!source) continue;
        source->setModuleInlineAsm("");
        std::set<std::string> wanted;
        for (auto *item : items) {
          if (source->getGlobalVariable(item->name, true)) wanted.insert(item->name);
          else if (source->getGlobalVariable(item->essential, true)) wanted.insert(item->essential);
        }
        // Keep the constants this link wants and the definitions they carry;
        // everything else in the file is irrelevant to it.
        for (GlobalVariable &global : make_early_inc_range(source->globals()))
          if (!wanted.count(global.getName().str()) && !global.getName().starts_with("llvm.") &&
              !ebpfos::permitsConstantPoolCopy(global))
            global.setInitializer(nullptr);
        for (Function &function : *source) function.deleteBody();
        if (auto *flags = source->getModuleFlagsMetadata()) source->eraseNamedMetadata(flags);
        if (!link(std::move(source)))
          return false;
        for (auto *item : items) {
          attempted.insert(item->name);
          // Only a constant the predicate permits may become a private copy.
          // Kernel data (a .ksyms binding, a linker-range object, a weak_odr
          // shared definition) keeps its external binding, so the version
          // reads the running kernel's object rather than a snapshot.
          if (auto *here = module->getGlobalVariable(item->name, true)) {
            // A byte-array literal keeps its own definition: it is copied, not
            // bound. Only a structured kernel object becomes a declaration.
            auto *literal = dyn_cast<ArrayType>(here->getValueType());
            const bool literalBytes = literal && literal->getElementType()->isIntegerTy(8);
            if (!literalBytes && !ebpfos::permitsConstantPoolCopy(*here)) {
              // Kernel data: the link brought the provider's definition
              // across, so drop it and leave the candidate's declaration to
              // bind the running kernel's object.
              if (here->hasInitializer()) here->setInitializer(nullptr);
              here->setLinkage(GlobalValue::ExternalLinkage);
            } else if (here->hasInitializer()) {
              here->setLinkage(GlobalValue::InternalLinkage);
              here->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);
            }
          }
        }
        if (imported) *imported = true;
      }
      pending.erase(std::remove_if(pending.begin(), pending.end(),
                                   [](const PendingImport &item) { return item.constant; }),
                    pending.end());
    }
    size_t itemIndex = 0;
    for (auto &item : pending) {
      auto &name = item.name;
      if (getenv("EBPFOS_IMPORT_TRACE") && ++itemIndex % 50 == 0) {
        std::ifstream status("/proc/self/status");
        std::string rss;
        for (std::string line; std::getline(status, line);)
          if (line.rfind("VmRSS:", 0) == 0) rss = line.substr(6);
        errs() << "IMPORT " << itemIndex << "/" << pending.size() << " rss=" << rss
               << (item.constant ? " const" : " body") << ' ' << name << '\n';
      }
      attempted.insert(name);
      // Earlier providers can already resolve or remove a pending external.
      if (item.constant) {
        auto *declaration = module->getGlobalVariable(name, true);
        if (!declaration || !declaration->isDeclaration()) continue;
      } else {
        auto *declaration = module->getFunction(name);
        if (!declaration || !declaration->isDeclaration()) continue;
      }
      if (!item.path) continue;
      // The source-objects module is already parsed and already reduced to
      // this file's globals. Re-parsing it per import re-reads 22.6 MB of
      // bitcode into 112 MB of IR for every constant that file answers, which
      // took one unit of the pread chain from 465 MB to 5 GB between import
      // 100 and 150 and on to bad_alloc (traced 2026-11-12). Clone what is
      // already in memory instead.
      std::unique_ptr<Module> source;
      if (loadProvider && !item.constant) {
        source = loadProvider(*item.path, item.essential);
      } else if (objects && *item.path == objectSource) {
        source = CloneModule(*objects);
        source->setModuleIdentifier(objects->getModuleIdentifier());
      } else {
        source = parseIRFile(*item.path, diagnostic, module->getContext());
      }
      if (!source) {
        diagnostic.print(item.constant ? "AOT source constants" : "AOT source imports", errs());
        return false;
      }
      // Data imports carry no machine bodies. Function imports retain BPF
      // module assembly, while a native provider's assembly stays native.
      if (item.constant || !Triple(source->getTargetTriple()).isBPF())
        source->setModuleInlineAsm("");
      SmallVector<std::string, 16> copied;
      if (item.constant) {
        auto *definition = source->getGlobalVariable(name, true);
        // Only the original LLVM definition can permit another allocation.
        // Named or mutable storage retains its ordinary native binding, so its
        // initializer is dropped here: an offered constant that is kernel data
        // (`.ksyms`, a linker range, `weak_odr`) leaves the candidate's own
        // declaration in place instead of binding a snapshot of it.
        if (!definition || !ebpfos::permitsConstantPoolCopy(*definition)) {
          // Strip the provider's definition so the candidate's own
          // declaration is what remains after the link: kernel data keeps its
          // native binding. The unit is cached and shared, so this is set
          // again on every visit rather than only once.
          if (definition) definition->setInitializer(nullptr);
          if (!definition) continue;
          for (Function &function : *source) function.deleteBody();
          for (GlobalVariable &global : make_early_inc_range(source->globals()))
            if (global.getName() != name && !global.getName().starts_with("llvm.") &&
                ebpfos::permitsConstantPoolCopy(global))
              global.setInitializer(nullptr);
          if (auto *flags = source->getModuleFlagsMetadata()) source->eraseNamedMetadata(flags);
          if (!link(std::move(source)))
            return false;
          continue;
        }
        // A constant provider supplies data, never native machine bodies or
        // compiler flags governing such bodies. Preserve address-significant
        // dependencies as declarations instead of copying their allocation.
        for (Function &function : *source) function.deleteBody();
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
        // A source unit is tens of megabytes and every constant of it is
        // offered once per referencing name, so the linker would accumulate
        // the unit's whole type graph for each constant. Only the copied
        // constants are needed from here; drop every other global first, so
        // LinkOnlyNeeded has almost nothing to carry across. That graph,
        // retained once per constant, is what grew a unit of the 830 MB pread
        // chain by about 0.1 GB per second to 24 GB (2026-11-12).
        {
          std::set<std::string> wanted(copied.begin(), copied.end());
          for (GlobalVariable &global : make_early_inc_range(source->globals()))
            if (!wanted.count(global.getName().str()) &&
                !global.getName().starts_with("llvm."))
              global.eraseFromParent();
        }
        if (auto *flags = source->getModuleFlagsMetadata()) source->eraseNamedMetadata(flags);
      } else {
        auto *declaration = module->getFunction(name);
        StringRef essential = item.essential;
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
        if (name != essential) definition->setName(name);
      }
      ebpfos::native_set::normalizeNativeFunctionAddressNames(*source);
      if (!link(std::move(source)))
        return false;
      if (item.constant) {
        auto *resolved = module->getGlobalVariable(name, true);
        if (!resolved || !resolved->hasInitializer()) return false;
        for (auto &constant : copied)
          if (auto *global = module->getGlobalVariable(constant, true))
            if (global->hasInitializer()) {
              global->setLinkage(GlobalValue::InternalLinkage);
              global->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);
            }
      } else {
        auto *resolved = module->getFunction(name);
        if (!resolved || resolved->isDeclaration()) return false;
      }
      if (imported) *imported = true;
      errs() << (item.constant ? "linked source constant: " : "linked census body: ") << name << '\n';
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
