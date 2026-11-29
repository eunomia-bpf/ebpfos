// SPDX-License-Identifier: GPL-2.0-only
// Assemble compiled components; outside code stays a typed unresolved import.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/ADT/StringExtras.h"
#include "../idioms/constant_copy_bytes.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/FunctionComparator.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/IPO/StripSymbols.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Passes/PassPlugin.h"
#include "scopes.h"
#include "subprograms.h"
#include "unit_types.h"
#include "import_abi.h"
#include "code_dependencies.h"
#include "contextual_arguments.h"
#include "scalar_object_writers.h"
#include "scalar_object_readers.h"
#include "scalar_entry_proofs.h"
#include "../idioms/writer_argument_contracts.h"
#include "../idioms/finite_symbol_results.h"
#include "record_representation_readers.h"
#include "../linker_data_aliases.h"
#include "compiler_functions.h"
#include "../native_import_names.h"
#include "../btf/btf_model.h"
#include <bpf/libbpf.h>
#include <fstream>
#include <map>
#include <set>
#include <vector>
#include <zlib.h>
using namespace llvm;
static cl::opt<std::string> NativeSymbols("native-symbols", cl::init(""),
    cl::desc("Native callable symbols; selected Source-only definitions replace unavailable imports"));
static cl::opt<std::string> Input("input"), Units("units"), Members("members"),
    Output("out"), Graph("graph"), Manifest("manifest"), Component("component"),
    PlanOutput("plan-out"),
    ProviderComponents("provider-components"), ImageBtf("image-btf"),
    StaticMembers("static-members"), UnitPasses("unit-passes"),
    DataSymbols("data-symbols",cl::desc("Matching linker symbol/address TSV for exact data aliases"));
static cl::list<std::string> Entries("entry", cl::ZeroOrMore);
static cl::list<std::string> UnitPlugins("unit-pass-plugin", cl::ZeroOrMore);
static cl::opt<bool> Scalar("scalar-diagnostic", cl::init(false));
static cl::opt<bool> CompiledUnits("compiled-units", cl::init(false),
    cl::desc("Units are complete per-root compiler products, including emitted helpers"));
static cl::opt<bool> LazyInput("lazy-input", cl::init(true),
    cl::desc("Deserialize only selected input bitcode function bodies"));
static constexpr Attribute::AttrKind ABIAttributes[] = {
  Attribute::SExt, Attribute::ZExt, Attribute::InReg, Attribute::StructRet,
  Attribute::ByVal, Attribute::ByRef, Attribute::InAlloca, Attribute::Preallocated,
  Attribute::Nest, Attribute::SwiftSelf, Attribute::SwiftError, Attribute::SwiftAsync
};

static bool storageABI(AttributeList attrs, unsigned index) {
  for (auto kind : {Attribute::StructRet, Attribute::ByVal, Attribute::ByRef,
                    Attribute::InAlloca, Attribute::Preallocated})
    if (attrs.hasAttributeAtIndex(index, kind)) return true;
  return false;
}

using component_link::sameUnitType;

// Linker-defined storage aliases may have no LLVM definition. Resolve only
// data to one same-address, identical-type IR definition. The address is a
// build-time equality witness, never a native address emitted into the object.
static bool resolveDataAliases(Module &module,const std::set<std::string> &members) {
  if (DataSymbols.empty()) return true;
  std::ifstream input(DataSymbols);
  std::map<std::string,uint64_t> addresses;
  std::string line;
  if (!input) return false;
  while (std::getline(input,line)) {
    auto row=StringRef(line).trim().split('\t');
    uint64_t address;
    if (row.first.empty() || row.second.empty() || row.second.getAsInteger(16,address) ||
        !address || !addresses.emplace(row.first.str(),address).second) {
      errs()<<"invalid or duplicate linker data symbol\n"; return false;
    }
  }
  std::map<uint64_t,SmallVector<GlobalVariable *,2>> definitions;
  for (GlobalVariable &global:module.globals())
    if (global.hasInitializer() && !global.isThreadLocal() && !global.isExternallyInitialized())
      if (auto entry=addresses.find(global.getName().str());entry!=addresses.end())
        definitions[entry->second].push_back(&global);
  SmallPtrSet<const Constant *,32> required;
  auto collect=[&](auto &&self,const Value *value)->void {
    auto *constant=dyn_cast<Constant>(value);
    if (!constant || isa<Function>(constant) || !required.insert(constant).second) return;
    for (const Value *operand:constant->operands()) self(self,operand);
  };
  for (const auto &name:members)
    if (auto *function=module.getFunction(name))
      for (Instruction &instruction:instructions(function))
        for (const Value *operand:instruction.operands()) collect(collect,operand);
  SmallVector<GlobalVariable *> erased;
  for (GlobalVariable &global:module.globals()) {
    if (!global.isDeclaration() || !required.contains(&global) || global.isThreadLocal()) continue;
    auto entry=addresses.find(global.getName().str());
    if (entry==addresses.end()) continue;
    auto found=definitions.find(entry->second);
    if (found==definitions.end()) continue;
    if (found->second.size()!=1) {
      errs()<<"ambiguous linker data alias: "<<global.getName()<<'\n'; return false;
    }
    GlobalVariable *target=found->second.front();
    std::set<std::pair<Type *,Type *>> seen;
    if (!ebpfos::linkerDataStorageMatches(global,*target,[&](Type *left,Type *right) {
          return sameUnitType(left,right,seen);
        })) {
      errs()<<"incompatible linker data alias: "<<global.getName()<<'\n'; return false;
    }
    errs()<<"component_data_alias "<<global.getName()<<" -> "<<target->getName()<<'\n';
    global.replaceAllUsesWith(target); erased.push_back(&global);
  }
  for (auto *global:erased) global->eraseFromParent();
  return true;
}

