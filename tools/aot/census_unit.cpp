// SPDX-License-Identifier: GPL-2.0-only
// Prepare an already lowered census unit for build-time admission and export.
#include "../componentizer/whole_kernel/trusted_entry.h"
#include "../componentizer/whole_kernel/btf_function_names.h"
#include "../componentizer/debug_linkage.h"
#include "../componentizer/sections/native_sections.h"
#include "../componentizer/native_import_names.h"
#include "native_cursor_abi.h"
#include "../componentizer/btf/type_names.h"
#include "../componentizer/component_link/cpu_coordinates.h"
#include "../componentizer/plan/koperation_rebind.h"
#include "native_result_abi.h"
#include "native_symbol_abi.h"
#include "source_imports.h"
#include "../componentizer/btf/source_bindings.h"
#include "../componentizer/component_link/private_subprograms.h"
#include "../componentizer/component_link/parameter_debug.h"
#include "../componentizer/native_set/kernel_symbol_addresses.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Bitcode/BitcodeReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/CodeGen.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/IPO/StripSymbols.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <set>
#include <fstream>

using namespace llvm;

// Actual imported Source units are make dependencies of this package. Keep
// this in the importer, which already decides private/native call boundaries.
static std::set<std::string> providerUnitsRead;

// The native source's PIC setting still applies when its BPF body is linked
// into an image. In particular, startup C runs before virtual addresses work.
// Carry this code-generation property through BTF, independently of its tier.
static void setFunctionTag(Function &function, StringRef value, bool present,
                           StringRef replacePrefix = {}) {
  Module &module = *function.getParent();
  auto *scope = function.getSubprogram();
  if (function.isDeclaration() || !scope) return;
  SmallVector<Metadata *, 8> annotations;
  bool found = false;
  bool replaced = false;
  // BTF declaration tags are metadata tuples, not DINodes. Retained load
  // modules already carry them when their physical ABI is packaged again.
  if (auto *raw = dyn_cast_or_null<MDTuple>(scope->getRawAnnotations()))
    for (const MDOperand &annotation : raw->operands()) {
      auto *pair = dyn_cast_or_null<MDTuple>(annotation.get());
      auto *kind = pair && pair->getNumOperands() == 2 ?
          dyn_cast<MDString>(pair->getOperand(0)) : nullptr;
      auto *text = kind ? dyn_cast<MDString>(pair->getOperand(1)) : nullptr;
      if (kind && kind->getString() == "btf_decl_tag" && text &&
          !replacePrefix.empty() && text->getString().starts_with(replacePrefix) &&
          text->getString() != value) {
        replaced = true;
        continue;
      }
      if (kind && kind->getString() == "btf_decl_tag" && text && text->getString() == value) {
        found = true;
        if (!present) continue;
      }
      annotations.push_back(annotation.get());
    }
  if (present == found && !replaced) return;
  auto *tag = MDTuple::get(module.getContext(), {
      MDString::get(module.getContext(), "btf_decl_tag"),
      MDString::get(module.getContext(), value)});
  if (present) annotations.push_back(tag);
  auto *revised = DISubprogram::getDistinct(module.getContext(),
      scope->getScope(), scope->getName(), scope->getLinkageName(), scope->getFile(),
      scope->getLine(), scope->getType(), scope->getScopeLine(), scope->getContainingType(),
      scope->getVirtualIndex(), scope->getThisAdjustment(), scope->getFlags(),
      scope->getSPFlags(), scope->getUnit(), scope->getTemplateParams(),
      scope->getDeclaration(), nullptr, scope->getThrownTypes(),
      MDTuple::get(module.getContext(), annotations), scope->getTargetFuncName());
  ebpfos::rebaseDebugSubprogram(function, revised);
}

