// SPDX-License-Identifier: GPL-2.0-only
// Component boundaries are compiler analysis, never source-text generation.
#include "component_graph.h"
#include "llvm/ADT/SmallString.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
#include "kbuild.h"
#include "type_inventory.h"
#include <map>
#include <functional>
#include <set>
#include <string>
#include <tuple>
using namespace llvm;
using Names = std::set<std::string>;
static cl::opt<std::string> input(cl::Positional, cl::Required, cl::desc("image IR"));
static cl::opt<std::string> sourceRoot("source-root", cl::desc("source path in debug information"));
static cl::opt<std::string> kbuildSource("kbuild-source", cl::desc("configured Linux source tree"));
static cl::opt<std::string> kbuildConfig("kbuild-config", cl::desc("configured image .config"));
static cl::opt<std::string> kbuildWork("kbuild-work", cl::desc("GNU make inventory scratch directory"));
static cl::opt<std::string> kbuildArch("kbuild-arch", cl::init("x86"));
static cl::opt<std::string> typeFacts("type-facts", cl::desc("E2 exact IR memory inventory directory"));
static cl::opt<std::string> btfPath("btf", cl::desc("BTF for type layout versions"));
static cl::opt<std::string> elfPath("elf", cl::desc("native ELF for the BTF pointer size"));
struct FunctionInfo {
  std::string name, file, unit;
  Names units;
  Names externalCallees;
  bool body = false, addressTaken = false;
  unsigned indirect = 0, assembly = 0;
};
struct Component {
  std::string id, kind;
  std::set<unsigned> seeds;
  json::Array bindings, tables;
  Names objects, declarations, externalMethods;
};
static std::string source(const DIFile *file) {
  if (!file) return "";
  SmallString<256> path;
  if (!sys::path::is_absolute(file->getFilename())) path = file->getDirectory();
  sys::path::append(path, file->getFilename());sys::path::remove_dots(path, true);
  StringRef value = path;
  if (!sourceRoot.empty() && value.starts_with(sourceRoot + "/"))
    value = value.drop_front(sourceRoot.size() + 1);
  return value.str();
}
static std::string recordName(StructType *type) {
  if (!type->hasName()) return "";
  StringRef name = type->getName();name.consume_front("struct.");
  auto pieces = name.rsplit('.');
  if (!pieces.second.empty() && llvm::all_of(pieces.second, [](char c){return c >= '0' && c <= '9';}))
    name = pieces.first;
  return name.str();
}
static bool operation(StringRef name) {
  return name.ends_with("_operations") || name.ends_with("_ops") ||
         name == "sched_class" || name == "proto";
}
static json::Array strings(const Names &values) {
  json::Array out;for (auto &value : values) out.push_back(value);return out;
}
int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv, "Linux component discovery\n");
  LLVMContext context;SMDiagnostic diagnostic;
  auto module = parseIRFile(input, diagnostic, context);
  if (!module) {diagnostic.print(argv[0], errs());return 1;}
  if (!typeFacts.empty() && (btfPath.empty() || elfPath.empty())) {
    errs() << "type facts require --btf and --elf\n";return 2;
  }
  ebpfos::components::TypeInventory typeInventory(typeFacts,btfPath,elfPath);
  if (sourceRoot.empty()) {
    std::string common;
    for (auto *unit : module->debug_compile_units()) {
      auto directory = sys::path::parent_path(source(unit->getFile())).str();
      if (common.empty()) common = directory;
      while (!common.empty() && common != "/" && directory != common && !StringRef(directory).starts_with(common + "/"))
        common = sys::path::parent_path(common).str();
    }
    sourceRoot = common;
  }
  std::vector<FunctionInfo> functions;
  std::vector<std::set<unsigned>> edges, holders;
  std::map<std::string, unsigned> names;
  std::map<const DISubprogram *, unsigned> scopes;
  std::map<Function *, unsigned> definitions;
  auto node = [&](const std::string &name) {
    auto [it, added] = names.emplace(name, functions.size());
    if (added) {functions.push_back({name, "", ""});edges.emplace_back();holders.emplace_back();}
    return it->second;
  };
  auto scopeNode = [&](const DISubprogram *scope) {
    auto found = scopes.find(scope);if (found != scopes.end()) return found->second;
    std::string name = scope->getLinkageName().str();
    if (name.empty()) name = source(scope->getFile()) + ":" + std::to_string(scope->getLine()) + ":" + scope->getName().str();
    unsigned id = node(name);scopes[scope] = id;
    functions[id].file = source(scope->getFile());
    functions[id].unit = scope->getUnit() ? source(scope->getUnit()->getFile()) : "";
    if (!functions[id].unit.empty()) functions[id].units.insert(functions[id].unit);
    return id;
  };
  for (auto &function : *module) if (!function.isDeclaration()) {
    unsigned id = node(function.getName().str());definitions[&function] = id;
    functions[id].body = true;functions[id].addressTaken = function.hasAddressTaken();
    if (auto *scope = function.getSubprogram()) {
      scopes[scope] = id;functions[id].file = source(scope->getFile());
      functions[id].unit = scope->getUnit() ? source(scope->getUnit()->getFile()) : "";
      if (!functions[id].unit.empty()) functions[id].units.insert(functions[id].unit);
    }
  }
  std::map<std::string, Component> components;
  std::map<std::string, int64_t> callSites;
  auto component = [&](const std::string &kind, const std::string &name) -> Component & {
    std::string id = kind + ":" + name;
    auto [it, added] = components.try_emplace(id);
    if (added) {it->second.id = id;it->second.kind = kind;}
    return it->second;
  };
  // Static operations instances, including nested arrays/structures. Record
  // every slot, not just methods with unique names or selected prototypes.
  auto visit = [&](auto &&self, Constant *value, GlobalVariable &global,
                   std::string path) -> void {
    if (auto *aggregate = dyn_cast<ConstantStruct>(value)) {
      auto type = recordName(aggregate->getType());
      if (operation(type)) {
        auto &c = component("operations", global.getName().str() + path);
        c.tables.push_back(json::Object{{"symbol",global.getName()},{"type",type},{"path",path}});
        std::function<void(Constant *, std::string)> slots = [&](Constant *slot, std::string field) {
          if (auto *function = dyn_cast<Function>(slot->stripPointerCasts())) {
            auto found = definitions.find(function);
            c.bindings.push_back(json::Object{{"table",global.getName()},{"type",type},
              {"slot",field},{"function",function->getName()},{"defined",found != definitions.end()}});
            if (found != definitions.end()) c.seeds.insert(found->second);
            else if (!function->isIntrinsic()) c.externalMethods.insert(function->getName().str());
          } else if (isa<ConstantAggregate>(slot))
            for (unsigned index = 0;index < slot->getNumOperands();++index)
              slots(cast<Constant>(slot->getOperand(index)),field + "." + std::to_string(index));
        };
        for (unsigned index = 0;index < aggregate->getNumOperands();++index)
          slots(cast<Constant>(aggregate->getOperand(index)),std::to_string(index));
      }
    }
    if (isa<ConstantAggregate>(value))
      for (unsigned index = 0;index < value->getNumOperands();++index)
        self(self, cast<Constant>(value->getOperand(index)), global, path + "." + std::to_string(index));
  };
  for (auto &global : module->globals()) if (global.hasInitializer()) {
    visit(visit, global.getInitializer(), global, "");
    // Linux declares syscall dispatch arrays. Group their entries by the
    // defining compile unit, retaining all ABI tables and their exact slots.
    if (global.getName().contains("sys_call_table")) {
      std::function<void(Constant *, std::string)> syscall = [&](Constant *value, std::string slot) {
        if (auto *function = dyn_cast<Function>(value->stripPointerCasts())) {
          auto found = definitions.find(function);if (found == definitions.end()) return;
          auto &c = component("syscalls",functions[found->second].unit);
          c.seeds.insert(found->second);
          c.bindings.push_back(json::Object{{"table",global.getName()},{"slot",slot},{"function",function->getName()}});
        } else if (isa<ConstantAggregate>(value))
          for (unsigned index = 0;index < value->getNumOperands();++index)
            syscall(cast<Constant>(value->getOperand(index)),slot + "." + std::to_string(index));
      };
      syscall(global.getInitializer(), "");
    }
  }
  // Debug inline scopes retain bodies that have no independent symbol. Add
  // source edges through the inline chain; the real holder is an extra entry
  // when that holder is outside the component. Never manufacture a symbol.
  for (auto &function : *module) if (!function.isDeclaration()) {
    unsigned real = definitions.at(&function);
    for (auto &instruction : instructions(function)) {
      unsigned caller = real;std::vector<unsigned> chain;
      for (auto *location = instruction.getDebugLoc().get();location;location = location->getInlinedAt())
        if (auto *scope = location->getScope()->getSubprogram()) chain.push_back(scopeNode(scope));
      for (auto it = chain.rbegin();it != chain.rend();++it) {
        if (caller != *it) edges[caller].insert(*it);
        caller = *it;if (caller != real) holders[caller].insert(real);
        if (!functions[real].unit.empty()) functions[caller].units.insert(functions[real].unit);
      }
      if (auto *call = dyn_cast<CallBase>(&instruction)) {
        if (call->isInlineAsm()) {++callSites["assembly"];++functions[caller].assembly;continue;}
        auto *target = dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts());
        if (target) {
          if (auto found = definitions.find(target);found != definitions.end()) {
            ++callSites["defined_direct"];edges[caller].insert(found->second);
          } else {
            ++callSites[target->isIntrinsic() ? "intrinsic" : "external_direct"];
            if (!target->isIntrinsic()) functions[caller].externalCallees.insert(target->getName().str());
          }
        } else {
          ++callSites[isa<GlobalAlias>(call->getCalledOperand()->stripPointerCasts()) ? "alias" : "indirect"];
          // This is an over-approximation, not a closed target-set proof.
          // Address-taken functions also have external incoming paths below.
          ++functions[caller].indirect;
          for (auto &[candidate, id] : definitions)
            if (functions[id].addressTaken && candidate->getFunctionType() == call->getFunctionType()) edges[caller].insert(id);
        }
      }
    }
  }
  // Compile-unit objects and subsystem directories are independent candidate
  // granularities; never silently call a source object a Kconfig feature.
  for (unsigned id = 0;id < functions.size();++id) {
    auto &f = functions[id];
    for (auto &unit : f.units) {
      component("object",unit).seeds.insert(id);
      component("subsystem",sys::path::parent_path(unit).str()).seeds.insert(id);
    }
  }
  ebpfos::components::BuildDiscovery build;
  if (!kbuildSource.empty()) {
    if (kbuildConfig.empty() || kbuildWork.empty()) {errs() << "Kbuild discovery requires --kbuild-config and --kbuild-work\n";return 2;}
    Names units;for (auto &function : functions) units.insert(function.units.begin(),function.units.end());
    build = ebpfos::components::discoverBuild(units,kbuildSource,kbuildConfig,kbuildWork,kbuildArch);
    for (auto &[name, group] : build.groups) {
      auto &c = component("kconfig",name);c.objects = group.objects;c.declarations = group.declarations;
      const auto &selectedUnits = group.units;
      for (unsigned id = 0;id < functions.size();++id)
        if (llvm::any_of(functions[id].units, [&](const std::string &unit){return selectedUnits.count(unit);})) c.seeds.insert(id);
    }
  }
  std::vector<std::set<unsigned>> callers(functions.size());
  for (unsigned from = 0;from < edges.size();++from)
    for (auto target : edges[from]) callers[target].insert(from);
  std::set<unsigned> roots;
  for (unsigned id = 0;id < functions.size();++id)
    if (callers[id].empty() || functions[id].addressTaken) roots.insert(id);
  json::Array output;
  for (auto family : {"operations", "syscalls", "object", "subsystem", "kconfig"}) {
    std::vector<Component *> selected;
    for (auto &[id, c] : components) if (c.kind == family) selected.push_back(&c);
    std::vector<std::set<int>> seeds(functions.size());
    for (unsigned index = 0;index < selected.size();++index)
      for (auto seed : selected[index]->seeds) seeds[seed].insert(index);
    auto owner = ebpfos::components::partition(edges,seeds,roots);
    for (unsigned index = 0;index < selected.size();++index) {
      auto &c = *selected[index];std::set<unsigned> members = c.seeds;
      for (unsigned id = 0;id < owner.size();++id) if (owner[id] == int(index)) members.insert(id);
      Names memberNames,entryNames,imports,inlineNames;unsigned indirect = 0,assembly = 0;
      Names declarations = c.externalMethods;
      for (auto id : members) {
        memberNames.insert(functions[id].name);indirect += functions[id].indirect;assembly += functions[id].assembly;
        bool outside = llvm::any_of(callers[id], [&](unsigned from){return !members.count(from);});
        if (outside || (c.seeds.count(id) && (c.kind == "operations" || c.kind == "syscalls" || roots.count(id))))
          entryNames.insert(functions[id].name);
        for (auto target : edges[id]) if (!members.count(target)) imports.insert(functions[target].name);
        declarations.insert(functions[id].externalCallees.begin(),functions[id].externalCallees.end());
        for (auto holder : holders[id]) if (!members.count(holder)) {
          entryNames.insert(functions[holder].name);inlineNames.insert(functions[holder].name);
        }
      }
      imports.insert(declarations.begin(),declarations.end());
      json::Object result{{"id",c.id},{"kind",c.kind},{"members",strings(memberNames)},
        {"entry_points",strings(entryNames)},{"inline_callers",strings(inlineNames)},
        {"imports",strings(imports)},{"declaration_imports",strings(declarations)},
        {"bindings",std::move(c.bindings)},
        {"operations_tables",std::move(c.tables)},
        {"build_objects",strings(c.objects)},{"build_declarations",strings(c.declarations)},
        {"open_indirect_calls",int64_t(indirect)},{"assembly_sites",int64_t(assembly)},
        {"owned_types",json::Array{}},{"owned_types_complete",false},
        {"replaceable",false}};
      if (typeInventory.enabled())
        for (auto &field : typeInventory.component(memberNames)) result[field.first] = std::move(field.second);
      output.push_back(std::move(result));
    }
  }
  json::Array declarations;
  for (auto &f : functions) declarations.push_back(json::Object{{"function",f.name},{"file",f.file},
    {"unit",f.unit},{"units",strings(f.units)},{"body",f.body}});
  json::Object callCounts;
  for (auto &[kind, count] : callSites) callCounts[kind] = count;
  json::Object result{{"schema",1},{"call_sites",std::move(callCounts)},
    {"source_root",sourceRoot.getValue()},
    {"graph_scope","IR calls and debug inline scopes; signature over-approximation for open indirect calls"},
    {"components",std::move(output)},{"functions",std::move(declarations)},
    {"kconfig_features_complete",!kbuildSource.empty() && build.complete},
    {"kbuild_evaluations",std::move(build.evaluations)},{"kbuild_unresolved",std::move(build.unresolved)},
    {"kbuild_unmapped_units",strings(build.unmappedUnits)},
    {"kbuild_generated_units",strings(build.generatedUnits)},
    {"native_inline_ranges_complete",false},
    {"boundary_refinement","dominance partition only; no call-frequency profile"}};
  if (typeInventory.enabled()) result["type_accesses"] = typeInventory.report();
  outs() << formatv("{0}\n",json::Value(std::move(result)));
}