// Compare initializers in the destination's type/name space with LLVM's normal
// constant mapper. This retains expression flags, GEP types, aggregate values
// and referenced symbol identities without serializing or rewriting IR text.
class UnitConstantTypes : public ValueMapTypeRemapper {
  std::map<Type *, Type *> mapped;
public:
  bool match(Type *left, Type *right) {
    std::set<std::pair<Type *, Type *>> seen;
    if (!sameUnitType(left, right, seen)) return false;
    for (auto [source, destination] : seen) {
      auto [found, inserted] = mapped.emplace(source, destination);
      if (!inserted && found->second != destination) {
        // LLVM may retain several identified types with the same complete
        // physical shape in an already-linked destination. Keep the first
        // remapping representative; each global still needs its exact shape
        // and the existing mapped-initializer equality below.
        std::set<std::pair<Type *,Type *>> equivalent;
        if (!sameUnitType(found->second,destination,equivalent)) return false;
      }
    }
    return true;
  }
  Type *remapType(Type *type) override {
    auto found = mapped.find(type);
    return found == mapped.end() ? type : found->second;
  }
};

// Type equality alone misses extension and compiler-owned argument storage.
static bool sameABI(FunctionType *left, CallingConv::ID cc, AttributeList attrs,
                    const Function &right, bool separateUnits = false) {
  std::set<std::pair<Type *, Type *>> seen;
  auto sameType = [&](Type *a, Type *b) {
    return a == b || (separateUnits && sameUnitType(a, b, seen));
  };
  if (!sameType(left, right.getFunctionType()) || cc != right.getCallingConv()) return false;
  for (unsigned index = AttributeList::ReturnIndex; index <= left->getNumParams(); ++index) {
    for (auto kind : ABIAttributes) {
      auto a = attrs.getAttributeAtIndex(index, kind);
      auto b = right.getAttributes().getAttributeAtIndex(index, kind);
      if (a == b) continue;
      if (!a.isTypeAttribute() || !b.isTypeAttribute() ||
          !sameType(a.getValueAsType(), b.getValueAsType())) return false;
    }
    if ((storageABI(attrs, index) || storageABI(right.getAttributes(), index)) &&
        attrs.getAttributeAtIndex(index, Attribute::Alignment) !=
          right.getAttributes().getAttributeAtIndex(index, Attribute::Alignment)) return false;
  }
  return true;
}

// A replaceable call acquires an epoch and may reach a different component
// implementation. Native body effects inferred on both definitions and call
// sites no longer describe that path. In particular, a stale pure call to an
// intermediate member can otherwise discard its pending L1 import entirely.
static void discardComponentPurity(Module &module) {
  for (Function &function : module) {
    if (function.isIntrinsic()) continue;
    for (auto kind : {Attribute::Memory, Attribute::NoSync,
                      Attribute::NoFree, Attribute::Speculatable})
      function.removeFnAttr(kind);
    // LLVM can infer that a native implementation returns one parameter.
    // A same-signature replacement has no such contract in the manifest.
    // Keeping it folds uses of the result to the argument even when the
    // effectful call itself survives. Transitive member summaries are stale too.
    for (Argument &argument : function.args())
      function.removeParamAttr(argument.getArgNo(), Attribute::Returned);
    // The old body may always return a global object. BTF/type versions do
    // not promise that a replacement result is non-NULL, aligned or readable.
    // Dereferenceable also implies non-NULL in the native address space;
    // clearing only NonNull lets LLVM infer it again on transitive members.
    // A native allocator's noalias result is likewise not a BTF promise.
    // A replacement can return an existing argument; retaining noalias lets
    // LLVM discard loads after writes through that result.
    for (auto kind : {Attribute::NoAlias, Attribute::NonNull, Attribute::Alignment,
                      Attribute::Dereferenceable, Attribute::DereferenceableOrNull})
      function.removeRetAttr(kind);
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        // LLVM intrinsics have fixed semantics, not replaceable native bodies.
        if (auto *callee = call->getCalledFunction(); callee && callee->isIntrinsic()) continue;
        for (auto kind : {Attribute::Memory, Attribute::NoSync,
                          Attribute::NoFree, Attribute::Speculatable})
          call->removeFnAttr(kind);
        for (unsigned i = 0; i < call->arg_size(); ++i)
          call->removeParamAttr(i, Attribute::Returned);
        for (auto kind : {Attribute::NoAlias, Attribute::NonNull, Attribute::Alignment,
                          Attribute::Dereferenceable, Attribute::DereferenceableOrNull})
          call->removeRetAttr(kind);
      }
  }
}

class ComponentPlan {
  using Strings = std::set<std::string>;
  using Versions = std::map<std::string, json::Value>;
  using Dependencies = std::map<std::string, Strings>;
  json::Value manifest = nullptr;
  json::Object result;
  std::map<std::string, const json::Object *> components;
  std::map<std::string, Strings> exportOwners;
  std::unique_ptr<e2::BtfModel> image;
  static std::string string(const json::Object &object, StringRef key) {
    auto value = object.getString(key);
    return value ? value->str() : std::string();
  }
  static json::Array array(const Strings &values) {
    json::Array result;
    for (const auto &value : values) result.push_back(value);
    return result;
  }
  static json::Object object(const Versions &values) {
    json::Object result;
    for (const auto &[name, value] : values) result[name] = value;
    return result;
  }