static void retainPositionIndependence(Module &module) {
  const bool pic = module.getPICLevel() != PICLevel::NotPIC;
  const bool kernel = module.getCodeModel() == CodeModel::Kernel;
  for (Function &function : module) {
    if (pic) setFunctionTag(function, "aot:pic", true);
    if (kernel) setFunctionTag(function, "aot:kernel-code-model", true);
  }
}

// A lifted register function is a C-callable view of assembly. Its C callers
// must keep that view, rather than silently replacing the assembly entry's
// different input/result registers. Native entry emission remains a JIT
// decision; no compiled view or component is refused by this packager.
static Function *retainRegisterEntries(Module &module, Function &root, bool nativeEntry) {
  SmallVector<Function *, 16> functions;
  for (Function &function : module) functions.push_back(&function);
  Function *entry = &root;
  for (Function *function : functions) {
    if (function->isDeclaration() || !function->hasFnAttribute("ebpfos.asm.register-abi")) continue;
    if (function->hasFnAttribute("ebpfos.asm.native-entry")) {
      setFunctionTag(*function, "aot:native-register-entry", true);
      continue;
    }
    setFunctionTag(*function, "aot:native-register-entry", false);
    std::string original = function->getName().str();
    if ((function != &root || nativeEntry) &&
        !function->getName().starts_with("__ebpfos_asm_view_"))
      function->setName("__ebpfos_asm_view_" + function->getName());
    if (function == &root && nativeEntry) {
      // Two entry conventions share the same source body. Clone the IR,
      // rather than adding a forwarding call on either execution path.
      ValueToValueMapTy mapping;
      entry = CloneFunction(function, mapping);
      entry->setName(original);
      entry->setLinkage(GlobalValue::ExternalLinkage);
      entry->addFnAttr("ebpfos.asm.native-entry");
      setFunctionTag(*entry, "aot:native-register-entry", true);
    }
  }
  return entry;
}

