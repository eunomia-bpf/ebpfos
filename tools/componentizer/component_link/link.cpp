// SPDX-License-Identifier: GPL-2.0-only
// Extract one component from source IR, before native import lowering.
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/SHA256.h"
#include "llvm/ADT/StringExtras.h"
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
#include "../../ownership/btf_model.h"
#include <bpf/libbpf.h>
#include <fstream>
#include <map>
#include <set>
#include <vector>
#include <zlib.h>
using namespace llvm;
static cl::opt<std::string> Input("input");
static cl::opt<std::string> Units("units", cl::desc("Per-function unit TSV (function, unit); replaces input"));
static cl::list<std::string> UnitPlugins("unit-pass-plugin", cl::desc("LLVM pass plugin for each selected unit before state merging"), cl::ZeroOrMore);
static cl::opt<std::string> UnitPasses("unit-passes", cl::desc("LLVM pass pipeline for each selected unit before state merging"));
static cl::opt<std::string> Members("members");
static cl::opt<std::string> Output("out");
static cl::opt<std::string> Graph("graph");
static cl::opt<std::string> Manifest("manifest", cl::desc("M3 component manifest (JSON or gzip)"));
static cl::opt<std::string> Packages("packages", cl::desc("Selected package directories, one per line (diagnostic load plan)"));
static cl::opt<std::string> Coverage("coverage", cl::desc("Optional per-function census TSV"));
static cl::opt<std::string> Cohort("cohort", cl::desc("Function-set TSV without compilation/admission measurements; replaces coverage"));
static cl::opt<std::string> PlanOutput("plan-out", cl::desc("Resolved component plan JSON"));
static cl::opt<std::string> Component("component", cl::desc("Select members from this manifest component"));
static cl::opt<std::string> ProviderComponents("provider-components", cl::desc("Available component IDs, one per line; empty file keeps outside calls native"));
static cl::opt<std::string> ImageBtf("image-btf", cl::desc("Check resolved contracts against this loading image's binary BTF"));
static cl::opt<std::string> LinkedObject("linked-object", cl::desc("Check compiled typed exports in this linked ELF object"));
static cl::opt<std::string> EntryPairs("entry-pairs", cl::desc("C++-emitted source/admission-root/typed-export TSV for linked-object"));
static cl::opt<std::string> LinkedComponents("linked-components", cl::desc("Compiled component collection TSV (component, object, entry_pairs, inventory)"));
static cl::opt<bool> CompiledEntries("compiled-entries", cl::desc("Select compiler-emitted entries for manifest exports"));
static cl::opt<std::string> EntriesOutput("entries-out", cl::desc("Write selected source symbol / entry / member policy TSV"));
static cl::opt<std::string> EntryPairsOutput("entry-pairs-out", cl::desc("Write compiler admission-root / typed-export pairs TSV"));
static cl::opt<std::string> PublicAPIOutput("public-api-out", cl::desc("Write defined global functions and libbpf data exports to retain during internalization"));
static cl::list<std::string> Entries("entry", cl::ZeroOrMore);
static cl::opt<bool> Scalar("scalar-diagnostic", cl::init(false));
static cl::opt<bool> ScalarEntries("scalar-entries", cl::init(false));
static cl::opt<std::string> Layout("layout", cl::init(""));
static cl::opt<std::string> StubImports("stub-imports", cl::init(""));
static cl::opt<std::string> StaticMembers("static-members", cl::init(""));
static cl::opt<std::string> CallerContextRetry("caller-context-retry", cl::desc("Retry one lowered global member with static caller-context linkage; no extraction"));
static cl::opt<bool> EntryDebug("entry-debug", cl::init(false));
static cl::opt<std::string> Inventory("inventory", cl::init(""));
static cl::opt<std::string> NativeAddresses("native-addresses", cl::init(""));
static cl::opt<std::string> NativeBtf("native-btf-functions", cl::init(""));
static cl::opt<std::string> ComponentImports("component-imports", cl::init(""));
static cl::opt<std::string> ScopeJoins("scope-joins", cl::init(""));
static cl::opt<bool> DeriveCut("derive-cut-components", cl::desc("Add call-graph diagnostic groups for unassigned census units"));
static cl::opt<std::string> CutSelection("cut-selection", cl::init("admitted"),
  cl::desc("Cut candidates: admitted (default) or compiled; neither implies linked admission"));
static cl::opt<std::string> CutManifest("cut-manifest-out", cl::desc("Write manifest including C++-derived cut diagnostic groups"));

static bool nativeContextEntry(const Function &function) {
  auto *record = function.getMetadata("ebpfos.route.context.entry");
  auto *mode = record && record->getNumOperands() == 10
    ? dyn_cast_or_null<MDString>(record->getOperand(9)) : nullptr;
  return mode && mode->getString() == "native-context";
}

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

// Parsing cached units in one context gives identified structs distinct LLVM
// identities. Check their complete IR shapes before the ordinary LLVM linker
// remaps them; opaque pointers still say nothing about a pointee's contract.
// BTF/type-version checks for component imports remain separate.
static bool sameUnitType(Type *left, Type *right,
                         std::set<std::pair<Type *, Type *>> &seen) {
  if (left == right) return true;
  if (left->getTypeID() != right->getTypeID()) return false;
  if (!seen.emplace(left, right).second) return true;
  if (auto *integer = dyn_cast<IntegerType>(left))
    return integer->getBitWidth() == cast<IntegerType>(right)->getBitWidth();
  if (auto *pointer = dyn_cast<PointerType>(left))
    return pointer->getAddressSpace() == cast<PointerType>(right)->getAddressSpace();
  if (auto *structure = dyn_cast<StructType>(left)) {
    auto *other = cast<StructType>(right);
    if (structure->isOpaque() || other->isOpaque() ||
        structure->isPacked() != other->isPacked()) return false;
  } else if (auto *array = dyn_cast<ArrayType>(left)) {
    if (array->getNumElements() != cast<ArrayType>(right)->getNumElements()) return false;
  } else if (auto *vector = dyn_cast<VectorType>(left)) {
    if (vector->getElementCount() != cast<VectorType>(right)->getElementCount()) return false;
  } else if (auto *function = dyn_cast<FunctionType>(left)) {
    if (function->isVarArg() != cast<FunctionType>(right)->isVarArg()) return false;
  } else {
    // Primitive types are context-unique and were handled by pointer equality.
    // Do not guess layouts for target-specific extension types.
    return false;
  }
  if (left->getNumContainedTypes() != right->getNumContainedTypes()) return false;
  for (unsigned i = 0; i < left->getNumContainedTypes(); ++i)
    if (!sameUnitType(left->getContainedType(i), right->getContainedType(i), seen)) return false;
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
      if (!inserted && found->second != destination) return false;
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

static AttributeList importABI(const CallBase &call) {
  auto &context = call.getContext();
  auto select = [&](unsigned index) {
    SmallVector<Attribute> selected;
    for (auto kind : ABIAttributes)
      if (auto attr = call.getAttributes().getAttributeAtIndex(index, kind); attr.isValid())
        selected.push_back(attr);
    if (storageABI(call.getAttributes(), index))
      if (auto attr = call.getAttributes().getAttributeAtIndex(index, Attribute::Alignment); attr.isValid())
        selected.push_back(attr);
    return AttributeSet::get(context, selected);
  };
  SmallVector<AttributeSet> parameters;
  for (unsigned index = 1; index <= call.getFunctionType()->getNumParams(); ++index)
    parameters.push_back(select(index));
  return AttributeList::get(context, AttributeSet(), select(AttributeList::ReturnIndex), parameters);
}

// A replaceable call acquires an epoch and may reach a different component
// implementation. Native body effects inferred on both definitions and call
// sites no longer describe that path. In particular, a stale pure call to an
// intermediate member can otherwise discard its pending L1 import entirely.
static void discardNativePurity(Module &module) {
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

static bool readNativeAddresses(std::map<std::string, uint64_t> &result) {
  if (NativeAddresses.empty()) return true;
  std::ifstream input(NativeAddresses);
  if (!input) { errs() << "cannot read native addresses\n"; return false; }
  std::string symbol, hex;
  while (input >> symbol) {
    uint64_t address;
    if (!(input >> hex) || StringRef(hex).getAsInteger(16, address)) {
      errs() << "invalid native address: " << symbol << '\n'; return false;
    }
    auto [found, inserted] = result.emplace(symbol, address);
    if (!inserted && found->second != address) {
      errs() << "ambiguous native address: " << symbol << '\n'; return false;
    }
  }
  return true;
}

// Manifest records come from M3's BTF discovery, not from parsing C or IR text.
// This is a link plan, not admission or an ownership proof. Native candidates
// still require U's counted binding; resolved components require L1 entries.
class ComponentPlan {
  json::Value manifest = nullptr;
  std::map<std::string, const json::Object *> components;
  using Strings = std::set<std::string>;
  using Versions = std::map<std::string, json::Value>;
  using Dependencies = std::map<std::string, Strings>;
  std::map<std::string, Strings> owners;
  std::map<std::string, Strings> exportOwners;
  std::map<std::string, std::pair<bool, bool>> cohort;
  json::Object result;
  std::unique_ptr<e2::BtfModel> image;
  std::vector<std::string> packages;

  static std::string path(StringRef directory, StringRef file) {
    SmallString<256> result(directory);
    sys::path::append(result, file);
    return result.str().str();
  }
  static bool tableSymbols(StringRef file, Strings &symbols) {
    std::ifstream input(file.str());
    std::string line;
    if (!input || !std::getline(input, line)) {
      errs() << "cannot read package table: " << file << '\n'; return false;
    }
    SmallVector<StringRef> fields;
    StringRef(line).rtrim("\r").split(fields, '\t');
    auto column = llvm::find(fields, "symbol");
    if (column == fields.end()) { errs() << "package table lacks symbol: " << file << '\n'; return false; }
    unsigned index = column - fields.begin(), width = fields.size();
    while (std::getline(input, line)) {
      fields.clear(); StringRef(line).rtrim("\r").split(fields, '\t');
      if (fields.size() != width || fields[index].empty() || !symbols.insert(fields[index].str()).second) {
        errs() << "malformed or duplicate package symbol: " << file << '\n'; return false;
      }
    }
    return true;
  }
  bool readPackages() {
    std::ifstream input(Packages);
    if (!input) { errs() << "cannot read packages: " << Packages << '\n'; return false; }
    json::Array entries;
    std::string directory;
    Strings exported;
    while (std::getline(input, directory)) {
      directory = StringRef(directory).rtrim("\r").str();
      if (directory.empty()) continue;
      Strings exports, members;
      if (!tableSymbols(path(directory, "entries.tsv"), exports)) return false;
      std::string membersPath = path(directory, "members.tsv");
      if (sys::fs::exists(membersPath)) {
        if (!tableSymbols(membersPath, members)) return false;
      } else members = exports;
      for (const auto &symbol : exports) {
        if (!members.count(symbol)) { errs() << "package export is not a member: " << symbol << '\n'; return false; }
        if (!exported.insert(symbol).second) { errs() << "duplicate selected export: " << symbol << '\n'; return false; }
      }
      json::Object component;
      std::string interfaces = path(directory, "interfaces.json");
      if (sys::fs::exists(interfaces)) {
        auto value = e2::readJson(interfaces);
        if (!value.getAsObject()) { errs() << "malformed package interfaces\n"; return false; }
        component = std::move(*value.getAsObject());
      } else {
        component["exports"] = json::Array(); component["imports"] = json::Array();
      }
      std::string contract = path(directory, "component-contract.json");
      if (sys::fs::exists(contract)) {
        auto value = e2::readJson(contract);
        auto *object = value.getAsObject();
        if (!object) { errs() << "malformed package component contract\n"; return false; }
        for (StringRef key : {"read_type_versions", "write_type_versions"})
          if (auto *versions = object->get(key)) component[key] = *versions;
      }
      std::string ident = std::to_string(packages.size());
      component["id"] = ident;
      component["member_functions"] = array(members);
      // Copied private members do not become independently bindable exports.
      for (const auto &symbol : exports) owners[symbol].insert(ident);
      entries.push_back(std::move(component)); packages.push_back(directory);
    }
    if (packages.empty()) { errs() << "empty package selection\n"; return false; }
    manifest = json::Object{{"components", std::move(entries)}};
    return true;
  }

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
  static bool versions(const json::Object &component, Versions &result,
                       std::string &reason) {
    for (StringRef key : {"read_type_versions", "write_type_versions"}) {
      auto *entries = component.getObject(key);
      if (!entries) continue;
      for (const auto &entry : *entries) {
        std::string name = entry.first.str();
        auto found = result.find(name);
        if (found != result.end() && found->second != entry.second) {
          reason = "conflicting type version: " + name; return false;
        }
        result.insert_or_assign(name, entry.second);
      }
    }
    return true;
  }
  static bool interfaceVersions(const json::Array &entries, Versions &result,
                                std::string &reason) {
    bool first = true;
    for (const auto &value : entries) {
      auto *entry = value.getAsObject();
      auto *types = entry ? entry->getObject("type_versions") : nullptr;
      if (!types) { reason = "missing interface type versions"; return false; }
      Versions candidate;
      for (const auto &type : *types) candidate.emplace(type.first.str(), type.second);
      if (!first && result != candidate) {
        reason = "ambiguous interface type versions"; return false;
      }
      result = std::move(candidate);
      first = false;
    }
    if (first) { reason = "ambiguous interface type versions"; return false; }
    for (const auto &[name, version] : result)
      if (!version.getAsString() || version.getAsString()->empty()) {
        reason = "unknown interface type version"; return false;
      }
    return true;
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
    if (matches != 1) { reason = "missing or ambiguous export"; return false; }
    auto *imports = item.getArray("btf");
    auto *exports = match->getArray("btf");
    Strings imported = prototypes(imports), exported = prototypes(exports);
    if (!imports || !exports || imported.size() != 1 || imported != exported) {
      reason = "missing, ambiguous or mismatched BTF function type"; return false;
    }
    Versions importTypes, exportTypes, left, right, shared;
    if (!interfaceVersions(*imports, importTypes, reason) ||
        !interfaceVersions(*exports, exportTypes, reason)) return false;
    if (importTypes != exportTypes) {
      reason = "interface type version mismatch"; return false;
    }
    if (!versions(importer, left, reason) || !versions(exporter, right, reason)) return false;
    for (const auto &[name, value] : left) {
      auto found = right.find(name);
      if (found == right.end()) continue;
      if (!value.getAsString() || value.getAsString()->empty() || value != found->second) {
        reason = "shared type version mismatch or unknown: " + name; return false;
      }
      shared.emplace(name, value);
    }
    record = json::Object{{"importer", string(importer, "id")},
      {"exporter", string(exporter, "id")}, {"symbol", string(item, "symbol")},
      {"btf_prototype", *imported.begin()}, {"interface_type_versions", object(importTypes)},
      {"shared_type_versions", object(shared)}};
    return true;
  }
  bool imageBinding(const json::Object &record, std::string &reason) const {
    if (!image) return true;
    auto found = image->functions.find(string(record, "symbol"));
    json::Array entries;
    if (found != image->functions.end())
      for (const auto &entry : found->second) entries.push_back(json::Object(entry));
    Strings actual = prototypes(&entries);
    if (actual.size() != 1 || *actual.begin() != string(record, "btf_prototype")) {
      reason = "loading image BTF function type mismatch or unavailable"; return false;
    }
    Versions expectedTypes, actualTypes;
    for (const auto &entry : *record.getObject("interface_type_versions"))
      expectedTypes.emplace(entry.first.str(), entry.second);
    if (!interfaceVersions(entries, actualTypes, reason)) {
      reason = "loading image " + reason; return false;
    }
    if (actualTypes != expectedTypes) {
      reason = "loading image interface type version mismatch"; return false;
    }
    for (const auto &entry : *record.getObject("shared_type_versions")) {
      Strings versions;
      auto layouts = image->layouts.find(entry.first.str());
      if (layouts != image->layouts.end())
        for (const auto &layout : layouts->second) versions.insert(layout.version);
      if (versions.size() != 1 || !entry.second.getAsString() ||
          *versions.begin() != *entry.second.getAsString()) {
        reason = "loading image shared type version mismatch or unavailable: " + entry.first.str();
        return false;
      }
    }
    return true;
  }
  static json::Array loadOrder(const Dependencies &dependencies) {
    // Tarjan emits dependency SCCs before their importers. No recursive loader
    // calls: a cyclic group loads all stubs, then binds, then publishes together.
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
        {"stubs_first", members.size() > 1 || dependencies.at(node).count(node) != 0}});
    };
    for (const auto &[node, edges] : dependencies)
      if (!number.count(node)) visit(visit, node);
    return groups;
  }

  bool deriveCut(json::Array &entries) {
    if (!image || Units.empty() || Coverage.empty()) {
      errs() << "cut derivation requires units, coverage and image-btf\n"; return false;
    }
    Strings assigned, selected;
    for (const auto &value : entries) {
      auto *component = value.getAsObject();
      auto *members = component ? component->getArray("member_functions") : nullptr;
      if (!members) { errs() << "malformed manifest component\n"; return false; }
      for (const auto &member : *members) {
        auto name = member.getAsString();
        if (!name) { errs() << "malformed component member\n"; return false; }
        assigned.insert(name->str());
      }
    }
    const bool compiledCandidates = CutSelection == "compiled";
    for (const auto &[name, status] : cohort)
      if ((compiledCandidates ? status.first : status.second) && !assigned.count(name))
        selected.insert(name);
    std::ifstream input(Units);
    std::string line;
    if (!input || !std::getline(input, line)) { errs() << "cannot read cut units\n"; return false; }
    SmallVector<StringRef> columns;
    StringRef(line).rtrim("\r").split(columns, '\t');
    auto symbol = llvm::find(columns, "function"), file = llvm::find(columns, "unit");
    if (symbol == columns.end() || file == columns.end()) {
      errs() << "cut units need function and unit columns\n"; return false;
    }
    unsigned si = symbol - columns.begin(), fi = file - columns.begin(), width = columns.size();
    std::map<std::string, std::string> paths;
    while (std::getline(input, line)) {
      SmallVector<StringRef> fields;
      StringRef(line).rtrim("\r").split(fields, '\t');
      if (fields.size() != width) { errs() << "malformed cut unit row\n"; return false; }
      if (!selected.count(fields[si].str())) continue;
      if (fields[fi].empty() || !paths.emplace(fields[si].str(), fields[fi].str()).second) {
        errs() << "missing or duplicate cut unit\n"; return false;
      }
    }
    Dependencies calls, neighbors, retainedLocals;
    for (const auto &name : selected) { calls[name]; neighbors[name]; }
    for (const auto &name : selected) {
      auto found = paths.find(name);
      if (found == paths.end()) {
        errs() << "missing " << CutSelection << " cut unit: " << name << '\n'; return false;
      }
      SmallString<256> path(found->second);
      if (!sys::path::is_absolute(path)) {
        path = sys::path::parent_path(Units); sys::path::append(path, found->second);
      }
      LLVMContext context;
      SMDiagnostic error;
      auto unit = parseIRFile(path, error, context);
      if (!unit) { error.print("cut component", errs()); return false; }
      auto *root = unit->getFunction(name);
      if (!root || root->isDeclaration()) { errs() << "missing cut root: " << name << '\n'; return false; }
      // A cut root can retain private bodies that have no callable native BTF
      // contract. Their own calls are part of this compiled unit, not native
      // imports of those private helpers. Follow only producer-marked local
      // definitions; never expand an arbitrary whole-source call closure.
      SmallPtrSet<Function *, 32> seen;
      SmallVector<Function *> pending{root};
      auto edge = [&](StringRef symbol) {
        auto *callee = unit->getFunction(symbol);
        if (callee && callee->isIntrinsic()) return;
        // An admitted root or M3-assigned function remains a graph boundary
        // even when U retains a compiled-provider copy in this caller cache.
        if (callee && !selected.count(symbol.str()) && !assigned.count(symbol.str()) &&
            !callee->isDeclaration() && callee->getMetadata("ebpfos.cut.retain")) {
          retainedLocals[name].insert(symbol.str());
          pending.push_back(callee);
        } else calls[name].insert(symbol.str());
      };
      while (!pending.empty()) {
        auto *function = pending.pop_back_val();
        if (!seen.insert(function).second) continue;
        for (Instruction &instruction : instructions(function)) if (auto *call = dyn_cast<CallBase>(&instruction)) {
          if (auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts()))
            edge(callee->getName());
          if (auto *inventory = call->getMetadata("ebpfos.indirect.targets"))
            for (unsigned i = 1; i < inventory->getNumOperands(); ++i) {
              auto *record = dyn_cast_or_null<MDNode>(inventory->getOperand(i));
              auto *target = record && record->getNumOperands() ? dyn_cast_or_null<MDString>(record->getOperand(0)) : nullptr;
              if (!target) { errs() << "malformed cut call inventory: " << name << '\n'; return false; }
              edge(target->getString());
            }
        }
      }
      for (const auto &callee : calls[name]) if (selected.count(callee)) {
        neighbors[name].insert(callee); neighbors[callee].insert(name);
      }
    }
    Strings visited;
    unsigned groups = 0;
    for (const auto &name : selected) {
      if (visited.count(name)) continue;
      Strings members, imports, locals;
      std::vector<std::string> pending{name};
      while (!pending.empty()) {
        auto next = pending.back(); pending.pop_back();
        if (!visited.insert(next).second) continue;
        members.insert(next);
        for (const auto &other : neighbors[next]) pending.push_back(other);
      }
      json::Array exports, imported;
      for (const auto &member : members) {
        auto found = image->functions.find(member);
        if (found == image->functions.end() || found->second.size() != 1) {
          errs() << "cut export lacks unique image BTF: " << member << '\n'; return false;
        }
        json::Array types;
        types.push_back(json::Object(found->second.front()));
        exports.push_back(json::Object{{"symbol", member}, {"btf", std::move(types)}});
        locals.insert(retainedLocals[member].begin(), retainedLocals[member].end());
        for (const auto &callee : calls[member]) if (!members.count(callee)) imports.insert(callee);
      }
      for (const auto &callee : imports) {
        json::Array types;
        if (auto found = image->functions.find(callee); found != image->functions.end())
          for (const auto &type : found->second) types.push_back(json::Object(type));
        imported.push_back(json::Object{{"symbol", callee}, {"btf", std::move(types)}});
      }
      for (const auto &member : members) locals.erase(member);
      json::Object component{{"id", "cut:" + *members.begin()},
        {"member_functions", array(members)}, {"exports", std::move(exports)},
        {"imports", std::move(imported)}, {"ownership", "unassigned_callgraph_diagnostic"},
        {"cut_selection", CutSelection.getValue()}};
      if (!locals.empty()) component["retained_local_functions"] = array(locals);
      entries.push_back(std::move(component));
      ++groups;
    }
    errs() << "LK_CUT_GROUPS groups=" << groups << ' ' << CutSelection
           << "_unassigned_members=" << selected.size()
           << " ownership=unproved linked_admission=not_run\n";
    return true;
  }