  static Strings prototypes(const json::Array *entries) {
    Strings result;
    if (entries)
      for (const auto &value : *entries) {
        auto *entry = value.getAsObject();
        auto prototype = entry ? entry->getString("prototype") : std::nullopt;
        if (!prototype || prototype->empty()) return {};
        result.insert(prototype->str());
      }
    return result;
  }
  static bool binding(const json::Object &importer, const json::Object &item,
                      const json::Object &exporter, json::Object &record,
                      std::string &reason) {
    const json::Object *match = nullptr;
    unsigned matches = 0;
    if (auto *exports = exporter.getArray("exports"))
      for (const auto &value : *exports)
        if (auto *entry = value.getAsObject())
          if (string(*entry, "symbol") == string(item, "symbol")) {
            match = entry; ++matches;
          }
    if (!matches) { reason = "missing export"; return false; }
    record = json::Object{{"importer", string(importer, "id")},
      {"exporter", string(exporter, "id")}, {"symbol", string(item, "symbol")}};
    return true;
  }
  bool imageBinding(const json::Object &record, std::string &reason) const {
    return true;
  }
  static json::Array loadOrder(const Dependencies &dependencies) {
    // Tarjan emits dependency SCCs before their importers. No recursive loader
    // calls: a cyclic component group links and publishes in one epoch.
    std::map<std::string, unsigned> number, low;
    Strings active;
    std::vector<std::string> stack;
    json::Array groups;
    auto visit = [&](auto &&self, const std::string &node) -> void {
      number[node] = low[node] = number.size();
      active.insert(node); stack.push_back(node);
      for (const auto &other : dependencies.at(node)) {
        if (!number.count(other)) {
          self(self, other); low[node] = std::min(low[node], low[other]);
        } else if (active.count(other)) low[node] = std::min(low[node], number[other]);
      }
      if (low[node] != number[node]) return;
      Strings members;
      while (true) {
        std::string other = stack.back(); stack.pop_back(); active.erase(other);
        members.insert(other);
        if (other == node) break;
      }
      groups.push_back(json::Object{{"components", array(members)},
        {"publish_together", members.size() > 1 || dependencies.at(node).count(node) != 0}});
    };
    for (const auto &[node, edges] : dependencies)
      if (!number.count(node)) visit(visit, node);
    return groups;
  }


public:
  bool read() {
    manifest = e2::readJson(Manifest);
    auto *root = manifest.getAsObject();
    auto *entries = root ? root->getArray("components") : nullptr;
    if (!entries) { errs() << "manifest has no components\n"; return false; }
    if (!ImageBtf.empty()) image = std::make_unique<e2::BtfModel>(ImageBtf);
    for (const auto &value : *entries) {
      auto *entry = value.getAsObject();
      if (!entry || string(*entry, "id").empty() ||
          !entry->getArray("member_functions") ||
          !components.emplace(string(*entry, "id"), entry).second) {
        errs() << "invalid or duplicate manifest component\n"; return false;
      }
      if (auto *exports = entry->getArray("exports"))
        for (const auto &value : *exports) {
          auto *item = value.getAsObject();
          if (!item || string(*item, "symbol").empty()) return false;
          exportOwners[string(*item, "symbol")].insert(string(*entry, "id"));
        }
    }
    Strings providers;
    if (!ProviderComponents.empty()) {
      std::ifstream input(ProviderComponents);
      if (!input) return false;
      std::string name;
      while (input >> name) {
        if (!components.count(name)) return false;
        providers.insert(name);
      }
    }
    Dependencies dependencies;
    json::Array bindings, refused;
    for (const auto &[ident, component] : components) {
      dependencies[ident];
      auto *imports = component->getArray("imports");
      if (!imports) continue;
      for (const auto &value : *imports) {
        auto *item = value.getAsObject();
        if (!item || string(*item, "symbol").empty()) return false;
        std::string symbol = string(*item, "symbol"), reason;
        Strings candidates = exportOwners[symbol];
        if (!ProviderComponents.empty()) {
          for (auto it = candidates.begin(); it != candidates.end(); ) {
            if (!providers.count(*it)) it = candidates.erase(it); else ++it;
          }
        }
        json::Object record;
        if (candidates.empty()) reason = "missing compiled export";
        else if (binding(*component, *item, *components.at(*candidates.begin()), record, reason) &&
                 imageBinding(record, reason)) {
          bindings.push_back(std::move(record));
          dependencies[ident].insert(*candidates.begin());
          continue;
        }
        refused.push_back(json::Object{{"importer", ident}, {"symbol", symbol}, {"reason", reason}});
      }
    }
    result = json::Object{{"schema", "ebpfos-component-link-plan-1"},
      {"scope", "compiled component contracts; admission and execution unmeasured"},
      {"bindings", std::move(bindings)}, {"refused_bindings", std::move(refused)},
      {"dependency_order", loadOrder(dependencies)}};
    return true;
  }
  bool members(StringRef ident, std::set<std::string> &names) const {
    auto found = components.find(ident.str());
    if (found == components.end()) { errs() << "unknown component: " << ident << '\n'; return false; }
    for (const auto &value : *found->second->getArray("member_functions")) names.insert(value.getAsString()->str());
    return true;
  }
  bool exportsSymbol(StringRef ident, StringRef symbol) const {
    auto found = exportOwners.find(symbol.str());
    return found != exportOwners.end() && found->second.count(ident.str());
  }
  bool exports(StringRef ident, std::set<std::string> &names) const {
    auto found = components.find(ident.str());
    if (found == components.end()) { errs() << "unknown component: " << ident << '\n'; return false; }
    auto *exports = found->second->getArray("exports");
    if (!exports) { errs() << "component has no exports: " << ident << '\n'; return false; }
    for (const auto &value : *exports) {
      auto *entry = value.getAsObject();
      if (!entry || string(*entry, "symbol").empty()) {
        errs() << "malformed component export\n"; return false;
      }
      names.insert(string(*entry, "symbol"));
    }
    return true;
  }
  bool write(StringRef path) const {
    std::error_code ec;
    raw_fd_ostream out(path, ec);
    if (ec) { errs() << ec.message() << '\n'; return false; }
    out << formatv("{0:2}\n", json::Value(json::Object(result)));
    out.flush();
    if (out.has_error()) { errs() << "plan write failed\n"; return false; }
    outs() << "component_bindings=" << result.getArray("bindings")->size()
           << " refused=" << result.getArray("refused_bindings")->size() << '\n';
    return true;
  }
  bool annotate(Module &module, const Strings &names) const {
    for (const auto &value : *result.getArray("refused_bindings")) {
      const auto &record = *value.getAsObject();
      auto *function = module.getFunction(string(record, "symbol"));
      if (string(record, "importer") == Component && function && !function->use_empty() &&
          !names.count(function->getName().str())) {
        errs() << "component import refused: " << function->getName() << ": "
               << string(record, "reason") << '\n'; return false;
      }
    }
    bool imports = false;
    for (const auto &value : *result.getArray("bindings")) {
      const auto &record = *value.getAsObject();
      if (string(record, "importer") != Component) continue;
      auto *function = module.getFunction(string(record, "symbol"));
      if (!function || function->use_empty() || names.count(function->getName().str())) continue;

      auto *metadata = MDNode::get(module.getContext(),
          MDString::get(module.getContext(), formatv("{0}", value).str()));
      function->setMetadata("ebpfos.component.import", metadata);
      function->setSection("");
      imports = true;
    }
    if (imports) discardComponentPurity(module);
    return true;
  }
};
static bool scalarSignature(const Function &function) {
  if (function.isVarArg() || function.arg_size() > 5 ||
      !(function.getReturnType()->isVoidTy() ||
        (function.getReturnType()->isIntegerTy() &&
         function.getReturnType()->getIntegerBitWidth() <= 64))) return false;
  for (const Argument &arg : function.args())
    if (!arg.getType()->isIntegerTy() || arg.getType()->getIntegerBitWidth() > 64)
      return false;
  return true;
}