// The root and an imported Source provider use exactly the same packaging.
// Providers are prepared in memory only when a caller actually needs them.
static std::unique_ptr<Module> packageModule(std::unique_ptr<Module> module,
    StringRef function, bool nativeEntry, StringRef nativeSection,
    const std::set<std::string> &native, StringRef objectSource,
    const json::Object *providers, bool refreshImports = false, bool *unchanged = nullptr, ebpfos::TypeNames *types = nullptr) {
  bool rebound = false;
  if (types) {
    auto operations=koperation_data::bindModuleKoperations(*module,types->nativeImage());
    if (!operations) return nullptr;
    rebound=*operations;
    rebound=ebpfos::component_link::bindCpuCoordinates(*module,types->nativeImage()) || rebound;
  }
  rebound = (types && ebpfos::typeNames(*module,*types,true)) || rebound;
  auto *root = module->getFunction(function);
  // A retained admission object can supply already compiled callees. Its old
  // build-only caller is regenerated after all physical ABI restoration.
  SmallVector<Function *, 4> admissionCallers;
  for (Function &function : *module)
    if (function.getName().starts_with("__wk_load_test")) admissionCallers.push_back(&function);
  for (Function *function : admissionCallers) {
    if (!function->use_empty()) return nullptr;
    function->eraseFromParent();
  }
  SmallVector<Function *, 16> functions;
  for (Function &function : *module) functions.push_back(&function);
  for (Function *function : functions)
    if (!aot::restoreCursorResult(*function)) {
      errs() << "unrestored native cursor ABI: " << function->getName() << '\n';
      return nullptr;
    }
  functions.clear();
  for (Function &function : *module) functions.push_back(&function);
  for (Function *function : functions)
    if (!aot::restoreIntegerResult(*function)) {
      errs() << "unrestored native aggregate result ABI: " << function->getName() << '\n';
      return nullptr;
    }
  functions.clear();
  for (Function &function : *module) functions.push_back(&function);
  for (Function *function : functions)
    if (!aot::restoreSymbolResult(*function)) {
      errs() << "unrestored native finite pointer result ABI: " << function->getName() << '\n';
      return nullptr;
    }
  root = module->getFunction(function);
  bool imported = false;
  // Every provider is parsed into a context of its own, and the linker takes
  // what it needs into the target's context. Parsing into the target's
  // context retained each provider's whole type and metadata graph there for
  // the life of the call: a unit with 1,088 pending imports grew about 0.1 GB
  // per second to 24 GB and was OOM-killing the container (2026-11-12). The
  // context lives as long as the module the caller receives, so a clone is
  // taken into the target's context here, before returning.
  auto loadProvider = [&](StringRef path, StringRef name) -> std::unique_ptr<Module> {
    auto *units = providers ? providers->getObject("units") : nullptr;
    auto *unit = units ? units->getArray(name) : nullptr;
    if (unit) providerUnitsRead.insert((*unit)[0].getAsString()->str());
    SMDiagnostic diagnostic;
    LLVMContext providerContext;
    auto source = parseIRFile(path, diagnostic, providerContext);
    if (!source) { diagnostic.print("AOT source provider", errs()); return nullptr; }
    if (!unit) {
      if (types) {
        if (!koperation_data::bindModuleKoperations(*source,types->nativeImage())) return nullptr;
        ebpfos::component_link::bindCpuCoordinates(*source,types->nativeImage());
        ebpfos::typeNames(*source,*types,true);
      }
    } else {
      SmallString<256> original(*providers->getString("source_root"));
      sys::path::append(original, *(*unit)[0].getAsString(), "source.bc");
      auto section = (*unit)[1].getAsString();
      source = packageModule(std::move(source), name, bool(section), section.value_or(""),
                           native, sys::fs::exists(original) ? StringRef(original) : StringRef(),
                           nullptr, false, nullptr, types);
    }
    auto packaged = std::move(source);
    if (!packaged) return nullptr;
    // CloneModule retains the original LLVMContext. Move through bitcode
    // into the target context before releasing the provider's types and
    // metadata; otherwise even getFunction() reads a destroyed context.
    SmallVector<char, 0> bytes;
    raw_svector_ostream encoded(bytes);
    WriteBitcodeToFile(*packaged, encoded);
    auto moved = parseBitcodeFile(MemoryBufferRef(StringRef(bytes.data(), bytes.size()),
                                 packaged->getModuleIdentifier()), module->getContext());
    if (!moved) {
      logAllUnhandledErrors(moved.takeError(), errs(), "AOT source provider: ");
      return nullptr;
    }
    (*moved)->setModuleIdentifier(packaged->getModuleIdentifier());
    packaged.reset();
    return std::move(*moved);
  };
  if (!aot::linkSourceImports(*module, providers, native, &imported, objectSource,
                              loadProvider)) return nullptr;
  if (refreshImports && !imported && !rebound) {
    *unchanged = true;
    return module;
  }
  retainPositionIndependence(*module);
  root = retainRegisterEntries(*module, *root, nativeEntry);
  if (nativeEntry && !nativeSection.empty() && !root->hasFnAttribute(ebpfos::NativeSection))
    root->addFnAttr(ebpfos::NativeSection, nativeSection);
  // New inputs carry their source attribute through extraction. Older retained
  // IR can still supply an explicit section before load packaging clears it.
  for (Function &function : *module)
    if (!function.isDeclaration() && function.hasSection() && function.getSection() != ".text" &&
        !function.hasFnAttribute(ebpfos::NativeSection))
      function.addFnAttr(ebpfos::NativeSection, function.getSection());
  ebpfos::emitNativeSections(*module);
  // The census has already lowered the body. These changes describe its
  // existing native boundaries; no optimization or source rewrite is run.
  for (Function &function : *module) {
    if (function.isIntrinsic()) continue;
    if (!function.isDeclaration()) {
      function.setSection(".text");
      function.setVisibility(GlobalValue::DefaultVisibility);
      if (&function == root) function.setLinkage(GlobalValue::ExternalLinkage);
      // BTF emission needs a described definition as well as its externs.
      // Reuse the physical ABI writer when no source debug record exists.
      // Retained units can still carry the pre-IPO source formal list.
      // Extraction exports roots, so accept complete whole-value bindings
      // through the shared projector before describing the physical BPF ABI.
      component_link::normalizePrivateParameters(function, nullptr, true);
      component_link::describePrivateSubprogram(function);
      ebpfos::normalizeDebugLinkage(function);
    } else {
      function.setSection(".ksyms");
      function.setDSOLocal(false);
      function.setVisibility(GlobalValue::DefaultVisibility);
      // A fixed-arity clone of a kernel static-call target carries the arity
      // in its ELF name. libbpf resolves each `.ksyms` extern through BTF by
      // its ELF name, so the clone keeps that name in its own BTF row; only
      // the native binding tag names the kernel symbol it denotes. Renaming
      // the clone to the base collapsed two externs into one BTF name and
      // left the `.arityN` symbol without a row: 89 loads refused in the
      // 03-filesystems export, "failed to find BTF for extern ...arityN".
      StringRef spelling = function.getName();
      std::string base = spelling.str();
      bool clone = false;
      if (auto mark = spelling.rfind(".arity"); mark != StringRef::npos &&
          mark + 6 < spelling.size() && llvm::all_of(spelling.drop_front(mark + 6),
              [](char c) { return c >= '0' && c <= '9'; })) {
        base = spelling.take_front(mark).str();
        clone = true;
      }
      auto name = clone ? spelling.str()
          : ebpfos::nativeImportName(*module, base, function.getFunctionType());
      // Native LTO may give a declaration a qualified LLVM symbol while its
      // source debug name stays unqualified. BTF externs must use the ELF
      // spelling even when no LLVM rename was needed. Keep the independently
      // recorded native target, including ordinary user flavor semantics.
      ebpfos::renameNativeImport(function, name,
          clone ? llvm::StringRef(base) : ebpfos::nativeImportTarget(function));
    }
  }
  SmallVector<Function *, 1> nativeDefinitions;
  if (nativeEntry) nativeDefinitions.push_back(root);
  ebpfos::native_set::importNativeFunctionAddresses(*module,nativeDefinitions);
  for (Function &function : *module)
    if (!function.isIntrinsic() && function.isDeclaration() && !function.use_empty() &&
        component_link::describePrivateSubprogram(function, true))
      ebpfos::renameNativeImport(function, function.getName(), ebpfos::nativeImportTarget(function));
  wk::appendTrustedEntry(*module, *root, ("component/" + root->getName()).str(), "");
  // Native Kbuild already retains boot registrations and their storage. A
  // build-only admission object needs only operands reached from its bodies;
  // llvm.used is linker retention, not an observable source address use.
  for (StringRef name : {"llvm.used", "llvm.compiler.used"})
    if (auto *retention = module->getNamedGlobal(name)) retention->eraseFromParent();
  SmallVector<Constant *, 32> pending;
  SmallPtrSet<Constant *, 32> reached;
  for (Function &function : *module)
    for (BasicBlock &block : function)
      for (Instruction &instruction : block)
        for (Value *operand : instruction.operands())
          if (auto *constant = dyn_cast<Constant>(operand)) pending.push_back(constant);
  while (!pending.empty()) {
    Constant *value = pending.pop_back_val();
    if (!reached.insert(value).second) continue;
    if (isa<Function>(value)) continue;
    for (Value *operand : value->operands())
      if (auto *constant = dyn_cast<Constant>(operand)) pending.push_back(constant);
  }
  for (GlobalVariable &global : module->globals())
    if (global.hasInitializer() && !global.hasAppendingLinkage() &&
        global.getName() != "__wk_license" && !reached.contains(&global)) {
      global.setLinkage(GlobalValue::InternalLinkage);
      global.setComdat(nullptr);
    }
  ModuleAnalysisManager analyses;
  GlobalDCEPass().run(*module, analyses);
  if (auto *units = module->getNamedMetadata("llvm.dbg.cu"))
    for (MDNode *node : units->operands())
      if (auto *unit = dyn_cast<DICompileUnit>(node)) {
        unit->replaceEnumTypes(nullptr);
        unit->replaceRetainedTypes(nullptr);
        unit->replaceGlobalVariables(nullptr);
        unit->replaceImportedEntities(nullptr);
        unit->replaceMacros(nullptr);
      }
  StripDeadDebugInfoPass().run(*module, analyses);
  wk::nameBtfFunctions(*module, true);
  wk::distinctBtfFunctions(*module);
  // The upstream JIT reads the source placement itself; the host collector
  // must not be the first place where an init body acquires its lifetime.
  // Name generated BTF functions first so outlined helpers carry it too.
  for (Function &function : *module)
    if (!function.isDeclaration() && function.hasFnAttribute(ebpfos::NativeSection))
      setFunctionTag(function, "aot:section:" + ebpfos::nativeBodySection(
          function.getFnAttribute(ebpfos::NativeSection).getValueAsString(),
          function.getName()), true, "aot:section:");
  std::vector<std::pair<std::string,std::string>> origins;
  for (Function &function : *module) if (!function.isDeclaration()) {
    std::string text;raw_string_ostream output(text);
    output << json::Value(ebpfos::SourceBindings::emittedOrigins(function));
    origins.emplace_back(function.getName().str(),output.str());
  }
  ebpfos::emitNativeRecords(*module,".BPF.source_origins",origins);
  if (verifyModule(*module, &errs())) return nullptr;
  return module;
}