public:
  bool read() {
    if (!ImageBtf.empty()) image = std::make_unique<e2::BtfModel>(ImageBtf);
    if (!Packages.empty()) {
      if (!readPackages()) return false;
    } else {
      gzFile file = gzopen(Manifest.c_str(), "rb");
      if (!file) { errs() << "cannot read manifest: " << Manifest << '\n'; return false; }
      std::string text;
      char buffer[65536];
      int count;
      while ((count = gzread(file, buffer, sizeof(buffer))) > 0) text.append(buffer, count);
      if (count < 0) {
        int code;
        errs() << "manifest read: " << gzerror(file, &code) << '\n';
        gzclose(file); return false;
      }
      if (gzclose(file) != Z_OK) { errs() << "manifest close failed\n"; return false; }
      auto parsed = json::parse(text);
      if (!parsed) { errs() << "manifest JSON: " << toString(parsed.takeError()) << '\n'; return false; }
      manifest = std::move(*parsed);
    }
    auto *root = manifest.getAsObject();
    auto *entries = root ? root->getArray("components") : nullptr;
    if (!entries) { errs() << "manifest has no components\n"; return false; }
    auto indexComponents = [&]() -> bool {
      for (const auto &value : *entries) {
        auto *component = value.getAsObject();
        if (!component || string(*component, "id").empty() ||
            !component->getArray("member_functions")) {
          errs() << "malformed manifest component\n"; return false;
        }
        if (!components.emplace(string(*component, "id"), component).second) {
          errs() << "duplicate component ID: " << string(*component, "id") << '\n'; return false;
        }
      }
      if (packages.empty()) for (const auto &[ident, component] : components)
        for (const auto &member : *component->getArray("member_functions")) {
          auto symbol = member.getAsString();
          if (!symbol) { errs() << "malformed component member\n"; return false; }
          owners[symbol->str()].insert(ident);
        }
      // Membership diagnoses ownership and selects bodies; only an explicitly
      // exported interface can satisfy another component's import. Private
      // copies in other components must not make that callable export ambiguous.
      for (const auto &[ident, component] : components)
        if (auto *exports = component->getArray("exports"))
          for (const auto &value : *exports) {
            auto *entry = value.getAsObject();
            if (!entry || string(*entry, "symbol").empty()) {
              errs() << "malformed component export\n"; return false;
            }
            std::string symbol = string(*entry, "symbol");
            // Selected packages additionally need an actual entry-table export;
            // an interface for a copied private body is not a callable program.
            if (packages.empty() || owners[symbol].count(ident))
              exportOwners[symbol].insert(ident);
          }
      return true;
    };
    unsigned compiled = 0, admitted = 0;
    if (!Coverage.empty() || !Cohort.empty()) {
      const bool measured = !Coverage.empty();
      std::ifstream census(measured ? Coverage : Cohort);
      std::string line;
      if (!census || !std::getline(census, line)) { errs() << "cannot read coverage\n"; return false; }
      SmallVector<StringRef> fields;
      StringRef(line).rtrim("\r").split(fields, '\t');
      std::map<std::string, unsigned> columns;
      for (unsigned i = 0; i < fields.size(); ++i) columns[fields[i].str()] = i;
      bool unified = measured && columns.count("first_failure_stage");
      SmallVector<StringRef> needed = !measured ? SmallVector<StringRef>{"function"} : unified
        ? SmallVector<StringRef>{"function", "first_failure_stage", "first_failure"}
        : SmallVector<StringRef>{"function", "bpf_codegen", "verified"};
      for (StringRef required : needed)
        if (!columns.count(required.str())) { errs() << "coverage lacks " << required << '\n'; return false; }
      while (std::getline(census, line)) {
        fields.clear(); StringRef(line).rtrim("\r").split(fields, '\t');
        if (fields.size() != columns.size()) { errs() << "malformed coverage row\n"; return false; }
        auto beyondBuild = [](StringRef stage) {
          return stage == "link" || stage == "open" || stage == "resolve" || stage == "load" || stage == "publish" ||
                 stage == "substitute" || stage == "workload";
        };
        StringRef failure = unified ? fields[columns.at("first_failure_stage")] : "";
        StringRef pending = unified && columns.count("pending_stage") ? fields[columns.at("pending_stage")] : "";
        bool completed = unified && failure.empty() && pending.empty();
        bool codegen = measured && (unified ? completed || beyondBuild(failure) || beyondBuild(pending)
                               : fields[columns.at("bpf_codegen")] == "pass");
        // Unified reports distinguish compiler-side link failures from actual
        // ELF relocation failures. The stage alone cannot say whether an
        // object exists: R's c58 round has 44 pre-codegen link failures.
        if (unified && columns.count("compiler_emitted")) {
          auto emitted = fields[columns.at("compiler_emitted")];
          codegen = emitted == "1"; // Empty is unmeasured, not an emitted object.
        }
        bool verified = measured && (unified ? completed || failure == "publish" || failure == "substitute" ||
            failure == "workload" || pending == "publish" || pending == "substitute" || pending == "workload"
            : fields[columns.at("verified")] == "pass");
        cohort[fields[columns.at("function")].str()] = {codegen, verified};
        compiled += codegen; admitted += verified;
      }
    }
    if (DeriveCut && !deriveCut(*entries)) return false;
    if (!indexComponents()) return false;
    Strings providers;
    if (!ProviderComponents.empty()) {
      std::ifstream input(ProviderComponents);
      if (!input) { errs() << "cannot read provider components\n"; return false; }
      std::string ident;
      while (input >> ident) {
        if (!components.count(ident)) {
          errs() << "unknown provider component: " << ident << '\n'; return false;
        }
        providers.insert(ident);
      }
    }
    if (!CutManifest.empty()) e2::writeJson(CutManifest, manifest);
    std::map<std::string, Strings> selected;
    json::Object ambiguous;
    json::Array unassigned;
    unsigned assigned = 0;
    for (const auto &[symbol, status] : cohort) {
      const auto &candidates = owners[symbol];
      if (candidates.empty()) unassigned.push_back(symbol);
      else if (candidates.size() > 1) ambiguous[symbol] = array(candidates);
      else { selected[*candidates.begin()].insert(symbol); ++assigned; }
    }
    Dependencies dependencies, importers;
    for (const auto &[ident, component] : components) {
      dependencies[ident]; importers[ident];
    }
    json::Array bindings, refused, native;
    unsigned imageRefused = 0;
    for (const auto &[ident, component] : components) {
      auto *imports = component->getArray("imports");
      if (!imports) continue;
      for (const auto &value : *imports) {
        auto *item = value.getAsObject();
        if (!item || string(*item, "symbol").empty()) { errs() << "malformed component import\n"; return false; }
        std::string symbol = string(*item, "symbol");
        Strings candidates = exportOwners[symbol];
        if (!ProviderComponents.empty()) {
          for (auto it = candidates.begin(); it != candidates.end(); )
            if (!providers.count(*it)) it = candidates.erase(it);
            else ++it;
          if (candidates.empty()) {
            native.push_back(json::Object{{"importer", ident}, {"symbol", symbol},
              {"kind", "native_candidate_requires_counted_U_binding"},
              {"unavailable_manifest_exporters", array(exportOwners[symbol])}});
            continue;
          }
        }
        if (candidates.empty()) {
          if (!packages.empty()) {
            refused.push_back(json::Object{{"importer", ident}, {"symbol", symbol},
              {"reason", "unbound selected component import"}}); continue;
          }
          if (!owners[symbol].empty()) {
            refused.push_back(json::Object{{"importer", ident}, {"symbol", symbol},
              {"reason", "missing or ambiguous export"}}); continue;
          }
          native.push_back(json::Object{{"importer", ident}, {"symbol", symbol},
            {"kind", "native_candidate_requires_counted_U_binding"}}); continue;
        }
        if (candidates.size() > 1) {
          refused.push_back(json::Object{{"importer", ident}, {"symbol", symbol},
            {"reason", "ambiguous_export_owner"}, {"candidates", array(candidates)}}); continue;
        }
        std::string exporter = *candidates.begin(), reason;
        if (!packages.empty() && ident == exporter) {
          refused.push_back(json::Object{{"importer", ident}, {"symbol", symbol},
            {"reason", "component import is a local member"}}); continue;
        }
        json::Object record;
        if (!binding(*component, *item, *components.at(exporter), record, reason)) {
          refused.push_back(json::Object{{"importer", ident}, {"symbol", symbol},
            {"reason", reason}}); continue;
        }
        if (!imageBinding(record, reason)) {
          refused.push_back(json::Object{{"importer", ident}, {"symbol", symbol},
            {"reason", reason}}); ++imageRefused; continue;
        }
        bindings.push_back(std::move(record)); importers[exporter].insert(ident);
        if (ident != exporter) dependencies[ident].insert(exporter);
      }
    }
    json::Array candidates;
    for (const auto &[ident, members] : selected) {
      unsigned codegen = 0, verified = 0;
      for (const auto &member : members) { codegen += cohort.at(member).first; verified += cohort.at(member).second; }
      auto *ownership = components.at(ident)->get("ownership");
      candidates.push_back(json::Object{{"id", ident}, {"selected_cohort_members", array(members)},
        {"all_members", *components.at(ident)->get("member_functions")},
        {"ownership", ownership ? *ownership : json::Value(nullptr)},
        {"per_function_compiled", codegen}, {"per_function_admitted", verified}});
    }
    json::Object reverse;
    for (const auto &[ident, users] : importers) reverse[ident] = array(users);
    size_t ambiguousCount = ambiguous.size(), unassignedCount = unassigned.size();
    result = json::Object{{"schema", "ebpfos-component-link-plan-1"}, {"scope", "static diagnostic"},
      {"components", std::move(candidates)}, {"ambiguous_members", std::move(ambiguous)},
      {"unassigned_members", std::move(unassigned)}, {"bindings", std::move(bindings)},
      {"refused_bindings", std::move(refused)}, {"native_candidates", std::move(native)},
      {"dependency_order", loadOrder(dependencies)}, {"replacement_importers", std::move(reverse)},
      {"summary", json::Object{{"cohort", cohort.size()}, {"uniquely_assigned", assigned},
        {"ambiguous", ambiguousCount},
        {"unassigned", unassignedCount}, {"selected_component_candidates", selected.size()},
        {"per_function_compiled", compiled}, {"per_function_admitted", admitted}}}};
    if (!Cohort.empty()) result["coverage_status"] = "not_measured";
    if (!ProviderComponents.empty())
      result["provider_selection"] = json::Object{{"components", array(providers)},
        {"scope", "supplied availability; actual ELF contracts, stock admission and publication remain separate"}};
    if (image)
      result["image_binding_check"] = json::Object{
        {"accepted", result.getArray("bindings")->size()}, {"refused", imageRefused},
        {"scope", "manifest contracts against supplied binary BTF; not loaded-program admission"}};
    if (!packages.empty()) {
      json::Array order, paths, inventory;
      for (const auto &group : *result.getArray("dependency_order"))
        for (const auto &ident : *group.getAsObject()->getArray("components"))
          order.push_back(std::stoll(ident.getAsString()->str()));
      for (unsigned index = 0; index < packages.size(); ++index) {
        const auto &directory = packages[index];
        std::string ident = std::to_string(index);
        Strings entries;
        for (const auto &[symbol, candidates] : owners)
          if (candidates.count(ident)) entries.insert(symbol);
        paths.push_back(directory);
        inventory.push_back(json::Object{{"id", ident}, {"directory", directory},
          {"member_functions", *components.at(ident)->get("member_functions")},
          {"entry_symbols", array(entries)}});
      }
      result["load_order"] = std::move(order);
      result["package_paths"] = std::move(paths);
      result["package_components"] = std::move(inventory);
      result["cycle_stubs"] = "stable L1 entry stubs precede publication; load every object before binding export handles";
      result["replacement"] = "rebind exporter handle; importer programs remain loaded";
    }
    return true;
  }
  bool acceptedPackages() const {
    for (const auto &value : *result.getArray("refused_bindings")) {
      const auto &record = *value.getAsObject();
      errs() << "package import refused: " << string(record, "symbol") << ": " << string(record, "reason") << '\n';
    }
    return result.getArray("refused_bindings")->empty();
  }
  bool verifyPackages() {
    if (!image) return true;
    auto prototype = [](e2::BtfModel &model, const std::string &symbol) -> const btf_type * {
      auto found = model.functions.find(symbol);
      if (found == model.functions.end() || found->second.size() != 1) return nullptr;
      auto id = found->second.front().getInteger("btf_id");
      return id ? model.type(model.type(*id)->type) : nullptr;
    };
    auto sameType = [](e2::BtfModel &left, uint32_t a, e2::BtfModel &right, uint32_t b) {
      return left.shape(a, true) == right.shape(b, true);
    };
    auto sameFunction = [&](e2::BtfModel &local, const std::string &name,
                            const std::string &source) {
      auto *actual = prototype(local, name), *expected = prototype(*image, source);
      return actual && expected && sameType(local, actual->type, *image, expected->type) &&
        btf_vlen(actual) == btf_vlen(expected) && [&] {
          for (unsigned i = 0; i < btf_vlen(actual); ++i)
            if (!sameType(local, btf_params(actual)[i].type, *image, btf_params(expected)[i].type)) return false;
          return true;
        }();
    };
    for (unsigned index = 0; index < packages.size(); ++index) {
      const auto &component = *components.at(std::to_string(index));
      e2::BtfModel local(path(packages[index], "component.o"));
      const auto *members = component.getArray("members");
      if (!members) members = component.getArray("exports");
      if (!members) { errs() << "package has no member interfaces\n"; return false; }
      Strings checked;
      for (const auto &value : *members) {
        auto *item = value.getAsObject();
        if (!item || string(*item, "symbol").empty() || !item->getArray("btf")) {
          errs() << "malformed package member interface\n"; return false;
        }
        std::string symbol = string(*item, "symbol"), reason;
        if (!checked.insert(symbol).second) { errs() << "duplicate package member interface: " << symbol << '\n'; return false; }
        Versions types, shared;
        Strings signatures = prototypes(item->getArray("btf"));
        if (signatures.size() != 1 || !interfaceVersions(*item->getArray("btf"), types, reason) ||
            !versions(component, shared, reason)) {
          errs() << "invalid package member contract: " << symbol << ": " << reason << '\n'; return false;
        }
        json::Object record{{"symbol", symbol}, {"btf_prototype", *signatures.begin()},
          {"interface_type_versions", object(types)}, {"shared_type_versions", object(shared)}};
        if (!imageBinding(record, reason)) {
          errs() << "package member refused: " << symbol << ": " << reason << '\n'; return false;
        }
        auto *lowerings = component.getObject("member_lowerings");
        auto lowering = lowerings ? lowerings->getString(symbol) : std::nullopt;
        if (lowerings && lowerings->get(symbol) && !lowering) {
          errs() << symbol << ": malformed compiler-private member ABI\n"; return false;
        }
        if (!lowering) {
          if (!sameFunction(local, symbol, symbol)) {
            errs() << symbol << ": actual export/image BTF function type mismatch\n"; return false;
          }
          continue;
        }
        // Retain the historical indirect-pass private ABI check without raw
        // BTF text parsing. This is a diagnostic, not an entry ABI adapter.
        if (*lowering != "indirect-void-status-output") {
          errs() << symbol << ": unsupported compiler-private member ABI\n"; return false;
        }
        auto *actual = prototype(local, symbol), *expected = prototype(*image, symbol);
        if (!actual || !expected || actual->type || expected->type ||
            btf_vlen(actual) != btf_vlen(expected) + 1) {
          errs() << symbol << ": actual lowered member/source BTF function type mismatch\n"; return false;
        }
        for (unsigned i = 0; i < btf_vlen(expected); ++i)
          if (!sameType(local, btf_params(actual)[i].type, *image, btf_params(expected)[i].type)) {
            errs() << symbol << ": actual lowered member/source argument mismatch\n"; return false;
          }
        uint32_t output = local.resolve(btf_params(actual)[btf_vlen(expected)].type);
        const auto *pointer = local.type(output);
        uint32_t status = btf_is_ptr(pointer) ? local.resolve(pointer->type) : 0;
        const auto *structure = local.type(status);
        if (local.shape(btf_params(actual)[btf_vlen(expected)].type, true) != "ptr(struct ebpfos_indirect_result)" ||
            !status || !btf_is_struct(structure) || local.name(status) != "ebpfos_indirect_result" ||
            structure->size != 4 || btf_vlen(structure) != 1 ||
            btf_member_bit_offset(structure, 0) || btf_member_bitfield_size(structure, 0)) {
          errs() << symbol << ": compiler status-result layout mismatch\n"; return false;
        }
        const auto &layout = local.oneLayout("ebpfos_indirect_result");
        if (layout.fields.size() != 1 || layout.fields.front().name != "status") {
          errs() << symbol << ": compiler status-result field mismatch\n"; return false;
        }
        const auto *integer = local.type(local.resolve(btf_members(structure)[0].type));
        if (!btf_is_int(integer) || integer->size != 4 || btf_int_bits(integer) != 32 ||
            btf_int_offset(integer) || btf_int_encoding(integer) != BTF_INT_SIGNED) {
          errs() << symbol << ": compiler status-result integer mismatch\n"; return false;
        }
      }
      for (const auto &value : *component.getArray("member_functions"))
        if (!checked.count(value.getAsString()->str())) {
          errs() << "package member contract missing: " << *value.getAsString() << '\n'; return false;
        }
      if (const auto *imports = component.getArray("imports"))
        for (const auto &value : *imports) {
          const auto &item = *value.getAsObject();
          std::string symbol = string(item, "symbol"), bridge = string(item, "bridge");
          if (bridge.empty() || !sameFunction(local, bridge, symbol) || !sameFunction(*image, bridge, symbol)) {
            errs() << symbol << ": actual importer/image BTF function type mismatch\n"; return false;
          }
          Versions expected, actual;
          std::string reason;
          json::Array native;
          for (const auto &entry : image->functions.at(bridge)) native.push_back(json::Object(entry));
          if (!interfaceVersions(*item.getArray("btf"), expected, reason) ||
              !interfaceVersions(native, actual, reason) || expected != actual) {
            errs() << symbol << ": actual image interface type version mismatch\n"; return false;
          }
        }
    }
    result["package_image_check"] = json::Object{{"packages", packages.size()},
      {"scope", "source contracts and actual ELF/image BTF; not verifier admission or runtime binding"}};
    return true;
  }
  static bool representedImport(const e2::BtfModel &model, StringRef symbol) {
    auto found = model.functions.find(symbol.str());
    if (found == model.functions.end()) return false;
    for (const auto &entry : found->second) {
      const auto *type = model.type(*entry.getInteger("btf_id"));
      if (btf_is_func(type) && btf_vlen(type) == BTF_FUNC_EXTERN) return true;
    }
    return false;
  }
  static json::Object objectFunction(const e2::BtfModel &model,
                                     const json::Object &signature) {
    // Independently compiled units can contain different records with the same
    // tag. A function's contract is its referenced BTF graph, not every record
    // with that spelling anywhere in the object. Keep M3's published hashes;
    // neither coalesce layouts nor choose a version by matching the manifest.
    json::Object result(signature), versions;
    std::set<uint32_t> seen;
    auto layout = [&](uint32_t id) {
      std::string name = model.name(id);
      auto found = model.layouts.find(name);
      const e2::Layout *referenced = nullptr;
      if (found != model.layouts.end())
        for (const auto &candidate : found->second)
          if (candidate.id == id) referenced = &candidate;
      auto *previous = versions.get(name);
      if (!referenced || (previous && *previous != json::Value(referenced->version)))
        versions[name] = nullptr;
      else versions[name] = referenced->version;
    };
    std::function<void(uint32_t)> visit = [&](uint32_t id) {
      if (!id || !seen.insert(id).second) return;
      const auto *type = model.type(id);
      if (btf_is_typedef(type)) {
        auto root = model.resolve(type->type);
        if (root && btf_is_struct(model.type(root)) && model.name(root) == "(anon)") {
          layout(id); return;
        }
      }
      if (btf_is_struct(type) && model.name(id) != "(anon)") {
        layout(id); return;
      }
      if (btf_is_ptr(type) || btf_is_mod(type) || btf_is_typedef(type) || btf_is_type_tag(type))
        visit(type->type);
      else if (btf_is_array(type)) visit(btf_array(type)->type);
      else if (btf_is_func_proto(type)) {
        visit(type->type);
        for (unsigned i = 0; i < btf_vlen(type); ++i) visit(btf_params(type)[i].type);
      }
    };
    visit(model.type(*signature.getInteger("btf_id"))->type);
    result["type_versions"] = std::move(versions);
    return result;
  }
  bool verifyLinkedObject(StringRef ident, StringRef objectFile, StringRef pairsFile) {
    const auto found = components.find(ident.str());
    if (found == components.end()) { errs() << "unknown component: " << ident << '\n'; return false; }
    const auto &component = *found->second;
    std::ifstream input(pairsFile.str());
    std::string line;
    if (!input || !std::getline(input, line)) { errs() << "cannot read entry pairs\n"; return false; }
    SmallVector<StringRef> columns;
    StringRef(line).rtrim("\r").split(columns, '\t');
    auto symbol = llvm::find(columns, "symbol"), entry = llvm::find(columns, "entry"),
         typed = llvm::find(columns, "typed_entry");
    if (symbol == columns.end() || entry == columns.end() || typed == columns.end()) {
      errs() << "entry pairs need symbol, entry and typed_entry\n"; return false;
    }
    unsigned si = symbol - columns.begin(), ei = entry - columns.begin(),
             ti = typed - columns.begin(), width = columns.size();
    auto mode = llvm::find(columns, "entry_mode");
    unsigned mi = mode - columns.begin();
    struct Pair { std::string root, typed; bool pointerContext, nativeContext; };
    std::map<std::string, Pair> pairs;
    Strings roots, targets, members;
    if (!this->members(ident, members)) return false;
    while (std::getline(input, line)) {
      SmallVector<StringRef> fields;
      StringRef(line).rtrim("\r").split(fields, '\t');
      StringRef entryMode = fields.size() == width && mi < width ? fields[mi] : "typed-export";
      bool nativeContext = entryMode == "typed-native-context";
      if (fields.size() != width || !members.count(fields[si].str()) ||
          fields[ei].empty() || (nativeContext ? !fields[ti].empty() : fields[ti].empty()) ||
          (entryMode != "typed-export" && entryMode != "typed-pointer-context" && !nativeContext) ||
          !pairs.emplace(fields[si].str(), Pair{fields[ei].str(), fields[ti].str(),
              entryMode == "typed-pointer-context", nativeContext}).second ||
          !roots.insert(fields[ei].str()).second ||
          (!nativeContext && !targets.insert(fields[ti].str()).second)) {
        errs() << "invalid or duplicate entry pair\n"; return false;
      }
    }
    e2::BtfModel local(objectFile.str());
    auto *exports = component.getArray("exports");
    if (!exports) { errs() << "component has no exports\n"; return false; }
    Versions shared;
    std::string reason;
    if (!versions(component, shared, reason)) { errs() << reason << '\n'; return false; }
    Strings checked;
    unsigned pointerContexts = 0, nativeContexts = 0;
    std::unique_ptr<bpf_object, decltype(&bpf_object__close)> elf(nullptr, bpf_object__close);
    for (const auto &value : *exports) {
      auto *item = value.getAsObject();
      std::string name = item ? string(*item, "symbol") : "";
      auto pair = pairs.find(name);
      if (name.empty() || !checked.insert(name).second || pair == pairs.end()) {
        errs() << "missing or duplicate compiled export pair: " << name << '\n'; return false;
      }
      auto *contract = item->getArray("btf");
      auto signatures = prototypes(contract);
      Versions expectedTypes;
      if (!contract || signatures.size() != 1 || !interfaceVersions(*contract, expectedTypes, reason)) {
        errs() << "invalid linked export contract: " << name << ": " << reason << '\n'; return false;
      }
      json::Object record{{"symbol", name}, {"btf_prototype", *signatures.begin()},
        {"interface_type_versions", object(expectedTypes)}, {"shared_type_versions", object(shared)}};
      if (!imageBinding(record, reason)) {
        errs() << "linked export refused: " << name << ": " << reason << '\n'; return false;
      }
      for (unsigned slot = 0; slot != (pair->second.nativeContext ? 1u : 2u); ++slot) {
        const auto &function = slot ? pair->second.typed : pair->second.root;
        auto actual = local.functions.find(function);
        auto id = actual != local.functions.end() && actual->second.size() == 1
          ? actual->second.front().getInteger("btf_id") : std::nullopt;
        const auto *type = id ? local.type(*id) : nullptr;
        bool contextHelper = slot && pair->second.pointerContext;
        if (!type || !btf_is_func(type) ||
            btf_vlen(type) != (contextHelper ? BTF_FUNC_STATIC : BTF_FUNC_GLOBAL)) {
          errs() << "linked export lacks " << (contextHelper ? "static" : "global")
                 << " function BTF: " << function << '\n'; return false;
        }
        if (contextHelper) {
          const auto *proto = local.type(type->type);
          const auto *pointer = proto && btf_is_func_proto(proto) ? local.type(local.resolve(proto->type)) : nullptr;
          const auto *pointee = pointer && btf_is_ptr(pointer) ? local.type(local.resolve(pointer->type)) : nullptr;
          if (!pointee || !btf_is_struct(pointee)) {
            errs() << "linked pointer context requires struct-pointer result: " << name << '\n'; return false;
          }
          ++pointerContexts;
        }
      }
      if (pair->second.nativeContext) {
        // There is no callable typed helper in the checked-context backend.
        // Stock fentry verification obtains the native argument model from
        // this exact attach target; L1 invokes the checked root under a lease.
        // Check the actual ELF target and context ABI, not a nonexistent
        // private helper's native signature after ordinary argument packing.
        if (!elf) {
          auto *opened = bpf_object__open_file(objectFile.str().c_str(), nullptr);
          if (!opened || libbpf_get_error(opened)) {
            errs() << "cannot open linked native context object\n"; return false;
          }
          elf.reset(opened);
        }
        auto *program = bpf_object__find_program_by_name(elf.get(), pair->second.root.c_str());
        auto expectedSection = "fentry/" + name;
        const auto &root = local.functions.at(pair->second.root).front();
        const auto *function = local.type(*root.getInteger("btf_id"));
        const auto *prototype = local.type(function->type);
        const auto *result = prototype && btf_is_func_proto(prototype)
          ? local.type(local.resolve(prototype->type)) : nullptr;
        const auto *argument = prototype && btf_is_func_proto(prototype) && btf_vlen(prototype) == 1
          ? local.type(local.resolve(btf_params(prototype)[0].type)) : nullptr;
        if (!program || expectedSection != bpf_program__section_name(program) ||
            !result || !btf_is_int(result) || result->size != 4 ||
            !(btf_int_encoding(result) & BTF_INT_SIGNED) || !argument || !btf_is_ptr(argument)) {
          errs() << "linked native context root ABI or attach target mismatch: " << name << '\n'; return false;
        }
        ++nativeContexts;
        continue;
      }
      json::Array actual;
      actual.push_back(objectFunction(local, local.functions.at(pair->second.typed).front()));
      Versions actualTypes;
      if (prototypes(&actual) != signatures) {
        errs() << "actual linked export BTF function type mismatch: " << name << '\n'; return false;
      }
      bool knownTypes = interfaceVersions(actual, actualTypes, reason);
      if (knownTypes && actualTypes != expectedTypes) {
        for (const auto &[type, version] : expectedTypes) {
          auto found = actualTypes.find(type);
          if (found == actualTypes.end() || found->second != version) {
            reason = "changed or missing layout: " + type; break;
          }
        }
        if (reason.empty()) reason = "unexpected interface type";
      }
      if (!knownTypes || actualTypes != expectedTypes) {
        errs() << "actual linked export interface type version mismatch: " << name << ": " << reason << '\n'; return false;
      }
      if (!pair->second.pointerContext && pair->second.typed != "ebpfos_function_entry") {
        auto id = *local.functions.at(pair->second.typed).front().getInteger("btf_id");
        bool marked = false;
        for (unsigned i = 1; i < local.typeCount(); ++i) {
          const auto *tag = local.type(i);
          if (btf_is_decl_tag(tag) && tag->type == id &&
              btf_decl_tag(tag)->component_idx == -1 &&
              local.name(i) == "ebpfos.component.typed_entry") marked = true;
        }
        if (!marked) {
          errs() << "linked typed export lacks publication marker: " << pair->second.typed << '\n'; return false;
        }
      }
    }
    Strings checkedImports;
    for (const auto &value : *result.getArray("refused_bindings")) {
      const auto &binding = *value.getAsObject();
      auto name = string(binding, "symbol");
      if (string(binding, "importer") != ident || !representedImport(local, name)) continue;
      errs() << "actual linked import refused: " << name << ": " << string(binding, "reason") << '\n';
      return false;
    }
    for (const auto &value : *result.getArray("bindings")) {
      const auto &binding = *value.getAsObject();
      if (string(binding, "importer") != ident || string(binding, "exporter") == ident) continue;
      auto name = string(binding, "symbol");
      // A manifest can cover entries/members outside this compiled subset.
      // Defined global/static members are local calls, not component imports.
      // Check source imports represented by extern FUNCs in this object's BTF;
      // future lowered L1 thunks require their own emitted binding records.
      if (!representedImport(local, name)) continue;
      auto imported = local.functions.find(name);
      json::Array actual;
      for (const auto &signature : imported->second) actual.push_back(objectFunction(local, signature));
      auto signatures = prototypes(&actual);
      if (signatures.size() != 1 || *signatures.begin() != string(binding, "btf_prototype")) {
        errs() << "actual linked import BTF function type mismatch: " << name << '\n'; return false;
      }
      Versions actualTypes, expectedTypes;
      for (const auto &entry : *binding.getObject("interface_type_versions"))
        expectedTypes.emplace(entry.first.str(), entry.second);
      if (!interfaceVersions(actual, actualTypes, reason) || actualTypes != expectedTypes) {
        errs() << "actual linked import interface type version mismatch: " << name << '\n'; return false;
      }
      checkedImports.insert(name);
    }
    if (checked.size() != pairs.size()) { errs() << "entry pair outside component exports\n"; return false; }
    result["linked_object_check"] = json::Object{{"component", ident.str()},
      {"exports", checked.size()}, {"pointer_context_exports", pointerContexts},
      {"native_context_exports", nativeContexts},
      {"component_imports", checkedImports.size()},
      {"component_import_symbols", array(checkedImports)},
      {"scope", "actual compiled exports and represented component imports, manifest and loading image; not verifier admission or execution"}};
    return true;
  }
  bool linkedCollection() {
    std::ifstream input(LinkedComponents);
    std::string line;
    if (!input || !std::getline(input, line)) { errs() << "cannot read linked components\n"; return false; }
    SmallVector<StringRef> columns;
    StringRef(line).rtrim("\r").split(columns, '\t');
    SmallVector<unsigned> indices;
    for (StringRef name : {"component", "object", "entry_pairs", "inventory"}) {
      auto found = llvm::find(columns, name);
      if (found == columns.end()) { errs() << "linked components lack " << name << '\n'; return false; }
      indices.push_back(found - columns.begin());
    }
    std::map<std::string, json::Object> selected;
    while (std::getline(input, line)) {
      SmallVector<StringRef> fields;
      StringRef(line).rtrim("\r").split(fields, '\t');
      if (fields.size() != columns.size()) { errs() << "malformed linked component row\n"; return false; }
      for (unsigned i : indices) if (fields[i].empty()) { errs() << "empty linked component field\n"; return false; }
      std::string ident = fields[indices[0]].str();
      if (!components.count(ident) || selected.count(ident)) {
        errs() << "unknown or duplicate linked component: " << ident << '\n'; return false;
      }
      auto file = [&](unsigned index) {
        SmallString<256> path(fields[index]);
        if (!sys::path::is_absolute(path)) {
          path = sys::path::parent_path(LinkedComponents); sys::path::append(path, fields[index]);
        }
        return path.str().str();
      };
      selected.emplace(ident, json::Object{{"id", ident}, {"object", file(indices[1])},
        {"entry_pairs", file(indices[2])}, {"inventory", file(indices[3])}});
    }
    if (selected.empty()) { errs() << "empty linked component collection\n"; return false; }
    // Manifest imports cover all component members. Only imports represented
    // in these compiled objects constrain this collection's load order.
    // Keep the full manifest graph separately in result.dependency_order.
    json::Array inventory;
    std::map<std::string, Strings> representedImports;
    for (auto &[ident, record] : selected) {
      if (!verifyLinkedObject(ident, string(record, "object"), string(record, "entry_pairs"))) return false;
      const auto &check = *result.getObject("linked_object_check");
      for (const auto &symbol : *check.getArray("component_import_symbols"))
        representedImports[ident].insert(symbol.getAsString()->str());
      record["export_check"] = json::Object(check);
    }
    result.erase("linked_object_check");
    Dependencies dependencies;
    for (const auto &[ident, record] : selected) dependencies[ident];
    for (const auto &value : *result.getArray("bindings")) {
      const auto &record = *value.getAsObject();
      std::string importer = string(record, "importer"), exporter = string(record, "exporter");
      if (!selected.count(importer) || !representedImports[importer].count(string(record, "symbol"))) continue;
      if (!selected.count(exporter)) {
        errs() << "linked collection missing component dependency: " << importer << " -> " << exporter << '\n';
        return false;
      }
      if (importer != exporter) dependencies[importer].insert(exporter);
    }
    for (auto &[ident, record] : selected) inventory.push_back(std::move(record));
    result["linked_collection"] = json::Object{{"components", std::move(inventory)},
      {"dependency_order", loadOrder(dependencies)},
      {"replacement", "rebind exporter handle; importer programs remain loaded"},
      {"scope", "checked object collection and dependency/SCC schedule; admission, stub binding, publication and execution remain unmeasured"}};
    return true;
  }
  bool members(StringRef ident, std::set<std::string> &names) const {
    auto found = components.find(ident.str());
    if (found == components.end()) { errs() << "unknown component: " << ident << '\n'; return false; }
    for (const auto &value : *found->second->getArray("member_functions")) names.insert(value.getAsString()->str());
    return true;
  }
  bool nativeFunctions(std::set<std::string> &names) const {
    if (!image) return false;
    for (const auto &[symbol, signatures] : image->functions) names.insert(symbol);
    return true;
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
    outs() << formatv("{0}\n", *result.get("summary"));
    return true;
  }
  bool annotate(Module &module, const std::set<std::string> &names,
                const std::map<std::string, uint64_t> &addresses) const {
    LLVMContext &context = module.getContext();
    bool hasImports = false;
    std::set<std::string> inventoryImports;
    std::map<std::string, const json::Object *> resolved, refused;
    for (const auto &value : *result.getArray("bindings")) {
      const auto &record = *value.getAsObject();
      if (string(record, "importer") == Component && !names.count(string(record, "symbol")))
        resolved[string(record, "symbol")] = &record;
    }
    for (const auto &value : *result.getArray("refused_bindings")) {
      const auto &record = *value.getAsObject();
      if (string(record, "importer") == Component && !names.count(string(record, "symbol")))
        refused[string(record, "symbol")] = &record;
    }
    // U's native cut removes named call operands, retaining a typed dispatch
    // inventory. Resolve that inventory before I can classify it as native.
    // Do not change arbitrary indirect edges or trust a stale address identity.
    for (Function &caller : module) {
      if (caller.isDeclaration()) continue;
      for (Instruction &instruction : instructions(caller)) {
        auto *call = dyn_cast<CallBase>(&instruction);
        auto *inventory = call ? call->getMetadata("ebpfos.indirect.targets") : nullptr;
        if (!inventory) continue;
        SmallVector<Metadata *> importTargets;
        for (unsigned i = 1; i < inventory->getNumOperands(); ++i) {
          auto *target = dyn_cast_or_null<MDNode>(inventory->getOperand(i));
          auto *name = target && target->getNumOperands() ? dyn_cast_or_null<MDString>(target->getOperand(0)) : nullptr;
          if (!name) continue;
          std::string symbol = name->getString().str();
          if (auto found = refused.find(symbol); found != refused.end()) {
            errs() << "component import refused: " << symbol << ": " << string(*found->second, "reason") << '\n';
            return false;
          }
          if (!resolved.count(symbol)) continue; // Native-only imports stay counted.
          auto *kind = inventory->getNumOperands() ? dyn_cast_or_null<MDString>(inventory->getOperand(0)) : nullptr;
          if (!isa<CallInst>(call) || !kind || kind->getString().empty() ||
              (kind->getString() == "direct-native" && inventory->getNumOperands() != 2)) {
            errs() << "component import needs typed indirect entry lowering: " << symbol << '\n'; return false;
          }
          auto *address = dyn_cast<ConstantExpr>(call->getCalledOperand()->stripPointerCasts());
          auto *integer = address && address->getOpcode() == Instruction::IntToPtr
            ? dyn_cast<ConstantInt>(address->getOperand(0)) : nullptr;
          auto found = addresses.find(symbol);
          bool direct = kind->getString() == "direct-native";
          if (found == addresses.end() || (direct && (!integer || integer->getBitWidth() > 64 ||
              integer->getZExtValue() != found->second))) {
            errs() << "component cut import address identity mismatch or unavailable: " << symbol << '\n'; return false;
          }
          auto *function = module.getFunction(symbol);
          if (!function) {
            function = Function::Create(call->getFunctionType(), GlobalValue::ExternalLinkage, symbol, module);
            function->setCallingConv(call->getCallingConv());
            function->setAttributes(importABI(*call));
          }
          if (!function->isDeclaration() || !sameABI(call->getFunctionType(),
                call->getCallingConv(), call->getAttributes(), *function)) {
            errs() << "component cut import ABI mismatch: " << symbol << '\n'; return false;
          }
          inventoryImports.insert(symbol);
          if (!direct) {
            // Keep the complete runtime candidate inventory. Dispatch selects
            // by native address, then emits this pending typed component edge.
            // Instruction metadata survives globaldce even if the otherwise
            // unused declaration does not; it is not a native kfunc licence.
            auto *contract = MDNode::get(context, MDString::get(context,
                formatv("{0}", json::Value(json::Object(*resolved.at(symbol)))).str()));
            importTargets.push_back(MDNode::get(context, {
                MDString::get(context, symbol), contract}));
            continue;
          }
          call->setCalledFunction(function);
          // Leaving the native inventory here lets I lower the resolved edge
          // back to a native transition. Only the pending L1 contract survives.
          call->setMetadata("ebpfos.indirect.targets", nullptr);
          break;
        }
        if (!importTargets.empty())
          call->setMetadata("ebpfos.component.import.targets", MDNode::get(context, importTargets));
      }
    }
    for (const auto &value : *result.getArray("refused_bindings")) {
      const auto &record = *value.getAsObject();
      if (string(record, "importer") != Component) continue;
      std::string symbol = string(record, "symbol");
      auto *function = module.getFunction(symbol);
      if (names.count(symbol) || !function || function->use_empty()) continue;
      errs() << "component import refused: " << symbol << ": " << string(record, "reason") << '\n';
      return false;
    }
    for (const auto &value : *result.getArray("bindings")) {
      const auto &record = *value.getAsObject();
      if (string(record, "importer") != Component) continue;
      std::string symbol = string(record, "symbol");
      auto *function = module.getFunction(symbol);
      if (names.count(symbol) || !function ||
          (function->use_empty() && !inventoryImports.count(symbol))) continue;
      if (!function->isDeclaration()) { errs() << "component import retains body: " << symbol << '\n'; return false; }
      // The L1 entry pass consumes this contract. Keep a typed unresolved
      // declaration until then; never turn a resolved component into native.
      std::string contract = formatv("{0}", value).str();
      auto *metadata = MDNode::get(context, MDString::get(context, contract));
      function->setMetadata("ebpfos.component.import", metadata);
      // A native-cut declaration can carry .ksyms. Keeping it would allow
      // libbpf to bind the pending component call as an uncounted native kfunc.
      function->setSection("");
      hasImports = true;
      for (User *user : function->users()) {
        if (auto *call = dyn_cast<CallBase>(user)) {
          if (call->getCalledOperand() == function) {
            if (!sameABI(call->getFunctionType(), call->getCallingConv(), call->getAttributes(), *function)) {
              errs() << "component import call ABI mismatch: " << symbol << '\n'; return false;
            }
            call->setMetadata("ebpfos.component.import", metadata);
          }
        }
      }
    }
    // Inferred native purity is invalid across a replaceable component call.
    if (hasImports) discardNativePurity(module);
    module.getOrInsertNamedMetadata("ebpfos.component.id")->addOperand(
      MDNode::get(context, MDString::get(context, Component)));
    module.getOrInsertNamedMetadata("ebpfos.component.load")->addOperand(MDNode::get(context,
      MDString::get(context, formatv("{0}", *result.get("dependency_order")).str())));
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

static MDNode *entryRecord(const Function &function) {
  auto *record = function.getMetadata("ebpfos.route.context.entry");
  return record ? record : function.getMetadata("ebpfos.route.entry");
}

static StringRef entrySource(const Function &function) {
  auto *record = entryRecord(function);
  if (!record || record->getNumOperands() < 3) return {};
  auto *source = dyn_cast_or_null<MDString>(record->getOperand(2));
  return source ? source->getString() : StringRef();
}

static StringRef admissionSource(const Function &function) {
  auto *record = function.getMetadata("ebpfos.route.admission");
  if (!record || record->getNumOperands() < 3) return {};
  auto *source = dyn_cast_or_null<MDString>(record->getOperand(2));
  return source ? source->getString() : StringRef();
}

// Resumable lowering replaces a native-ABI body with a private implementation
// called by its entry. It cannot be used as an ordinary component subprogram:
// only the entry propagates suspension to L1. Fold that compiler helper with
// LLVM's normal inliner before applying global/static source-member policy.
static bool prepareEntryImplementations(Module &module,
    const std::set<std::string> &members, std::set<std::string> &entryOnly) {
  auto origin = [](MDNode *record) -> StringRef {
    if (!record || record->getNumOperands() != 2) return {};
    auto *version = mdconst::dyn_extract<ConstantInt>(record->getOperand(0));
    auto *symbol = dyn_cast_or_null<MDString>(record->getOperand(1));
    return version && version->equalsInt(1) && symbol ? symbol->getString() : StringRef();
  };
  for (Function &function : module) {
    auto *record = function.getMetadata("ebpfos.component.entry-only");
    if (!record) continue;
    StringRef symbol = origin(record);
    if (symbol.empty() || symbol != entrySource(function) || function.isDeclaration()) {
      errs() << "invalid entry-only implementation: " << function.getName() << '\n'; return false;
    }
    if (members.count(symbol.str())) entryOnly.insert(symbol.str());
  }
  SmallVector<Function *> folded;
  for (Function &function : module) {
    auto *record = function.getMetadata("ebpfos.component.implementation");
    if (!record) continue;
    StringRef symbol = origin(record);
    if (!members.count(symbol.str())) continue;
    if (!entryOnly.count(symbol.str()) || function.isDeclaration() ||
        !function.hasLocalLinkage() || !function.hasFnAttribute(Attribute::AlwaysInline)) {
      errs() << "invalid private entry implementation: " << function.getName() << '\n'; return false;
    }
    SmallVector<CallBase *> calls;
    for (User *user : function.users()) {
      auto *call = dyn_cast<CallBase>(user);
      if (!call || call->getCalledFunction() != &function ||
          origin(call->getFunction()->getMetadata("ebpfos.component.entry-only")) != symbol) {
        errs() << "private implementation escapes its entry: " << function.getName() << '\n'; return false;
      }
      calls.push_back(call);
    }
    for (CallBase *call : calls) {
      InlineFunctionInfo info;
      auto result = InlineFunction(*call, info);
      if (!result.isSuccess()) {
        errs() << "cannot fold private entry implementation: " << function.getName()
               << ": " << result.getFailureReason() << '\n'; return false;
      }
    }
    folded.push_back(&function);
  }
  for (Function *function : folded) function->eraseFromParent();
  return true;
}

static bool compiledEntries(Module &source, const std::set<std::string> &members,
                            const std::set<std::string> &exports,
                            std::set<std::string> &entries,
                            std::set<std::string> &typedEntries) {
  std::set<std::string> found;
  std::map<std::string, Function *> admissions;
  for (Function &function : source) {
    auto *record = function.getMetadata("ebpfos.route.admission");
    if (!record) continue;
    StringRef symbol = admissionSource(function);
    if (!exports.count(symbol.str())) continue;
    auto *name = record->getNumOperands() > 1 ? dyn_cast_or_null<MDString>(record->getOperand(1)) : nullptr;
    auto *typed = name ? source.getFunction(name->getString()) : nullptr;
    if (function.isDeclaration() || !typed || typed->isDeclaration() ||
        typed->getMetadata("ebpfos.route.entry") != record ||
        !admissions.emplace(symbol.str(), &function).second) {
      errs() << "compiled admission/export mismatch: " << function.getName() << '\n'; return false;
    }
  }
  for (Function &function : source) {
    std::string symbol = entrySource(function).str();
    if (!members.count(symbol) || !exports.count(symbol)) continue;
    auto *record = entryRecord(function);
    auto *name = dyn_cast_or_null<MDString>(record->getOperand(1));
    if (function.isDeclaration() || !name || name->getString() != function.getName()) {
      errs() << "compiled entry definition mismatch: " << function.getName() << '\n'; return false;
    }
    if (auto root = admissions.find(symbol); root != admissions.end()) {
      if (root->second->getMetadata("ebpfos.route.admission") != record) {
        errs() << "compiled admission/export mismatch: " << function.getName() << '\n'; return false;
      }
      entries.insert(root->second->getName().str());
      typedEntries.insert(function.getName().str());
    } else entries.insert(function.getName().str());
    found.insert(symbol);
  }
  for (const auto &symbol : exports) {
    if (!members.count(symbol)) {
      errs() << "component export outside members: " << symbol << '\n'; return false;
    }
    if (!found.count(symbol)) {
      errs() << "compiled entry missing for export: " << symbol << '\n'; return false;
    }
  }
  return true;
}

static void retainDefinedEntryRecords(Module &module) {
  // CloneModule copies string-only named metadata even when the corresponding
  // body is discarded. Never advertise entries removed by component extraction.
  for (StringRef kind : {"ebpfos.route.entry", "ebpfos.route.context.entry"}) {
    StringRef table = kind == "ebpfos.route.entry" ? "ebpfos.route.entries" : "ebpfos.route.context.entries";
    if (auto *records = module.getNamedMetadata(table)) {
      records->clearOperands();
      for (Function &function : module)
        if (!function.isDeclaration())
          if (auto *entry = function.getMetadata(kind)) records->addOperand(entry);
      if (!records->getNumOperands()) records->eraseFromParent();
    }
  }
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
// Native mutable globals still need one actual binding; never infer privacy
// from a spelling, identical initializer, or the number of referring roots.
static bool identifyEntryStorage(Module &module, StringRef source) {
  for (GlobalVariable &global : module.globals()) {
    auto *record = global.getMetadata("ebpfos.entry.private");
    if (!record) continue;
    auto *owner = record->getNumOperands() == 1
      ? dyn_cast_or_null<MDString>(record->getOperand(0)) : nullptr;
    if (!owner || owner->getString() != source) {
      errs() << "component entry storage owner mismatch: " << global.getName() << '\n';
      return false;
    }
    SHA256 hash; hash.update(source);
    std::string suffix = "_" + toHex(hash.final(), true).substr(0, 12);
    std::string name = global.getName().str();
    // LLVM's BTF type-ID spelling ends in $<relocation-kind>. Keep that suffix
    // while preserving each entry's own pointee metadata on its declaration.
    size_t insertion = global.hasAttribute("btf_type_id") ? name.rfind('$') : name.size();
    if (insertion == std::string::npos) {
      errs() << "component entry type-ID lacks relocation kind: " << name << '\n'; return false;
    }
    if (!StringRef(name).take_front(insertion).ends_with(suffix)) name.insert(insertion, suffix);
    if (auto *previous = module.getNamedValue(name); previous && previous != &global) {
      errs() << "component entry storage collision: " << name << '\n'; return false;
    }
    global.setName(name);
    SmallVector<DIGlobalVariableExpression *> expressions;
    global.getDebugInfo(expressions);
    for (auto *expression : expressions) {
      auto *variable = expression->getVariable();
      auto *replacement = DIGlobalVariable::getDistinct(module.getContext(), variable->getScope(), name, name,
        variable->getFile(), variable->getLine(), variable->getType(), variable->isLocalToUnit(),
        variable->isDefinition(), variable->getStaticDataMemberDeclaration(),
        variable->getTemplateParams(), variable->getAlignInBits(), variable->getAnnotations());
      expression->replaceOperandWith(0, replacement);
    }
  }
  return true;
}

// Several native-cut caches can contain the same BTF-less local body. Compare
// them in one symbol/type space before discarding a duplicate; unlike weak
// linkage alone this refuses a stale cache instead of choosing its body.
static bool sameRetainedBody(Function &function, Function &previous,
                             ValueToValueMapTy &names, UnitConstantTypes &types) {
  auto *copy = Function::Create(previous.getFunctionType(), GlobalValue::InternalLinkage,
                                function.getAddressSpace(), "", previous.getParent());
  ValueToValueMapTy mapping;
  for (const auto &entry : names) mapping[entry.first] = entry.second;
  mapping[&function] = copy;
  auto argument = copy->arg_begin();
  for (Argument &source : function.args()) mapping[&source] = &*argument++;
  SmallVector<ReturnInst *> returns;
  CloneFunctionInto(copy, &function, mapping, CloneFunctionChangeType::ClonedModule,
                    returns, "", nullptr, &types);
  GlobalNumberState globals;
  bool equal = FunctionComparator(copy, &previous, &globals).compare() == 0;
  // FunctionComparator compares executable semantics but not arbitrary
  // producer metadata (notably pending typed callback inventories). Require
  // those records to agree too. Source debug types are checked separately;
  // locations and compilation-unit identities need not match.
  auto sameMetadata = [](const auto &left, const auto &right) {
    SmallVector<std::pair<unsigned, MDNode *>> a, b;
    left.getAllMetadata(a); right.getAllMetadata(b);
    llvm::erase_if(a, [](const auto &entry) { return entry.first == LLVMContext::MD_dbg; });
    llvm::erase_if(b, [](const auto &entry) { return entry.first == LLVMContext::MD_dbg; });
    return a == b;
  };
  equal = equal && sameMetadata(function, previous);
  auto left = inst_begin(copy), right = inst_begin(previous);
  while (equal && left != inst_end(copy) && right != inst_end(previous)) {
    equal = sameMetadata(*left, *right);
    ++left; ++right;
  }
  equal = equal && left == inst_end(copy) && right == inst_end(previous);
  copy->eraseFromParent();
  return equal;
}

static std::unique_ptr<Module> readUnits(LLVMContext &context,
                                       const std::set<std::string> &members,
                                       std::set<std::string> &entryOnly,
                                       std::set<std::string> &retainedMembers) {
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
  for (const auto &symbol : members) {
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
    if (!identifyEntryStorage(*unit, symbol)) return nullptr;
    if (!prepareEntryImplementations(*unit, {symbol}, entryOnly)) return nullptr;
    auto *root = unit->getFunction(symbol);
    if ((!root || root->isDeclaration()) && !(CompiledEntries && entryOnly.count(symbol))) {
      errs() << "missing unit root definition: " << symbol << '\n'; return nullptr;
    }
    bool nativeContext = false;
    for (const Function &function : *unit)
      if (entrySource(function) == symbol && nativeContextEntry(function)) nativeContext = true;
    // Each member's authoritative body is its own cached unit, never a copied
    // closure in a caller unit. Preserve its compiled entries, without wrappers.
    std::map<std::string, std::string> renamedEntries;
    for (Function &function : *unit) {
      // U keeps image-addressed bodies without native FUNC BTF until typed
      // dispatch can call them locally. They are part of this compiled unit,
      // not unresolved native imports. Explicit members still use their own
      // authoritative unit instead of a caller's retained copy.
      bool retained = !function.isDeclaration() && function.getMetadata("ebpfos.cut.retain") &&
                      !entryRecord(function) && !function.getMetadata("ebpfos.route.admission") &&
                      !members.count(function.getName().str());
      if (retained) retainedMembers.insert(function.getName().str());
      bool selected = &function == root || retained ||
                      entrySource(function) == symbol || admissionSource(function) == symbol;
      if (!selected && !function.isDeclaration()) {
        auto *debug = function.getSubprogram();
        function.deleteBody();
        importDebug(function, debug);
      }
      if (function.isDeclaration()) {
        function.setMetadata("ebpfos.route.entry", nullptr);
        function.setMetadata("ebpfos.route.context.entry", nullptr);
        function.setMetadata("ebpfos.route.admission", nullptr);
      } else if (&function != root && !retained) {
        SHA256 hash; hash.update(symbol);
        bool admission = function.getMetadata("ebpfos.route.admission") != nullptr;
        std::string name = (admission ? "ebpfos_program_" : "ebpfos_entry_") +
                           toHex(hash.final(), true).substr(0, 12);
        if (function.getName() != name && unit->getNamedValue(name)) {
          errs() << "compiled unit entry collision: " << symbol << '\n'; return nullptr;
        }
        if (!admission) renamedEntries.emplace(function.getName().str(), name);
        function.setName(name);
      }
      // Retain the publisher's caller-context policy separately from temporary
      // assembly linkage. A local body linked after another unit's declaration
      // otherwise receives a new LLVM name instead of satisfying member calls.
      if (function.hasLocalLinkage() &&
          (function.getReturnType()->isPointerTy() || (&function == root && nativeContext)))
        function.setMetadata("ebpfos.component.caller-context", MDNode::get(context, {}));
      if (!function.isIntrinsic()) function.setLinkage(GlobalValue::ExternalLinkage);
    }
    // Admission records refer to the typed export, not the program root.
    // Update both records together after all names have been assigned.
    for (Function &function : *unit)
      if (!function.isDeclaration())
        for (StringRef kind : {"ebpfos.route.entry", "ebpfos.route.context.entry", "ebpfos.route.admission"})
          if (auto *old = function.getMetadata(kind)) {
            SmallVector<Metadata *> fields;
            for (const auto &operand : old->operands()) fields.push_back(operand.get());
            if (fields.size() < 3) { errs() << "invalid unit entry record\n"; return nullptr; }
            auto *oldName = dyn_cast_or_null<MDString>(fields[1]);
            auto renamed = oldName ? renamedEntries.find(oldName->getString().str()) : renamedEntries.end();
            if (renamed == renamedEntries.end()) {
              // An entry emitted on the original root keeps that root's name.
              if (oldName && oldName->getString() == symbol && root && !root->isDeclaration()) continue;
              errs() << "unit entry target missing: " << symbol << '\n'; return nullptr;
            }
            fields[1] = MDString::get(context, renamed->second);
            function.setMetadata(kind, MDNode::get(context, fields));
          }
    retainDefinedEntryRecords(*unit);
    // Component membership/entry records replace native retention tables.
    // Drop them before merging, as extraction already does for whole IR.
    for (StringRef used : {"llvm.used", "llvm.compiler.used"})
      if (auto *global = unit->getGlobalVariable(used, true)) global->eraseFromParent();
    // Native state binding must precede duplicate-definition comparison.
    // Run the owning compiler's ordinary LLVM passes on the in-memory unit;
    // no generated intermediate source, IR text parser or ELF patching.
    pipeline.run(*unit, modules);
    modules.clear();
    if (result && (unit->getTargetTriple() != result->getTargetTriple() ||
                   unit->getDataLayout() != result->getDataLayout())) {
      errs() << "component unit target/layout mismatch: " << symbol << '\n'; return nullptr;
    }
    for (Function &function : *unit)
      if (result)
        if (auto *previous = result->getFunction(function.getName())) {
          if (!sameABI(function.getFunctionType(), function.getCallingConv(),
                       function.getAttributes(), *previous, true)) {
            errs() << "component unit ABI mismatch: " << function.getName() << '\n'; return nullptr;
          }
          if (!component_link::sameUnitSourceTypes(function, *previous)) {
            errs() << "component unit source type mismatch: " << function.getName() << '\n'; return nullptr;
          }
        }
    UnitConstantTypes constantTypes;
    ValueToValueMapTy constantNames;
    // Include forward references before comparing any initializer. Function
    // ABIs were checked above; data layout must match before names can coalesce.
    if (result)
      for (GlobalValue &value : unit->global_values())
        if (auto *previous = result->getNamedValue(value.getName())) {
          if (value.getAddressSpace() != previous->getAddressSpace() ||
              !constantTypes.match(value.getValueType(), previous->getValueType())) {
            errs() << "component unit data type mismatch: " << value.getName() << '\n'; return nullptr;
          }
          constantNames[&value] = previous;
        }
    for (GlobalVariable &global : unit->globals()) {
      auto *previous = result ? result->getGlobalVariable(global.getName(), true) : nullptr;
      if (previous && global.isConstant() != previous->isConstant()) {
        errs() << "component unit data type mismatch: " << global.getName() << '\n'; return nullptr;
      }
      if (previous && global.hasInitializer() && previous->hasInitializer() &&
          (!global.isConstant() || MapValue(global.getInitializer(), constantNames,
              RF_IgnoreMissingLocals, &constantTypes) != previous->getInitializer())) {
        errs() << "component unit duplicate state needs binding: " << global.getName() << '\n'; return nullptr;
      }
      // Identical constants can be coalesced; writable state must have one
      // binding, not independently renamed copies from each source unit.
      // A license is load metadata, with no instruction users. Linkonce would
      // let GlobalDCE discard the compiler-emitted GPL marker after coalescing.
      global.setLinkage(global.hasInitializer() && global.isConstant()
        ? (global.getSection() == "license" ? GlobalValue::WeakODRLinkage
                                            : GlobalValue::LinkOnceODRLinkage)
        : GlobalValue::ExternalLinkage);
    }
    for (Function &function : *unit) {
      auto *previous = result ? result->getFunction(function.getName()) : nullptr;
      if (!previous || previous->isDeclaration() || function.isDeclaration() ||
          !function.getMetadata("ebpfos.cut.retain") ||
          !previous->getMetadata("ebpfos.cut.retain") ||
          members.count(function.getName().str())) continue;
      if (!sameRetainedBody(function, *previous, constantNames, constantTypes)) {
        errs() << "component retained body mismatch: " << function.getName() << '\n';
        return nullptr;
      }
      auto *debug = function.getSubprogram();
      function.deleteBody();
      importDebug(function, debug);
    }
    if (verifyModule(*unit, &errs())) return nullptr;
    if (!result) result = std::move(unit);
    else if (Linker::linkModules(*result, std::move(unit))) return nullptr;
  }
  return result;
}

static bool restoreMemberCalls(Module &module, const std::set<std::string> &members,
                               const std::map<std::string, uint64_t> &addresses) {
  for (Function &caller : module)
    for (Instruction &instruction : instructions(caller)) {
      auto *call = dyn_cast<CallBase>(&instruction);
      auto *inventory = call ? call->getMetadata("ebpfos.indirect.targets") : nullptr;
      if (!inventory) continue;
      for (unsigned i = 1; i < inventory->getNumOperands(); ++i) {
        auto *target = dyn_cast_or_null<MDNode>(inventory->getOperand(i));
        auto *name = target && target->getNumOperands() ? dyn_cast_or_null<MDString>(target->getOperand(0)) : nullptr;
        if (!name || !members.count(name->getString().str())) continue;
        auto *kind = dyn_cast_or_null<MDString>(inventory->getOperand(0));
        if (!isa<CallInst>(call) || !kind || kind->getString().empty() ||
            (kind->getString() == "direct-native" && inventory->getNumOperands() != 2)) {
          errs() << "component member needs typed indirect lowering: " << name->getString() << '\n'; return false;
        }
        auto found = addresses.find(name->getString().str());
        auto *member = module.getFunction(name->getString());
        if (!member || member->isDeclaration() || !sameABI(call->getFunctionType(),
            call->getCallingConv(), call->getAttributes(), *member)) {
          errs() << "component member call ABI mismatch: " << name->getString() << '\n'; return false;
        }
        if (kind->getString() != "direct-native") {
          // A callback's runtime pointer still selects among the complete
          // typed inventory. I's dispatch emits those comparisons and calls
          // the local definitions; never specialize it to one member here.
          if (found == addresses.end()) {
            errs() << "component member address identity unavailable: " << name->getString() << '\n'; return false;
          }
          // Metadata-only candidate edges cannot keep a static member alive
          // through globaldce. Dispatch releases this ordinary cut marker once
          // real direct edges exist, including for explicitly selected members.
          member->setMetadata("ebpfos.cut.retain", MDNode::get(module.getContext(), {}));
          continue;
        }
        auto *pointer = dyn_cast<ConstantExpr>(call->getCalledOperand()->stripPointerCasts());
        auto *integer = pointer && pointer->getOpcode() == Instruction::IntToPtr
          ? dyn_cast<ConstantInt>(pointer->getOperand(0)) : nullptr;
        if (!integer || integer->getBitWidth() > 64 || found == addresses.end() || integer->getZExtValue() != found->second) {
          errs() << "component member address identity mismatch or unavailable: " << name->getString() << '\n'; return false;
        }
        call->setCalledFunction(member);
        call->setMetadata("ebpfos.indirect.targets", nullptr);
        break;
      }
    }
  return true;
}

static int retryCallerContext(const char *program) {
  if (Input.empty() || Output.empty() || !Units.empty() || !Members.empty() ||
      !Manifest.empty() || !Packages.empty() || !Component.empty() ||
      !LinkedObject.empty() || !LinkedComponents.empty() || !Entries.empty() ||
      CompiledEntries || Scalar || ScalarEntries || !StaticMembers.empty()) {
    errs() << "caller-context-retry requires input and out; replaces component extraction\n";
    return 1;
  }
  LLVMContext context;
  SMDiagnostic error;
  auto module = parseIRFile(Input, error, context);
  if (!module) { error.print(program, errs()); return 1; }
  auto *member = module->getFunction(CallerContextRetry);
  bool importBoundary = member && member->getMetadata("ebpfos.component.import");
  // Linking a provider definition can replace a declaration's function
  // metadata, while its callers still carry the resolved component contract.
  // Such an export remains a global boundary even when its body is present.
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function))
      if (auto *call = dyn_cast<CallBase>(&instruction))
        if (call->getMetadata("ebpfos.component.import") &&
            call->getCalledOperand()->stripPointerCasts() == member)
          importBoundary = true;
  // Actual program roots and typed exports must retain their checked global
  // boundaries. This mode only changes an existing global .text subprogram;
  // it cannot create a body, grant pointer trust or alter native authority.
  if (!member || member->isDeclaration() || member->hasLocalLinkage() ||
      member->getSection() != ".text" || entryRecord(*member) || importBoundary ||
      member->getMetadata("ebpfos.route.admission")) {
    errs() << "caller-context retry requires a global member, not an entry or import: "
           << CallerContextRetry << '\n'; return 1;
  }
  auto *old = member->getSubprogram();
  if (!old || !old->getType()) {
    errs() << "retry member lacks BTF source signature\n"; return 1;
  }
  if (auto *annotations = old->getRawAnnotations())
    for (const MDOperand &operand : cast<MDTuple>(annotations)->operands())
      if (auto *tag = dyn_cast_or_null<MDTuple>(operand))
        for (const MDOperand &field : tag->operands())
          if (auto *value = dyn_cast_or_null<MDString>(field))
            if (value->getString() == "ebpfos.component.typed_entry") {
              errs() << "caller-context retry refuses a published typed boundary\n"; return 1;
            }
  auto *updated = DISubprogram::getDistinct(context, old->getScope(), old->getName(),
    old->getLinkageName(), old->getFile(), old->getLine(), old->getType(), old->getScopeLine(),
    old->getContainingType(), old->getVirtualIndex(), old->getThisAdjustment(), old->getFlags(),
    old->getSPFlags() | DISubprogram::SPFlagLocalToUnit, old->getUnit(), old->getTemplateParams(),
    old->getDeclaration(), nullptr, old->getThrownTypes(), old->getAnnotations(),
    old->getTargetFuncName());
  ValueToValueMapTy mapping;
  mapping.MD()[old].reset(updated);
  member->setSubprogram(updated);
  member->setLinkage(GlobalValue::InternalLinkage);
  // Keep all executable values and every other function's linkage unchanged.
  // Remap only the debug scope, including retained BTF parameter variables.
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function))
      RemapInstruction(&instruction, mapping,
                       RF_IgnoreMissingLocals | RF_ReuseAndMutateDistinctMDs);
  if (old->getRawRetainedNodes())
    updated->replaceRetainedNodes(cast<MDTuple>(MapMetadata(old->getRawRetainedNodes(),
                                  mapping, RF_ReuseAndMutateDistinctMDs)));
  if (verifyModule(*module, &errs())) return 1;
  std::error_code ec;
  raw_fd_ostream out(Output, ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  WriteBitcodeToFile(*module, out);
  out.flush();
  if (out.has_error()) { errs() << "retry bitcode write failed\n"; return 1; }
  outs() << formatv("{0}\n", json::Value(json::Object{
    {"caller_context_retry", CallerContextRetry.getValue()},
    {"policy", "static"}, {"admission", "not_run"},
    {"scope", "one existing member's LLVM and BTF linkage; unchanged bodies and boundaries"}}));
  return 0;
}

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  if (!CallerContextRetry.empty()) return retryCallerContext(argv[0]);
  if (!Cohort.empty() && !Coverage.empty()) {
    errs() << "cohort replaces coverage; supply measurements with coverage instead\n"; return 1;
  }
  if (!LinkedComponents.empty() && (Manifest.empty() || ImageBtf.empty() ||
      !Input.empty() || !Units.empty() || !Component.empty() || !Packages.empty() ||
      !LinkedObject.empty() || !EntryPairs.empty() || CompiledEntries)) {
    errs() << "linked-components requires manifest and image-btf; replaces IR/object/package selection\n"; return 1;
  }
  if ((!LinkedObject.empty() || !EntryPairs.empty()) &&
      (LinkedObject.empty() || EntryPairs.empty() || Component.empty() || Manifest.empty() ||
       ImageBtf.empty() || !Input.empty() || !Units.empty() || !Packages.empty() || CompiledEntries)) {
    errs() << "linked-object requires manifest, component, image-btf and entry-pairs; replaces IR linking\n"; return 1;
  }
  if ((!UnitPlugins.empty() || !UnitPasses.empty()) && Units.empty()) {
    errs() << "unit pass pipeline requires units\n"; return 1;
  }
  if (!Input.empty() && !Units.empty()) { errs() << "units replaces input\n"; return 1; }
  bool hasInput = !Input.empty() || !Units.empty();
  if (DeriveCut && Component.empty()) hasInput = false; // Units supply graph facts, not a selected IR output.
  if ((DeriveCut && (Manifest.empty() || !Packages.empty())) || (!CutManifest.empty() && !DeriveCut)) {
    errs() << "cut derivation requires a manifest; cut-manifest-out requires derivation\n"; return 1;
  }
  if ((CutSelection != "admitted" && CutSelection != "compiled") ||
      (CutSelection.getNumOccurrences() && !DeriveCut)) {
    errs() << "cut-selection requires derivation and must be admitted or compiled\n"; return 1;
  }
  if (!Packages.empty() && (!Manifest.empty() || hasInput || !Component.empty() || !Coverage.empty() || !Cohort.empty() || !ProviderComponents.empty())) {
    errs() << "packages replaces manifest and is a selected-package diagnostic, not IR linking\n"; return 1;
  }
  if (CompiledEntries && (Component.empty() || !Entries.empty() || Scalar || ScalarEntries)) {
    errs() << "compiled-entries requires a manifest component and replaces explicit/scalar entries\n"; return 1;
  }
  if (Manifest.empty() && Packages.empty() && (!Coverage.empty() || !Cohort.empty() || !PlanOutput.empty() || !Component.empty() || !ImageBtf.empty() || !ProviderComponents.empty())) {
    errs() << "manifest required for cohort, coverage, plan-out, component or image-btf\n"; return 1;
  }
  ComponentPlan plan;
  if (!Manifest.empty() || !Packages.empty()) {
    if (!plan.read()) return 1;
    std::string path = PlanOutput;
    if (!hasInput && path.empty()) path = Output;
    if (!Packages.empty()) {
      if (!plan.acceptedPackages()) {
        if (!path.empty()) plan.write(path);
        return 1;
      }
      if (!plan.verifyPackages()) return 1;
    }
    if (!LinkedObject.empty() && !plan.verifyLinkedObject(Component, LinkedObject, EntryPairs)) return 1;
    if (!LinkedComponents.empty() && !plan.linkedCollection()) return 1;
    if (!path.empty() && !plan.write(path)) return 1;
    if (!hasInput) {
      if (path.empty()) { errs() << "plan-out required without input\n"; return 1; }
      return 0;
    }
  }
  if (!hasInput || Output.empty() || Graph.empty() ||
      (Members.empty() && Component.empty())) {
    errs() << "IR linking requires input, out, graph and members or component\n"; return 1;
  }
  if (!Component.empty() && (!Members.empty() || !ComponentImports.empty())) {
    errs() << "manifest component replaces members and component-imports files\n"; return 1;
  }
  LLVMContext context;
  std::map<std::string, uint64_t> nativeAddresses;
  if (!readNativeAddresses(nativeAddresses)) return 1;
  std::set<std::string> names;
  std::string name;
  if (!Component.empty()) {
    if (!plan.members(Component, names)) return 1;
  } else {
    std::ifstream list(Members);
    if (!list) { errs() << "cannot read members\n"; return 1; }
    while (list >> name) names.insert(name);
  }
  if (names.empty()) { errs() << "empty component\n"; return 1; }
  const auto unitRoots = names;
  SMDiagnostic error;
  std::set<std::string> entryOnly, retainedMembers;
  auto source = Units.empty() ? parseIRFile(Input, error, context) : readUnits(context, names, entryOnly, retainedMembers);
  if (!source) { if (Units.empty()) error.print(argv[0], errs()); return 1; }
  if (Units.empty())
    for (const Function &function : *source)
      if (!function.isDeclaration() && function.getMetadata("ebpfos.cut.retain") &&
          !entryRecord(function) && !function.getMetadata("ebpfos.route.admission"))
        retainedMembers.insert(function.getName().str());
  names.insert(retainedMembers.begin(), retainedMembers.end());
  if (Units.empty() && !prepareEntryImplementations(*source, names, entryOnly)) return 1;
  if (!restoreMemberCalls(*source, names, nativeAddresses)) return 1;
  if (!Inventory.empty()) {
    std::set<std::string> plannedEntries(Entries.begin(), Entries.end());
    if (!Component.empty() && !plan.exports(Component, plannedEntries)) return 1;
    std::error_code ec;
    raw_fd_ostream inventory(Inventory, ec);
    if (ec) { errs() << ec.message() << '\n'; return 1; }
    inventory << "function\tscalar_diagnostic\tcallees\tasm_sites\texternal_linkage\taddress_taken\toutside_callers\tinside_callers\tunit_root\tcomponent_entry\n";
    for (const std::string &member : names) {
      Function *function = source->getFunction(member);
      if (!function || function->isDeclaration()) {
        errs() << "missing member definition: " << member << '\n'; return 1;
      }
      std::set<std::string> callees;
      unsigned assembly = 0;
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallBase>(&instruction)) {
          if (auto *callee = call->getCalledFunction()) {
            if (!callee->isIntrinsic()) callees.insert(callee->getName().str());
          } else if (call->isInlineAsm()) ++assembly;
        }
      inventory << member << '\t' << scalarSignature(*function) << '\t';
      bool first = true;
      for (const std::string &callee : callees) {
        if (!first) inventory << ',';
        inventory << callee;
        first = false;
      }
      std::set<std::string> outside, inside;
      for (const User *user : function->users())
        if (const auto *call = dyn_cast<CallBase>(user)) {
          if (call->getCalledOperand() != function) continue;
          auto caller = call->getFunction()->getName().str();
          (names.count(caller) ? inside : outside).insert(caller);
        }
      inventory << '\t' << assembly << '\t' << !function->hasLocalLinkage()
                << '\t' << function->hasAddressTaken();
      for (const auto *callers : {&outside, &inside}) {
        inventory << '\t';
        first = true;
        for (const auto &caller : *callers) {
          if (!first) inventory << ',';
          inventory << caller;
          first = false;
        }
      }
      inventory << '\t' << unitRoots.count(member) << '\t' << plannedEntries.count(member) << '\n';
    }
    return 0;
  }
  if ((Scalar || ScalarEntries) && (!Entries.empty() || (Scalar && ScalarEntries))) {
    errs() << "choose existing entries, a scalar selector, or scalar entries\n"; return 1;
  }
  std::set<std::string> entries(Entries.begin(), Entries.end());
  std::set<std::string> typedEntries;
  if (CompiledEntries) {
    std::set<std::string> exports;
    if (!plan.exports(Component, exports) || !compiledEntries(*source, names, exports, entries, typedEntries)) return 1;
    for (Function &function : *source) {
      if (!names.count(function.getName().str()) && !entries.count(function.getName().str()) &&
          !typedEntries.count(function.getName().str())) continue;
      for (Instruction &instruction : instructions(function))
        if (auto *call = dyn_cast<CallBase>(&instruction))
          if (auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts()))
            if (entryOnly.count(callee->getName().str())) {
              errs() << "entry-only member has ordinary caller: " << callee->getName() << '\n'; return 1;
            }
    }
    for (const auto &symbol : entryOnly) {
      if (!exports.count(symbol)) {
        errs() << "entry-only member must be an export: " << symbol << '\n'; return 1;
      }
      names.erase(symbol);
    }
  }
  names.insert(entries.begin(), entries.end());
  names.insert(typedEntries.begin(), typedEntries.end());
  std::set<std::string> statics;
  std::set<std::string> nativeContextMembers;
  for (const Function &function : *source)
    if (nativeContextEntry(function)) nativeContextMembers.insert(entrySource(function).str());
  for (const std::string &member : names)
    if (auto *function = source->getFunction(member))
      if (!entries.count(member) &&
          (function->getMetadata("ebpfos.component.caller-context") ||
           (function->hasLocalLinkage() &&
            (function->getReturnType()->isPointerTy() || nativeContextMembers.count(member)))))
        statics.insert(member);
  if (!StaticMembers.empty()) {
    std::ifstream policy(StaticMembers);
    if (!policy) { errs() << "cannot read static members\n"; return 1; }
    while (policy >> name) {
      if (!names.count(name) || entries.count(name) || typedEntries.count(name)) {
        errs() << "static member outside component: " << name << '\n'; return 1;
      }
      statics.insert(name);
    }
  }
  std::set<std::string> stubs;
  if (!StubImports.empty()) {
    std::ifstream imports(StubImports);
    if (!imports) { errs() << "cannot read stub imports\n"; return 1; }
    while (imports >> name) stubs.insert(name);
    for (const std::string &symbol : stubs) {
      if (entries.count(symbol) || !source->getFunction(symbol)) {
        errs() << "invalid import stub: " << symbol << '\n'; return 1;
      }
    }
  }
  SmallPtrSet<const GlobalValue *, 32> definitions;
  SmallPtrSet<const Constant *, 32> seen;
  // Preserve data referenced by the selected bodies, including initializers.
  // Function references outside membership remain declarations/imports.
  auto data = [&](auto &&self, const Value *value) -> void {
    if (auto *global = dyn_cast<GlobalVariable>(value)) {
      if (!definitions.insert(global).second) return;
      if (global->hasInitializer()) self(self, global->getInitializer());
    } else if (auto *constant = dyn_cast<Constant>(value)) {
      if (!seen.insert(constant).second || isa<Function>(constant)) return;
      for (const Value *operand : constant->operands()) self(self, operand);
    }
  };
  for (const GlobalVariable &global : source->globals())
    if (global.getSection() == "license") definitions.insert(&global);
  for (const std::string &member : names) {
    Function *function = source->getFunction(member);
    if (!function || function->isDeclaration()) {
      errs() << "missing member definition: " << member << '\n'; return 1;
    }
    if ((Scalar || ScalarEntries) && !scalarSignature(*function)) {
      errs() << "unsupported diagnostic signature: " << member << '\n'; return 2;
    }
    if (stubs.count(member)) continue;
    definitions.insert(function);
    for (Instruction &instruction : instructions(function))
      for (const Value *operand : instruction.operands()) data(data, operand);
  }
  // Aliases require an explicit import/state binding rather than an alias to
  // an omitted definition (invalid LLVM IR). Refuse that case honestly.
  for (const GlobalAlias &alias : source->aliases())
    if (seen.contains(&alias)) {
      errs() << "alias needs import binding: " << alias.getName() << '\n'; return 1;
    }
  ValueToValueMapTy mapping;
  auto module = CloneModule(*source, mapping, [&](const GlobalValue *value) {
    return definitions.contains(value);
  });
  // CloneModule omits function debug attachments when cloning declarations.
  // Reattach mapped source signatures before downstream BTF recovery/dispatch.
  for (Function &function : *module)
    if (function.isDeclaration())
      if (auto *original = source->getFunction(function.getName()))
        if (auto *debug = original->getSubprogram())
          importDebug(function, cast<DISubprogram>(MapMetadata(debug, mapping)));
  if (!Component.empty() && !plan.annotate(*module, names, nativeAddresses)) return 1;
  if (!ComponentImports.empty()) {
    std::ifstream imports(ComponentImports);
    if (!imports) { errs() << "cannot read component imports\n"; return 1; }
    std::string symbol, bridge;
    std::set<std::string> bound;
    while (imports >> symbol >> bridge) {
      auto *function = module->getFunction(symbol);
      auto *original = source->getFunction(symbol);
      if (!bound.insert(symbol).second || names.count(symbol) || stubs.count(symbol) ||
          !function || !function->isDeclaration() || !original->getSubprogram() ||
          module->getNamedValue(bridge)) {
        errs() << "invalid component import: " << symbol << '\n'; return 1;
      }
      for (User *user : function->users()) {
        auto *call = dyn_cast<CallBase>(user);
        if (!call || call->getCalledOperand() != function) {
          errs() << "component import requires direct calls: " << symbol << '\n'; return 1;
        }
      }
      function->setName(bridge);
      function->setLinkage(GlobalValue::ExternalLinkage);
      function->setVisibility(GlobalValue::DefaultVisibility);
      function->setDSOLocal(false);
      function->setSection(".ksyms");
      auto *old = original->getSubprogram();
      function->setSubprogram(DISubprogram::get(context, old->getScope(), bridge,
        bridge, old->getFile(), old->getLine(), old->getType(), old->getScopeLine(),
        old->getContainingType(), old->getVirtualIndex(), old->getThisAdjustment(),
        old->getFlags() & ~DINode::FlagAllCallsDescribed,
        DISubprogram::SPFlagZero, nullptr, old->getTemplateParams()));
    }
    if (!imports.eof()) { errs() << "malformed component imports\n"; return 1; }
    discardNativePurity(*module);
  }
  for (const std::string &symbol : stubs) {
    Function *function = module->getFunction(symbol);
    if (!function || function->getMetadata("ebpfos.component.import") || function->isVarArg() ||
        !(function->getReturnType()->isVoidTy() || function->getReturnType()->isIntegerTy())) {
      errs() << "unsupported import stub signature: " << symbol << '\n'; return 1;
    }
    // A typed placeholder, never a fallback implementation. The loader must
    // bind every stub before exposing any entry. The original export body is
    // compiled separately and must still pass the stock verifier.
    IRBuilder<> stub(BasicBlock::Create(context, "unbound", function));
    if (function->getReturnType()->isVoidTy()) stub.CreateRetVoid();
    else stub.CreateRet(Constant::getNullValue(function->getReturnType()));
    if (auto *subprogram = source->getFunction(symbol)->getSubprogram())
      function->setSubprogram(cast<DISubprogram>(MapMetadata(subprogram, mapping)));
    function->setMetadata("ebpfos.import.stub", MDNode::get(context, MDString::get(context, symbol)));
  }
  if (!NativeAddresses.empty()) {
    std::set<std::string> typed;
    if (!NativeBtf.empty()) {
      std::ifstream btf(NativeBtf);
      if (!btf) { errs() << "native binding files missing\n"; return 1; }
      while (btf >> name) typed.insert(name);
    } else if (!plan.nativeFunctions(typed)) {
      errs() << "native binding requires image-btf or native-btf-functions\n"; return 1;
    }
    for (const auto &[name, address] : nativeAddresses) {
      Function *function = module->getFunction(name);
      if (!function || !function->isDeclaration() || !typed.count(name) ||
          function->getMetadata("ebpfos.component.import")) continue;
      auto *original = source->getFunction(name);
      for (User *user : make_early_inc_range(function->users())) {
        auto *call = dyn_cast<CallInst>(user);
        if (!call || call->getCalledOperand() != function) continue;
        auto *record = MDNode::get(context, {MDString::get(context, name),
              original->getSubprogram() ? original->getSubprogram()->getType() : nullptr});
        call->setMetadata("ebpfos.indirect.targets", MDNode::get(context, {
              MDString::get(context, "direct-native"), record}));
        call->setCalledOperand(ConstantExpr::getIntToPtr(
              ConstantInt::get(Type::getInt64Ty(context), address),
              function->getType()));
      }
    }
  }
  module->setModuleInlineAsm(""); // Native registration asm has no function owner.
  {
    component_scopes::Analysis scopes(*module, false, &nativeAddresses);
    std::unique_ptr<raw_fd_ostream> report;
    if (!ScopeJoins.empty()) {
      std::error_code ec;
      report = std::make_unique<raw_fd_ostream>(ScopeJoins, ec);
      if (ec) { errs() << ec.message() << '\n'; return 1; }
      *report << "entry\tscope\topen_function\topen_site\tclose_function\tclose_site\n";
    }
    unsigned joins = 0;
    for (const std::string &entry : entries) {
      auto effect = scopes.function(module->getFunction(entry));
      if (!effect || !effect->balanced()) continue;
      for (const auto &pair : effect->pairs) {
        if (report) *report << entry << '\t' << pair << '\n';
        ++joins;
      }
    }
    for (Function &function : *module) {
      if (function.isDeclaration() || entries.count(function.getName().str()) ||
          typedEntries.count(function.getName().str())) continue;
      auto effect = scopes.function(&function);
      // Caller-held scopes require caller-context verification regardless of
      // whether placement diagnostics were requested. Component boundaries
      // stay global and must balance on their own (or be rejected by stock).
      if (effect && !effect->balanced()) statics.insert(function.getName().str());
    }
    errs() << "LK_SCOPE_JOINS instances=" << joins << " analysis=explicit-kfunc-placement-only\n";
  }
  for (StringRef used : {"llvm.used", "llvm.compiler.used"})
    if (auto *global = module->getGlobalVariable(used, true)) global->eraseFromParent();
  // Keep map definitions alive without llvm.used: LLVM otherwise emits one
  // GNU-retained .maps section per map, which libbpf cannot open. Their ELF
  // linkage is a data interface, carried in the C++ public API below rather
  // than relying on llvm.used to block downstream internalization.
  SmallVector<GlobalValue *> retained;
  // Dispatch inventories are metadata-only edges. Keep their local bodies
  // until I emits real calls and releases the cut retention records.
  for (Function &function : *module)
    if (!function.isDeclaration() && function.getMetadata("ebpfos.cut.retain"))
      retained.push_back(&function);
  for (GlobalVariable &global : module->globals())
    if (global.hasInitializer() && global.getSection() == ".maps") {
      global.setLinkage(GlobalValue::ExternalLinkage);
      global.setVisibility(GlobalValue::DefaultVisibility);
      global.setComdat(nullptr);
      retained.push_back(&global);
    }
  if (!retained.empty()) appendToCompilerUsed(*module, retained);
  if (EntryDebug) {
    DIBuilder debug(*module);
    auto *file = debug.createFile("component-entry", ".");
    debug.createCompileUnit(dwarf::DW_LANG_C, file, "LLVM component linker", false, "", 0);
    auto *integer = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
    auto *pointer = debug.createPointerType(nullptr, 64);
    auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray({integer, pointer}));
    for (const std::string &symbol : entries) {
      Function *entry = module->getFunction(symbol);
      if (entry->getSubprogram()) continue;
      if (!entry->getReturnType()->isIntegerTy(32) || entry->arg_size() != 1 ||
          !entry->getArg(0)->getType()->isPointerTy()) {
        errs() << "unsupported generated entry signature: " << symbol << '\n'; return 1;
      }
      auto *subprogram = debug.createFunction(file, symbol, symbol, file, 1, type,
          1, DINode::FlagZero, DISubprogram::SPFlagDefinition);
      entry->setSubprogram(subprogram);
      auto *parameter = debug.createParameterVariable(subprogram, "ctx", 1, file, 1, pointer, true);
      debug.insertDbgValueIntrinsic(entry->getArg(0), parameter, debug.createExpression(),
          DILocation::get(context, 1, 1, subprogram), &*entry->getEntryBlock().begin());
      for (Instruction &instruction : instructions(entry))
        if (!instruction.getDebugLoc())
          instruction.setDebugLoc(DILocation::get(context, 1, 1, subprogram));
    }
    debug.finalize();
  }
  ValueToValueMapTy debugMap;
  SmallVector<std::pair<DISubprogram *, DISubprogram *>, 8> debugUpdates;
  for (Function &function : *module) {
    if (function.isDeclaration()) {
      importDebug(function, function.getSubprogram());
      continue;
    }
    if (!entries.count(function.getName().str()) &&
        (!function.getSubprogram() || !function.getSubprogram()->getType())) {
      errs() << "member lacks BTF source signature: " << function.getName() << '\n';
      return 1;
    }
    bool local = statics.count(function.getName().str());
    function.setLinkage(local ? GlobalValue::InternalLinkage : GlobalValue::ExternalLinkage);
    // Linux IR uses hidden visibility. Libbpf deliberately treats hidden
    // subprograms as static even if their ELF binding and BTF say global.
    function.setVisibility(GlobalValue::DefaultVisibility);
    function.setDSOLocal(true);
    function.setComdat(nullptr);
    // Entry wrappers keep their original program type (e.g. raw tracepoint).
    // Members have one ELF body; libbpf copies the reachable closure per entry.
    if (!entries.count(function.getName().str())) function.setSection(".text");
    else if (function.getSection().empty() || function.getSection() == ".text")
      function.setSection("syscall");
    function.removeFnAttr(Attribute::AlwaysInline);
    function.addFnAttr(Attribute::NoInline);
    if (auto *old = function.getSubprogram()) {
      SmallVector<Metadata *> annotations;
      if (auto *existing = old->getRawAnnotations())
        for (const MDOperand &annotation : cast<MDTuple>(existing)->operands())
          annotations.push_back(annotation.get());
      // Publication must select the checked typed export after unit assembly
      // gives each helper a distinct name. Pointer/context helpers execute only
      // through their checked root and must not become direct typed exports.
      if (typedEntries.count(function.getName().str()) && !local) {
        auto *marker = MDTuple::get(context, {MDString::get(context, "btf_decl_tag"),
          MDString::get(context, "ebpfos.component.typed_entry")});
        if (!llvm::is_contained(annotations, marker)) annotations.push_back(marker);
      }
      auto *updated = DISubprogram::getDistinct(context, old->getScope(),
        (entries.count(function.getName().str()) || typedEntries.count(function.getName().str()))
          ? function.getName() : old->getName(),
        function.getName(), old->getFile(), old->getLine(), old->getType(), old->getScopeLine(),
        old->getContainingType(), old->getVirtualIndex(), old->getThisAdjustment(),
        old->getFlags(), local ? old->getSPFlags() | DISubprogram::SPFlagLocalToUnit
                              : old->getSPFlags() & ~DISubprogram::SPFlagLocalToUnit,
        old->getUnit(), old->getTemplateParams(), old->getDeclaration(),
        nullptr, old->getThrownTypes(), MDTuple::get(context, annotations), old->getTargetFuncName());
      debugMap.MD()[old].reset(updated);
      debugUpdates.emplace_back(old, updated);
      function.setSubprogram(updated);
    }
    for (Argument &arg : function.args()) debugMap[&arg] = &arg;
    for (BasicBlock &block : function) {
      debugMap[&block] = &block;
      for (Instruction &instruction : block) debugMap[&instruction] = &instruction;
    }
  }
  for (Function &function : *module)
    for (Instruction &instruction : instructions(function))
      RemapInstruction(&instruction, debugMap,
                       RF_IgnoreMissingLocals | RF_ReuseAndMutateDistinctMDs);
  for (auto [old, updated] : debugUpdates)
    if (old->getRawRetainedNodes())
      updated->replaceRetainedNodes(cast<MDTuple>(MapMetadata(old->getRawRetainedNodes(),
                                debugMap, RF_ReuseAndMutateDistinctMDs)));
  // LLVM's BPF emitter reads parameter names from the subprogram's retained
  // nodes. Finalizing DIBuilder alone left these cloned scopes without them;
  // explicitly retain parameters, fixing stock BTF's observed Invalid arg#1.
  DIBuilder entryParameters(*module, true);
  std::set<std::string> describedEntries = entries;
  describedEntries.insert(typedEntries.begin(), typedEntries.end());
  for (const std::string &name : describedEntries) {
    Function &function = *module->getFunction(name);
    if (!entryRecord(function) && !function.getMetadata("ebpfos.route.admission")) continue;
    auto *scope = function.getSubprogram();
    if (!scope || !scope->getType()) continue;
    auto signature = scope->getType()->getTypeArray();
    if (signature.size() != function.arg_size() + 1) continue;
    SmallVector<Metadata *> retained;
    for (DINode *node : scope->getRetainedNodes()) retained.push_back(node);
    for (Argument &argument : function.args()) {
      bool described = false;
      for (Metadata *node : retained)
        if (auto *variable = dyn_cast<DILocalVariable>(node))
          if (variable->getScope() == scope && !variable->getName().empty() &&
              variable->getArg() == argument.getArgNo() + 1) described = true;
      if (described) continue;
      auto *type = dyn_cast_or_null<DIType>(signature[argument.getArgNo() + 1]);
      if (!type) continue;
      auto *parameter = entryParameters.createParameterVariable(scope,
        "arg" + std::to_string(argument.getArgNo()), argument.getArgNo() + 1,
        scope->getFile(), scope->getLine(), type, true);
      retained.push_back(parameter);
    }
    scope->replaceRetainedNodes(MDTuple::get(context, retained));
  }
  entryParameters.finalize();
  if (Scalar || ScalarEntries) {
    if (module->getNamedValue("lk_diagnostic")) {
      errs() << "diagnostic entry collision\n"; return 1;
    }
    DIBuilder debug(*module);
    auto *file = debug.createFile("component-diagnostic", ".");
    debug.createCompileUnit(dwarf::DW_LANG_C, file, "LLVM component linker", false, "", 0);
    auto *integer = debug.createBasicType("int", 32, dwarf::DW_ATE_signed);
    auto *pointer = debug.createPointerType(nullptr, 64);
    auto *type = debug.createSubroutineType(debug.getOrCreateTypeArray({integer, pointer}));
    std::vector<std::string> roots;
    if (Scalar) roots.emplace_back("");
    else roots.assign(names.begin(), names.end());
    for (const std::string &root : roots) {
      std::string entryName = Scalar ? "lk_diagnostic" : "lk_entry_" + root;
      if (module->getNamedValue(entryName)) { errs() << "entry collision\n"; return 1; }
      entries.insert(entryName);
      auto *entry = Function::Create(FunctionType::get(Type::getInt32Ty(context),
            {PointerType::get(context, 0)}, false), GlobalValue::ExternalLinkage,
            entryName, *module);
      entry->setSection("syscall");
      auto *subprogram = debug.createFunction(file, entry->getName(), entry->getName(),
            file, 1, type, 1, DINode::FlagZero, DISubprogram::SPFlagDefinition);
      entry->setSubprogram(subprogram);
      IRBuilder<> b(BasicBlock::Create(context, "entry", entry));
      b.SetCurrentDebugLocation(DILocation::get(context, 1, 1, subprogram));
      auto *parameter = debug.createParameterVariable(subprogram, "ctx", 1, file, 1,
                                                       pointer, true);
      debug.insertDbgValueIntrinsic(entry->getArg(0), parameter, debug.createExpression(),
            DILocation::get(context, 1, 1, subprogram), b.GetInsertBlock());
      Value *ctx = entry->getArg(0);
      BasicBlock *done = nullptr;
      SwitchInst *dispatch = nullptr;
      if (Scalar) {
        Value *selector = b.CreateLoad(b.getInt64Ty(), ctx);
        done = BasicBlock::Create(context, "invalid", entry);
        dispatch = b.CreateSwitch(selector, done, names.size());
      }
      unsigned slot = 0;
      for (const std::string &member : names) {
        if (!Scalar && member != root) continue;
        Function *function = module->getFunction(member);
        if (Scalar) {
          b.SetInsertPoint(BasicBlock::Create(context, "member", entry));
          dispatch->addCase(b.getInt64(slot++), b.GetInsertBlock());
        }
        SmallVector<Value *, 5> args;
        unsigned index = 1;
        for (Argument &arg : function->args()) {
          Value *address = b.CreateGEP(b.getInt64Ty(), ctx, b.getInt64(index++));
          args.push_back(b.CreateZExtOrTrunc(b.CreateLoad(b.getInt64Ty(), address), arg.getType()));
        }
        auto *call = b.CreateCall(function, args);
        Value *result = function->getReturnType()->isVoidTy() ? b.getInt64(0)
                                       : b.CreateZExtOrTrunc(call, b.getInt64Ty());
        b.CreateStore(result, b.CreateGEP(b.getInt64Ty(), ctx, b.getInt64(6)));
        b.CreateRet(b.getInt32(0));
      }
      if (Scalar) {
        b.SetInsertPoint(done);
        b.CreateRet(b.getInt32(-22));
      }
    }
    debug.finalize();
    bool hasLicense = false;
    for (const GlobalVariable &global : module->globals())
      hasLicense |= global.hasInitializer() && global.getSection() == "license";
    if (!hasLicense) {
      auto *license = new GlobalVariable(*module, ConstantDataArray::getString(context, "GPL")->getType(),
          true, GlobalValue::ExternalLinkage, ConstantDataArray::getString(context, "GPL"), "lk_license");
      license->setSection("license");
    }
  }
  ModuleAnalysisManager analysis;
  PassBuilder builder;
  builder.registerModuleAnalyses(analysis);
  GlobalDCEPass().run(*module, analysis);
  StripDeadDebugInfoPass().run(*module, analysis);
  component_link::finalizeSubprograms(*module);
  retainDefinedEntryRecords(*module);
  if (verifyModule(*module, &errs())) return 1;
  std::error_code ec;
  raw_fd_ostream graph(Graph, ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  graph << "caller\tcallee\tkind\n";
  for (Function &caller : *module)
    for (Instruction &instruction : instructions(caller))
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        auto *callee = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
        if (callee && callee->isIntrinsic()) continue;
        graph << caller.getName() << '\t' << (callee ? callee->getName() : "?") << '\t'
          << (!callee ? "indirect_or_machine" : callee->getMetadata("ebpfos.component.import")
                ? "component_entry_pending" : callee->isDeclaration()
                ? "import_boundary" : stubs.count(callee->getName().str())
                ? "compiled_import_stub" : "compiled_direct") << '\n';
        if (!callee)
          if (auto *inventory = call->getMetadata("ebpfos.indirect.targets"))
            for (unsigned i = 1; i < inventory->getNumOperands(); ++i) {
              auto *target = dyn_cast_or_null<MDNode>(inventory->getOperand(i));
              auto *name = target && target->getNumOperands()
                ? dyn_cast_or_null<MDString>(target->getOperand(0)) : nullptr;
              if (!name) continue;
              bool pending = false;
              if (auto *imports = call->getMetadata("ebpfos.component.import.targets"))
                for (const auto &operand : imports->operands()) {
                  auto *record = dyn_cast_or_null<MDNode>(operand);
                  auto *symbol = record && record->getNumOperands()
                    ? dyn_cast_or_null<MDString>(record->getOperand(0)) : nullptr;
                  pending |= symbol && symbol->getString() == name->getString();
                }
              if (pending || names.count(name->getString().str()))
                graph << caller.getName() << '\t' << name->getString()
                      << (pending ? "\tcomponent_indirect_entry_pending\n"
                                  : "\tcompiled_indirect_candidate\n");
            }
      }
  if (!Layout.empty()) {
    raw_fd_ostream layout(Layout, ec);
    if (ec) { errs() << ec.message() << '\n'; return 1; }
    std::map<std::string, std::set<std::string>> users;
    std::set<std::string> inlinedEntries;
    bool pendingDispatch = false;
    for (const std::string &root : entries) {
      std::set<std::string> visited;
      auto walk = [&](auto &&self, Function *function) -> void {
        if (!function || function->isDeclaration() ||
            !visited.insert(function->getName().str()).second) return;
        users[function->getName().str()].insert(root);
        auto symbol = entrySource(*function).str();
        if (nativeContextEntry(*function) || entryOnly.count(symbol)) {
          auto *member = module->getFunction(symbol);
          // Native byval, caller-observation and resumable implementations
          // can be folded into an entry or its typed helper. Count the source
          // placement reached by this program without inventing a FUNC record.
          if (!member || member->isDeclaration()) {
            users[symbol].insert(root);
            inlinedEntries.insert(symbol);
          }
        }
        for (Instruction &instruction : instructions(function))
          if (auto *call = dyn_cast<CallBase>(&instruction)) {
            self(self, dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts()));
            if (auto *inventory = call->getMetadata("ebpfos.indirect.targets"))
              for (unsigned i = 1; i < inventory->getNumOperands(); ++i) {
                auto *target = dyn_cast_or_null<MDNode>(inventory->getOperand(i));
                auto *name = target && target->getNumOperands()
                  ? dyn_cast_or_null<MDString>(target->getOperand(0)) : nullptr;
                if (name && names.count(name->getString().str())) {
                  pendingDispatch = true;
                  self(self, module->getFunction(name->getString()));
                }
              }
          }
      };
      walk(walk, module->getFunction(root));
    }
    layout << "function\tentry_programs\tentry_users\tpolicy\treachability\n";
    for (const auto &[member, roots] : users) {
      layout << member << '\t' << roots.size() << '\t';
      bool first = true;
      for (const std::string &root : roots) {
        if (!first) layout << ',';
        layout << root; first = false;
      }
      layout << '\t' << (inlinedEntries.count(member) ? "inlined_entry" :
                        statics.count(member) ? "static" : "global") << '\t'
             << (pendingDispatch ? "candidate_upper_bound" : "direct") << '\n';
    }
  }
  if (!EntriesOutput.empty()) {
    raw_fd_ostream table(EntriesOutput, ec);
    if (ec) { errs() << ec.message() << '\n'; return 1; }
    table << "symbol\tentry\tpolicy\n";
    for (const auto &name : entries) {
      Function *function = module->getFunction(name);
      StringRef symbol = entrySource(*function);
      if (symbol.empty()) symbol = admissionSource(*function);
      if (symbol.empty()) symbol = function->getName();
      table << symbol << '\t' << name << '\t'
            << (entryOnly.count(symbol.str()) ? "entry_context" :
                statics.count(symbol.str()) ? "static" : "global") << '\n';
    }
    table.flush();
    if (table.has_error()) { errs() << "entry table write failed\n"; return 1; }
  }
  if (!EntryPairsOutput.empty()) {
    raw_fd_ostream table(EntryPairsOutput, ec);
    if (ec) { errs() << ec.message() << '\n'; return 1; }
    table << "symbol\tentry\ttyped_entry\tentry_mode\n";
    for (const auto &name : entries) {
      Function *function = module->getFunction(name);
      if (nativeContextEntry(*function)) {
        table << entrySource(*function) << '\t' << name << "\t\ttyped-native-context\n";
        continue;
      }
      auto *record = function->getMetadata("ebpfos.route.admission");
      if (!record) continue;
      auto *typedName = record->getNumOperands() > 1 ? dyn_cast_or_null<MDString>(record->getOperand(1)) : nullptr;
      auto *typed = typedName ? module->getFunction(typedName->getString()) : nullptr;
      if (!typed || typed->isDeclaration() || typed->getMetadata("ebpfos.route.entry") != record) {
        errs() << "compiled admission/export mismatch: " << name << '\n'; return 1;
      }
      table << admissionSource(*function) << '\t' << name << '\t'
            << typedName->getString() << '\t'
            << (typed->hasLocalLinkage() && typed->getReturnType()->isPointerTy()
                ? "typed-pointer-context" : "typed-export") << '\n';
    }
    table.flush();
    if (table.has_error()) { errs() << "entry pair table write failed\n"; return 1; }
  }
  if (!PublicAPIOutput.empty()) {
    raw_fd_ostream table(PublicAPIOutput, ec);
    if (ec) { errs() << ec.message() << '\n'; return 1; }
    std::map<std::string, std::string> exports;
    for (const Function &function : *module)
      if (!function.isDeclaration() && !function.hasLocalLinkage())
        exports[function.getName().str()] = "function";
    for (const GlobalVariable &global : module->globals())
      if (global.hasInitializer() &&
          (global.getSection() == ".maps" || global.getSection() == "license"))
        exports[global.getName().str()] = global.getSection().str();
    table << "symbol\tkind\n";
    for (const auto &[symbol, kind] : exports) table << symbol << '\t' << kind << '\n';
    table.flush();
    if (table.has_error()) { errs() << "public API table write failed\n"; return 1; }
  }
  raw_fd_ostream output(Output, ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  WriteBitcodeToFile(*module, output);
}