static void importDebug(Function &function, DISubprogram *source) {
  if (!source) return;
  // deleteBody/CloneModule discard definition metadata. Imports still need
  // their source prototype, emitted as an extern FUNC rather than a definition.
  auto flags = source->getSPFlags() & ~DISubprogram::SPFlagDefinition &
               ~DISubprogram::SPFlagLocalToUnit;
  function.setSubprogram(DISubprogram::get(function.getContext(), source->getScope(),
    source->getName(), function.getName(), source->getFile(), source->getLine(),
    source->getType(), source->getScopeLine(), source->getContainingType(),
    source->getVirtualIndex(), source->getThisAdjustment(),
    source->getFlags() & ~DINode::FlagAllCallsDescribed,
    flags, nullptr, source->getTemplateParams(), source->getDeclaration()));
}

// Only compiler-declared entry-private storage receives a per-entry identity.
// Shared mutable globals still need one actual definition; never infer privacy
// from a spelling, identical initializer, or the number of referring roots.
static std::unique_ptr<Module> readUnits(LLVMContext &context,
                                       const std::set<std::string> &members) {
  std::ifstream input(Units);
  if (!input) { errs() << "cannot read units table\n"; return nullptr; }
  std::string line;
  if (!std::getline(input, line)) { errs() << "empty units table\n"; return nullptr; }
  SmallVector<StringRef> columns;
  StringRef(line).trim().split(columns, '\t');
  auto column = [&](StringRef name) -> unsigned {
    auto found = llvm::find(columns, name);
    return std::distance(columns.begin(), found);
  };
  unsigned symbolColumn = column("function"), pathColumn = column("unit");
  if (symbolColumn == columns.size() || pathColumn == columns.size()) {
    errs() << "units table needs function and unit columns\n"; return nullptr;
  }
  std::map<std::string, std::string> paths;
  while (std::getline(input, line)) {
    SmallVector<StringRef> fields;
    StringRef(line).rtrim("\r").split(fields, '\t');
    if (fields.size() <= symbolColumn || !members.count(fields[symbolColumn].str())) continue;
    if (fields.size() <= pathColumn || fields[pathColumn].empty() ||
        !paths.emplace(fields[symbolColumn].str(), fields[pathColumn].str()).second) {
      errs() << "missing or duplicate member unit: " << fields[symbolColumn] << '\n'; return nullptr;
    }
  }
  std::unique_ptr<Module> result;
  std::unique_ptr<Linker> assembler;
  PassBuilder builder;
  for (const auto &path : UnitPlugins) {
    auto plugin = PassPlugin::Load(path);
    if (!plugin) {
      errs() << "component unit pass plugin: " << toString(plugin.takeError()) << '\n';
      return nullptr;
    }
    plugin->registerPassBuilderCallbacks(builder);
  }
  LoopAnalysisManager loops;
  FunctionAnalysisManager functions;
  CGSCCAnalysisManager graph;
  ModuleAnalysisManager modules;
  builder.registerLoopAnalyses(loops);
  builder.registerFunctionAnalyses(functions);
  builder.registerCGSCCAnalyses(graph);
  builder.registerModuleAnalyses(modules);
  builder.crossRegisterProxies(loops, functions, graph, modules);
  ModulePassManager pipeline;
  if (!UnitPasses.empty())
    if (auto error = builder.parsePassPipeline(pipeline, UnitPasses)) {
      errs() << "component unit pass pipeline: " << toString(std::move(error)) << '\n';
      return nullptr;
    }
  std::set<std::string> nativeSymbols;
  if(!NativeSymbols.empty()) {
    std::ifstream inventory(NativeSymbols);
    nativeSymbols=ebpfos::readNameList(inventory);
  }
  auto prepareUnit = [&](const std::string &symbol) -> std::unique_ptr<Module> {
    auto found = paths.find(symbol);
    if (found == paths.end()) { errs() << "missing member unit: " << symbol << '\n'; return nullptr; }
    SmallString<256> path(found->second);
    if (!sys::path::is_absolute(path)) {
      path = sys::path::parent_path(Units);
      sys::path::append(path, found->second);
    }
    SMDiagnostic error;
    auto unit = parseIRFile(path, error, context);
    if (!unit) { error.print("component unit", errs()); return nullptr; }
    auto *root = unit->getFunction(symbol);
    if (!root || root->isDeclaration()) {
      errs() << "missing unit root definition: " << symbol << '\n'; return nullptr;
    }
    for (Function &function : *unit) {
      if (!CompiledUnits && &function != root && !function.isDeclaration()) {
        auto *debug = function.getSubprogram();
        function.deleteBody();
        importDebug(function, debug);
      }
      if (!function.isIntrinsic() &&
          (!CompiledUnits || function.isDeclaration() || &function == root))
        function.setLinkage(GlobalValue::ExternalLinkage);
    }
    // Retention tables are source metadata, not component membership.
    for (StringRef used : {"llvm.used", "llvm.compiler.used"})
      if (auto *global = unit->getGlobalVariable(used, true)) global->eraseFromParent();
    // Run the owning compiler's ordinary LLVM passes on the in-memory unit;
    // no generated intermediate source, IR text parser or ELF patching.
    pipeline.run(*unit, modules);
    modules.clear();
    if(CompiledUnits) {
      // Extraction gives source literals weak_odr linkage for transport.
      // Their local spellings are not shared allocations across source units:
      // LLVM must rename each permitted copy with all of its references.
      for(GlobalVariable &global:unit->globals())
        if(ebpfos::permitsConstantPoolCopy(global)) {
          global.setLinkage(GlobalValue::PrivateLinkage);
          global.setComdat(nullptr);
        }
      // Separate root units from one source version share their new C
      // allocations. Coalesce those definitions before LLVM renames local
      // symbols; Native imports and ordinary private temporaries keep their
      // existing linkage. The name is reversible source text, not a digest.
      for(GlobalVariable &global:unit->globals())
        if(global.getMetadata("ebpfos.version.storage") && global.hasInitializer()) {
          SmallVector<DIGlobalVariableExpression *,2> descriptions;
          ebpfos::sourceGlobalDebug(global,descriptions);
          if(descriptions.empty())continue;
          auto *variable=descriptions.front()->getVariable();
          // An externally visible C allocation has one symbol across
          // translation units. Keep that spelling so a Source declaration
          // can bind its selected definition; only file-local allocations
          // need the source-qualified identity below.
          if(!variable->isLocalToUnit()) {
            global.setLinkage(GlobalValue::WeakODRLinkage);
            continue;
          }
          std::string source=ebpfos::sourceFilePath(variable->getFile());
          if(auto *owner=dyn_cast_or_null<DICompileUnit>(variable->getScope()))
            source+="/"+ebpfos::sourceFilePath(owner->getFile());
          global.setName("__version_data_"+toHex(source)+"_"+
              std::to_string(variable->getLine())+"_"+variable->getName().str());
          global.setLinkage(GlobalValue::WeakODRLinkage);
          global.setMetadata("ebpfos.source.global.debug",MDNode::get(context,
              SmallVector<Metadata *,2>(descriptions.begin(),descriptions.end())));
          global.eraseMetadata(LLVMContext::MD_dbg);
          for(auto *description:descriptions) {
            auto *old=description->getVariable();
            auto *revised=DIGlobalVariable::getDistinct(context,old->getScope(),
                global.getName(),global.getName(),old->getFile(),old->getLine(),old->getType(),
                false,old->isDefinition(),old->getStaticDataMemberDeclaration(),
                old->getTemplateParams(),old->getAlignInBits(),old->getAnnotations());
            global.addDebugInfo(DIGlobalVariableExpression::get(context,revised,description->getExpression()));
          }
        }
      // Native PI/kernel address models have already been lowered. BPF
      // composition uses one bytecode model across those source units.
      if (Triple(unit->getTargetTriple()).isBPF())
        unit->setModuleFlag(Module::Override, "Code Model", ConstantAsMetadata::get(
            ConstantInt::get(Type::getInt32Ty(context), CodeModel::Small)));
      // A .ksyms declaration already denotes a kernel symbol, even when
      // another selected source unit implements the same symbol. Preserve
      // that binding across LLVM's declaration/definition coalescing. Only
      // existing imports are renamed; ordinary source calls keep their bodies.
      for(Function &function:*unit) {
        if(!function.isDeclaration() || function.getSection()!=".ksyms")continue;
        StringRef essential=ebpfos::nativeImportTarget(function);
        if(!NativeSymbols.empty() && !nativeSymbols.count(essential.str()) &&
            members.count(essential.str()) && paths.count(essential.str())) {
          std::string sourceName=essential.str();
          function.setSection("");function.setMetadata("ebpfos.native.entry",nullptr);
          function.setName(sourceName);
          outs()<<"source_only_import "<<sourceName<<'\n';
          continue;
        }
        if(!members.count(function.getName().str()))continue;
        std::string prefix=(essential+"___ebpfos_link_import").str(),name=prefix;
        for(unsigned suffix=0;unit->getNamedValue(name) || members.count(name);)
          name=prefix+std::to_string(++suffix);
        outs()<<"preserve_ksym_import "<<function.getName()<<' '<<name<<'\n';
        ebpfos::renameNativeImport(function,name,essential);
      }
      unsigned scoped=ebpfos::scopeCompilerFunctions(*unit,symbol,members);
      if(scoped)outs()<<"unit_functions "<<symbol<<' '<<scoped<<'\n';
    }
    return unit;
  };
  // Keep streaming ordinary units. Only an actual declaration conflict reads
  // its selected provider ahead of order, once; no whole-image preload.
  std::map<std::string,std::unique_ptr<Module>> pending;
  for (const auto &symbol : members) {
    std::unique_ptr<Module> unit;
    if(auto cached=pending.find(symbol);cached!=pending.end()){
      unit=std::move(cached->second);pending.erase(cached);
    }else unit=prepareUnit(symbol);
    if(!unit)return nullptr;
    if (result && (unit->getTargetTriple() != result->getTargetTriple() ||
                   unit->getDataLayout() != result->getDataLayout())) {
      errs() << "component unit target/layout mismatch: " << symbol << '\n'; return nullptr;
    }
    // Separately lowered products can retain the same logical source ABI
    // with a proved zero-word argument. Apply
    // the ordinary import proof before joining either unit order. Metadata
    // constants stay source witnesses; no callable body or adapter is added.
    if (CompiledUnits && result)
      for (auto iterator=unit->begin(); iterator!=unit->end();) {
        auto &function=*iterator++;
        auto *previous=result->getFunction(function.getName());
        if(!previous || function.hasLocalLinkage() || previous->hasLocalLinkage())continue;
        if(function.isDeclaration() && !previous->isDeclaration())
          component_link::compiled_import::adapt(function,*previous);
        else if(previous->isDeclaration() && !function.isDeclaration())
          component_link::compiled_import::adapt(*previous,function);
        else if(previous->isDeclaration() && function.isDeclaration() &&
                !sameABI(function.getFunctionType(),function.getCallingConv(),
                         function.getAttributes(),*previous,true) && paths.count(function.getName().str())){
          std::string target=function.getName().str();
          auto &saved=pending[target];
          if(!saved)saved=prepareUnit(target);
          if(!saved)return nullptr;
          if(saved->getTargetTriple()!=unit->getTargetTriple() || saved->getDataLayout()!=unit->getDataLayout()){
            errs()<<"component unit target/layout mismatch: "<<target<<'\n';return nullptr;
          }
          // Address-bearing imports choose the preserved source callback ABI
          // before reconciling scalar direct-call imports. The provider may be
          // replaced by that proof, so reacquire it after each adaptation.
          auto *provider=saved->getFunction(target);
          if(!provider || provider->isDeclaration()){
            errs()<<"missing unit provider definition: "<<target<<'\n';return nullptr;
          }
          component_link::compiled_import::adapt(*previous,*provider);
          provider=saved->getFunction(target);
          component_link::compiled_import::adapt(function,*provider);
          provider=saved->getFunction(target);
          if(auto *remaining=result->getFunction(target))
            component_link::compiled_import::adapt(*remaining,*provider);
        }
      }
    for (Function &function : *unit)
      if (result)
        if (auto *previous = result->getFunction(function.getName())) {
          // Private implementation symbols occupy separate unit namespaces;
          // LLVM's linker renames them together with their references.
          if (CompiledUnits && (function.hasLocalLinkage() || previous->hasLocalLinkage()))
            continue;
          if (!sameABI(function.getFunctionType(), function.getCallingConv(),
                       function.getAttributes(), *previous, true)) {
            errs()<<"abi_side incoming module="<<unit->getModuleIdentifier()<<'\n';
            function.getFunctionType()->print(errs());errs()<<'\n';function.getAttributes().print(errs());
            errs()<<"abi_side retained module="<<result->getModuleIdentifier()<<'\n';
            previous->getFunctionType()->print(errs());errs()<<'\n';previous->getAttributes().print(errs());
            errs() << "component unit ABI mismatch: " << function.getName() << '\n'; return nullptr;
          }
        }
    UnitConstantTypes constantTypes;
    ValueToValueMapTy constantNames;
    // Include forward references before comparing any initializer. Function
    // ABIs were checked above; data layout must match before names can coalesce.
    if (result)
      for (GlobalValue &value : unit->global_values())
        if (auto *previous = result->getNamedValue(value.getName())) {
          if (CompiledUnits && (value.hasLocalLinkage() || previous->hasLocalLinkage()))
            continue;
          // Each unresolved kernel-data import was already bound to this
          // image by its owning producer. LLVM may spell that same storage
          // as a literal initializer view or a named C record in different
          // units. Opaque-pointer uses retain their own concrete GEP types;
          // leave declaration coalescing to LLVM and actual BTF loads.
          if (CompiledUnits && value.isDeclaration() && previous->isDeclaration()) {
            auto *incoming=dyn_cast<GlobalVariable>(&value);
            auto *retained=dyn_cast<GlobalVariable>(previous);
            if(incoming && retained && incoming->getSection()==".ksyms" &&
                retained->getSection()==".ksyms") {
              constantNames[&value]=previous;
              continue;
            }
          }
          if (value.getAddressSpace() != previous->getAddressSpace() ||
              !constantTypes.match(value.getValueType(), previous->getValueType())) {
            errs()<<"data_type_side incoming module="<<unit->getModuleIdentifier()<<'\n';
            value.getValueType()->print(errs());errs()<<'\n';
            errs()<<"data_type_side retained module="<<result->getModuleIdentifier()<<'\n';
            previous->getValueType()->print(errs());errs()<<'\n';
            errs() << "component unit data type mismatch: " << value.getName() << '\n'; return nullptr;
          }
          constantNames[&value] = previous;
        }
    for (GlobalVariable &global : unit->globals()) {
      auto *previous = result ? result->getGlobalVariable(global.getName(), true) : nullptr;
      if (CompiledUnits && (global.hasLocalLinkage() ||
                           (previous && previous->hasLocalLinkage()))) previous = nullptr;
      if (previous && global.isConstant() != previous->isConstant()) {
        errs() << "component unit data type mismatch: " << global.getName() << '\n'; return nullptr;
      }
      bool sharedDefinition=previous &&
          (global.hasWeakAnyLinkage() || global.hasWeakODRLinkage() || global.hasLinkOnceODRLinkage()) &&
          (previous->hasWeakAnyLinkage() || previous->hasWeakODRLinkage() || previous->hasLinkOnceODRLinkage());
      if (previous && global.hasInitializer() && previous->hasInitializer() &&
          ((!global.isConstant() && !sharedDefinition) || MapValue(global.getInitializer(), constantNames,
              RF_IgnoreMissingLocals, &constantTypes) != previous->getInitializer())) {
        errs() << "component unit duplicate state needs binding: " << global.getName() << '\n'; return nullptr;
      }
      // Identical constants can be coalesced; writable state must have one
      // binding, not independently renamed copies from each source unit.
      // A license is load metadata, with no instruction users. Linkonce would
      // let GlobalDCE discard the compiler-emitted GPL marker after coalescing.
      if (!CompiledUnits || !global.hasLocalLinkage())
        global.setLinkage(global.hasInitializer() && global.isConstant()
          ? (global.getSection() == "license" ? GlobalValue::WeakODRLinkage
                                              : GlobalValue::LinkOnceODRLinkage)
          : (global.hasInitializer() && global.hasWeakAnyLinkage()
              ? GlobalValue::WeakAnyLinkage
              : (global.hasInitializer() && (global.hasWeakODRLinkage() || global.hasLinkOnceODRLinkage())
                  ? GlobalValue::WeakODRLinkage : GlobalValue::ExternalLinkage)));
    }
    
    if (!result) result = std::move(unit);
    else {
      // LLVM retains its destination type/metadata maps across input units.
      if (!assembler) assembler = std::make_unique<Linker>(*result);
      if (assembler->linkInModule(std::move(unit))) return nullptr;
    }
  }
  // A Source-only public definition can replace an earlier .ksyms data
  // declaration. LLVM coalesces their symbol but can retain the declaration's
  // section. The real retained initializer denotes component storage.
  if(CompiledUnits && result)
    for(GlobalVariable &global:result->globals())
      if(global.hasInitializer() && global.getMetadata("ebpfos.version.storage") &&
          global.getSection()==".ksyms")global.setSection("");
  return result;
}