int main(int argc, char **argv) {
  std::string providerUnitsOutput;
  if (argc >= 6 && StringRef(argv[1]) == "--provider-units") {
    providerUnitsOutput = argv[2];
    argc -= 2; argv += 2;
  }
  std::unique_ptr<ebpfos::BTF> typeImage;
  std::unique_ptr<ebpfos::TypeNames> types;
  if (argc >= 6 && StringRef(argv[1]) == "--type-btf") {
    typeImage = std::make_unique<ebpfos::BTF>(argv[2]);
    types = std::make_unique<ebpfos::TypeNames>(*typeImage);
    argc -= 2; argv += 2;
  }
  std::optional<json::Value> providers;
  std::set<std::string> native;
  std::string nativeNames, objectSource;
  if (argc >= 7 && StringRef(argv[1]) == "--imports") {
    auto input = MemoryBuffer::getFile(argv[2]);
    if (!input) return 2;
    auto parsed = json::parse((*input)->getBuffer());
    if (!parsed || !parsed->getAsObject()) return 2;
    providers = std::move(*parsed);
    nativeNames = argv[3];
    argc -= 3; argv += 3;
  }
  if (argc >= 7 && StringRef(argv[1]) == "--source-objects") {
    objectSource = argv[2]; nativeNames = argv[3];
    argc -= 3; argv += 3;
  }
  if (!nativeNames.empty()) {
    std::ifstream names(nativeNames);
    if (!names) return 2;
    for (std::string name; std::getline(names, name);) native.insert(name);
  }
  bool nativeEntry = argc > 1 && StringRef(argv[1]) == "--native-entry";
  std::string nativeSection;
  if (nativeEntry) {
    if (argc < 3) return 2;
    nativeSection = argv[2]; --argc; --argc; ++argv; ++argv;
  }
  bool refreshSymbols = argc == 5 && StringRef(argv[1]) == "--refresh-symbols";
  bool refreshImports = argc == 5 && StringRef(argv[1]) == "--refresh-imports";
  bool capturesOnly = argc == 5 && StringRef(argv[1]) == "--captures";
  bool bindingsOnly = argc == 5 && StringRef(argv[1]) == "--bindings";
  if (capturesOnly || bindingsOnly || refreshSymbols || refreshImports) { --argc; ++argv; }
  if (argc != 4) {
    errs() << "census-unit LOWERED_BC FUNCTION OUTPUT_BC\n";
    return 2;
  }
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseIRFile(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  auto *root = module->getFunction(argv[2]);
  if (!root || root->isDeclaration() || !Triple(module->getTargetTriple()).isBPF())
    return 2;
  if (bindingsOnly) {
    std::error_code error;
    raw_fd_ostream output(argv[3], error);
    if (error) return 2;
    if (auto *table = module->getNamedMetadata("ebpfos.koperation.bindings"))
      for (MDNode *row : table->operands()) {
        auto *name = row->getNumOperands() == 2 ? dyn_cast<MDString>(row->getOperand(0)) : nullptr;
        auto *id = name ? mdconst::dyn_extract<ConstantInt>(row->getOperand(1)) : nullptr;
        if (!name || !id || id->getBitWidth() != 32) return 1;
        output << id->getZExtValue() << '\t' << name->getString() << '\n';
      }
    return 0;
  }
  if (refreshSymbols && llvm::none_of(*module, [](Function &function) {
        return function.hasFnAttribute("ebpfos.symbol.results");
      })) return 3;
  SmallVector<Constant *, 32> captureWork{root};
  SmallPtrSet<Constant *, 32> captureSeen;
  std::set<std::string> captures;
  SmallVector<StringRef, 32> kinds;
  context.getMDKindNames(kinds);
  auto foundKind = llvm::find(kinds, "ebpfos.runtime.capture");
  std::optional<unsigned> captureKind;
  if (foundKind != kinds.end()) captureKind = foundKind - kinds.begin();
  while (!captureWork.empty()) {
    Constant *value = captureWork.pop_back_val();
    if (!captureSeen.insert(value).second) continue;
    if (auto *function = dyn_cast<Function>(value)) {
      for (BasicBlock &block : *function)
        for (Instruction &instruction : block)
          for (Value *operand : instruction.operands())
            if (auto *constant = dyn_cast<Constant>(operand)) captureWork.push_back(constant);
    } else {
      if (auto *global = dyn_cast<GlobalVariable>(value))
        if (auto *record = captureKind ? global->getMetadata(*captureKind) : nullptr)
          if (record->getNumOperands() == 2) {
            auto *group = dyn_cast<MDString>(record->getOperand(0));
            auto *status = dyn_cast<MDString>(record->getOperand(1));
            if (group && status && status->getString() == "bound")
              captures.insert(group->getString().str());
          }
      for (Value *operand : value->operands())
        if (auto *constant = dyn_cast<Constant>(operand)) captureWork.push_back(constant);
    }
  }
  if (capturesOnly) {
    std::error_code error;
    raw_fd_ostream output(argv[3], error);
    if (error) return 2;
    json::Array groups;
    for (auto &name : captures) groups.push_back(name);
    output << json::Value(std::move(groups)) << '\n';
    return 0;
  }
  bool unchanged = false;
  module = packageModule(std::move(module), argv[2], nativeEntry, nativeSection,
                         native, objectSource, providers ? providers->getAsObject() : nullptr,
                         refreshImports, &unchanged, types.get());
  if (!providerUnitsOutput.empty()) {
    std::error_code error;
    raw_fd_ostream dependencies(providerUnitsOutput, error);
    if (error) return 2;
    json::Array units;
    for (const auto &unit : providerUnitsRead) units.push_back(unit);
    dependencies << json::Value(std::move(units)) << '\n';
  }
  if (!module) return 1;
  if (unchanged) return 3;
  std::error_code error;
  raw_fd_ostream output(argv[3], error);
  if (error) return 2;
  WriteBitcodeToFile(*module, output);
}