int main(int argc, char **argv) {
  // Keep progress before the failure it precedes in a merged compiler log.
  outs().SetUnbuffered();
  cl::ParseCommandLineOptions(argc, argv);
  if (!Input.empty() && !Units.empty()) { errs() << "units replaces input\n"; return 1; }
  if (CompiledUnits && Units.empty()) { errs() << "compiled-units requires units\n"; return 1; }
  ComponentPlan plan;
  if (!Manifest.empty()) {
    if (!plan.read()) return 1;
    if (!PlanOutput.empty() && !plan.write(PlanOutput)) return 1;
    if (Input.empty() && Units.empty()) return PlanOutput.empty() ? 1 : 0;
  }
  if (Output.empty() || Graph.empty() || (Members.empty() && Component.empty())) return 1;
  std::set<std::string> names, statics, entries(Entries.begin(), Entries.end());
  if (!Component.empty()) {
    if (!plan.members(Component, names)) return 1;
  } else {
    std::ifstream input(Members); std::string name;
    if (!input) return 1;
    while (input >> name) names.insert(name);
  }
  if (names.empty()) return 1;
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto source = Units.empty()
      ? (LazyInput ? getLazyIRFileModule(Input, diagnostic, context)
                   : parseIRFile(Input, diagnostic, context))
      : readUnits(context, names);
  if (!source) { if (Units.empty()) diagnostic.print(argv[0], errs()); return 1; }
  // Lowering introduces real read/loop helpers after source membership was
  // selected. Their definitions belong to the supplied compiler product,
  // rather than another source unit. Keep them through this second clone too.
  if (CompiledUnits) {
    component_link::CodeDependencies dependencies;
    SmallVector<std::string, 16> pending(names.begin(), names.end());
    while (!pending.empty()) {
      auto name = pending.pop_back_val();
      auto *function = source->getFunction(name);
      if (!function || function->isDeclaration()) continue;
      if (function->hasLocalLinkage()) statics.insert(name);
      for (auto *callee : dependencies.forFunction(*function))
        if (!callee->isDeclaration() && names.insert(callee->getName().str()).second)
          pending.push_back(callee->getName().str());
    }
  }
  // Alias/storage discovery and cloning must see every selected real body.
  // Metadata remains eagerly loaded: declarations outside this selection
  // still carry the same source prototypes and debug contracts.
  if (LazyInput && Units.empty())
    for (const auto &name : names)
      if (auto *function = source->getFunction(name))
        if (auto error = function->materialize()) {
          errs() << "cannot materialize member " << name << ": "
                 << toString(std::move(error)) << '\n';
          return 1;
        }
  if (!resolveDataAliases(*source,names)) return 1;
  if (!StaticMembers.empty()) {
    std::ifstream input(StaticMembers); std::string name;
    if (!input) return 1;
    while (input >> name) {
      if (!names.count(name) || entries.count(name)) return 1;
      statics.insert(name);
    }
  }
  SmallPtrSet<const GlobalValue *, 32> definitions;
  SmallPtrSet<const Constant *, 32> seen;
  auto data = [&](auto &&self, const Value *value) -> void {
    if (auto *global = dyn_cast<GlobalVariable>(value)) {
      if (!definitions.insert(global).second) return;
      if (global->hasInitializer()) self(self, global->getInitializer());
    } else if (auto *constant = dyn_cast<Constant>(value)) {
      if (!seen.insert(constant).second || isa<Function>(constant)) return;
      for (const Value *operand : constant->operands()) self(self, operand);
    }
  };
  for (const auto &name : names) {
    auto *function = source->getFunction(name);
    if (!function || function->isDeclaration()) { errs() << "missing member definition: " << name << '\n'; return 1; }
    if (Scalar && !scalarSignature(*function))
      errs() << "scalar diagnostic: non-scalar source signature: " << name << '\n';
    definitions.insert(function);
    for (Instruction &instruction : instructions(function))
      for (const Value *operand : instruction.operands()) data(data, operand);
  }
  for (const auto &alias : source->aliases())
    if (seen.contains(&alias)) { errs() << "alias needs compiled definition: " << alias.getName() << '\n'; return 1; }
  for (const auto &global : source->globals())
    if (global.getSection() == "license") definitions.insert(&global);
  ValueToValueMapTy mapping;
  // A complete selected module already owns its source types and scopes.
  // Move it into the component instead of cloning another full metadata graph.
  bool complete = llvm::all_of(source->global_values(), [&](const GlobalValue &value) {
    return value.isDeclaration() || definitions.contains(&value);
  });
  auto module = complete ? std::move(source) :
      CloneModule(*source, mapping, [&](const GlobalValue *value) { return definitions.contains(value); });
  // The selected module owns the cloned bodies and their metadata references.
  // Release the original before the remaining component passes allocate more IR.
  mapping.clear();
  source.reset();
  if (!Component.empty() && !plan.annotate(*module, names)) return 1;
  for (StringRef name : {"llvm.used", "llvm.compiler.used"})
    if (auto *global = module->getGlobalVariable(name, true)) global->eraseFromParent();
  for (Function &function : *module)
    component_link::retainSourceParameters(function);
  if (CompiledUnits && Triple(module->getTargetTriple()).isBPF()) {
    // Refine selected entry byte spans after import decoding exposes loads.
    // Private caller/provider interfaces retain their separately compiled ABI.
    for(Function &function:*module)
      if(entries.count(function.getName().str())) {
        ebpfos::describeRecoveredRecordWriterParameters(function);
        ebpfos::describeInstructionReaderParameters(function);
      }
    component_link::lowerRecordRepresentationReaders(*module);
    component_link::lowerScalarObjectWriters(*module);
    component_link::lowerScalarObjectReaders(*module, [&](const Function &function) {
      return entries.count(function.getName().str());
    });
    // Import decoding exposes finite address choices that were unavailable
    // while each caller was compiled separately. Reuse its normal result ABI.
    while (ebpfos::lowerFiniteSymbolResults(*module, true)) {}
  }
  component_scopes::Analysis effects(*module);
  SmallPtrSet<Function *, 32> privatePointerResults;
  for (Function &function : *module) {
    if (function.isDeclaration()) continue;
    bool local = statics.count(function.getName().str());
    // These source parameters have no independently sized memory contract.
    // A private member is checked at every real call site, where NULL, a
    // callback or a typed object has its actual verifier state. Public entry
    // and cross-component contracts remain independently checked globals.
    if (Triple(module->getTargetTriple()).isBPF() &&
        !entries.count(function.getName().str()) &&
        !plan.exportsSymbol(Component, function.getName()) &&
        (component_link::hasContextualArguments(function) ||
         component_link::hasContextualResult(function))) {
      local = true;
      if (component_link::hasContextualResult(function))
        privatePointerResults.insert(&function);
      outs() << (component_link::hasContextualArguments(function) ?
                 "static_argument_context " : "static_pointer_result_context ")
             << function.getName() << '\n';
    }
    // Stock BPF function-address loads require a static FUNC. A separately
    // compiled unit root was made global for independent admission; once it
    // is a non-entry address target in this closed component, check its real
    // body in the actual caller/callback context instead. Exported entries
    // keep their checked public ABI. Ignore retention-only and casted direct
    // call uses: neither emits a BPF function-address value.
    if (Triple(module->getTargetTriple()).isBPF() &&
        !entries.count(function.getName().str()) &&
        !plan.exportsSymbol(Component, function.getName()) &&
        function.hasAddressTaken(nullptr, false, true, true, true)) {
      local = true;
      outs() << "static_function_address " << function.getName() << '\n';
    }
    if (auto effect = effects.function(&function))
      local |= !entries.count(function.getName().str()) && !effect->balanced();
    if (Triple(module->getTargetTriple()).isBPF() &&
        !component_link::callerStatePreservesContracts(function)) {
      local = false;
      privatePointerResults.erase(&function);
      outs() << "global_call_contract " << function.getName() << '\n';
    }
    if (local) statics.insert(function.getName().str());
    function.setLinkage(local ? GlobalValue::InternalLinkage : GlobalValue::ExternalLinkage);
    function.setVisibility(GlobalValue::DefaultVisibility);
    function.setDSOLocal(local);
    function.removeFnAttr(Attribute::AlwaysInline);
    function.addFnAttr(Attribute::NoInline);
    function.setSection(".text");
  }
  component_link::inlineStackPointerResults(*module, privatePointerResults);
  // Component membership survives load-entry DCE even when a private body
  // has no call from this particular entry. Already inlined members keep
  // their caller receipts instead of acquiring an unused standalone copy.
  SmallVector<GlobalValue *, 16> retainedMembers;
  for (const auto &name : names)
    if (auto *function = module->getFunction(name);
        function && !function->isDeclaration()) retainedMembers.push_back(function);
  appendToCompilerUsed(*module, retainedMembers);
  if (CompiledUnits && Triple(module->getTargetTriple()).isBPF())
  if (CompiledUnits) component_link::omitInferredScalarEntryBounds(*module);
  component_link::finalizeSubprograms(*module);
  
  std::error_code ec;
  raw_fd_ostream graph(Graph, ec);
  if (ec) return 1;
  graph << "caller\tcallee\tkind\n";
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
        if (callee && callee->isIntrinsic()) continue;
        graph << function.getName() << '\t' << (callee ? callee->getName() : "?") << '\t'
              << (!callee ? "indirect_or_machine" : callee->isDeclaration() ? "import_boundary" : "compiled_direct") << '\n';
      }
  raw_fd_ostream output(Output, ec, sys::fs::OF_None);
  if (ec) return 1;
  WriteBitcodeToFile(*module, output);
}
