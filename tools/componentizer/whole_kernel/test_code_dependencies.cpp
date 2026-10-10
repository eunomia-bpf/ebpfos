// SPDX-License-Identifier: GPL-2.0-only
#include "../component_link/code_dependencies.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/Error.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
#include <fstream>
using namespace llvm;

static std::set<std::string> names(const std::set<Function *> &targets) {
  std::set<std::string> out;
  for (auto *target : targets) out.insert(target->getName().str());
  return out;
}
static void controls() {
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = parseAssemblyString(R"(
    @a = global {ptr, ptr} {ptr @b, ptr @left}
    @b = global {ptr, ptr} {ptr @a, ptr @right}
    @alias = alias {ptr, ptr}, ptr @a
    @unobserved = global ptr @unrelated
    @llvm.used = appending global [1 x ptr] [ptr @unrelated], section "llvm.metadata"
    declare void @missing()
    declare void @llvm.donothing()
    define void @left() { ret void }
    define void @right() { ret void }
    define void @unrelated() { ret void }
    define ptr @from_a() { ret ptr getelementptr ({ptr, ptr}, ptr @a, i64 0, i32 1) }
    define ptr @from_b() { ret ptr @b }
    @bound_table = constant {ptr} {ptr @bound}
    declare void @bound()
    declare void @bound2()
    define ptr @from_binding() { ret ptr @bound_table }
    define ptr @binding_value() { ret ptr @bound }
    define i64 @from_alias() {
      %value = ptrtoint ptr @alias to i64
      ret i64 %value
    }
    define void @direct_and_value(ptr %unknown) !test.debug.only !0 {
      call void @left()
      call void %unknown()
      call void @llvm.donothing()
      %address = ptrtoint ptr @missing to i64
      ret void
    }
    !0 = !{ptr @unrelated}
  )", diagnostic, context);
  if (!module || verifyModule(*module, &errs())) report_fatal_error("invalid compiler control");
  component_link::CodeDependencies dependencies;
  const std::set<std::string> pair{"left", "right"};
  // Query both cycle entries after caching the first one. The second walk
  // must not reuse an incomplete recursive prefix.
  for (StringRef root : {"from_a", "from_b", "from_alias", "from_a"})
    if (names(dependencies.forFunction(*module->getFunction(root))) != pair)
      report_fatal_error("initializer cycle or data alias lost a code dependency");
  if (names(dependencies.forFunction(*module->getFunction("direct_and_value"))) !=
      std::set<std::string>{"left", "missing"})
    report_fatal_error("code value/declaration lost or metadata counted as code");
  auto bind = [&](StringRef name, ArrayRef<StringRef> targets) {
    SmallVector<Metadata *> values;
    for (auto target : targets) values.push_back(ValueAsMetadata::get(module->getFunction(target)));
    auto integer = [&](unsigned value) -> Metadata * {
      return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), value));
    };
    module->getFunction(name)->setMetadata("ebpfos.binding", MDNode::get(context,
      {integer(0), integer(0), MDString::get(context, name), MDNode::get(context, values)}));
  };
  bind("bound", {"left", "bound2", "missing"});
  bind("bound2", {"right", "bound"});
  if (verifyModule(*module, &errs())) report_fatal_error("invalid binding control");
  const std::set<std::string> binding{"bound", "bound2", "left", "right", "missing"};
  for (StringRef root : {"from_binding", "binding_value", "from_binding"})
    if (names(dependencies.forFunction(*module->getFunction(root))) != binding)
      report_fatal_error("binding value lost a candidate dependency or recursive binding");
  if (ebpfos::bindingComplete(*ebpfos::binding(*module->getFunction("bound"))) ||
      !module->getFunction("missing")->isDeclaration())
    report_fatal_error("dependency expansion fabricated binding closure or a body");
  outs() << "initializer cycles, aliases, function values, declarations, retention/debug exclusions: pass\n";
  outs() << "binding values, unselected targets, binding cycles, unresolved entries and declarations: pass\n";
}

int main(int argc, char **argv) {
  if (argc == 1) { controls(); return 0; }
  if (argc != 3) return 2;
  LLVMContext context;
  SMDiagnostic diagnostic;
  auto module = getLazyIRFileModule(argv[1], diagnostic, context);
  if (!module) { diagnostic.print(argv[0], errs()); return 2; }
  std::ifstream roots(argv[2]);
  if (!roots) return 2;
  component_link::CodeDependencies dependencies;
  DenseMap<Function *, unsigned> ids;
  unsigned nextId = 0;
  for (auto &function : *module)
    if (!function.isDeclaration() && !function.isIntrinsic()) ids[&function] = nextId++;
  std::string rootName, missing;
  while (roots >> rootName >> missing) {
    auto *root = module->getFunction(rootName);
    if (!root || root->isDeclaration()) return 2;
    ExitOnError exit("selected body: "); exit(root->materialize());
    std::set<std::string> direct;
    for (auto &instruction : instructions(*root))
      if (auto *call = dyn_cast<CallBase>(&instruction))
        if (auto *target = dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases()))
          if (!target->isIntrinsic()) direct.insert(target->getName().str());
    auto all = names(dependencies.forFunction(*root));
    json::Array added;
    for (auto &target : all) if (!direct.count(target)) added.push_back(target);
    outs() << formatv("{0}\n", json::Value(json::Object{
      {"id", ids.lookup(root)}, {"function", rootName}, {"reported_import", missing},
      {"old_has_import", direct.count(missing) != 0},
      {"new_has_import", all.count(missing) != 0},
      {"added_dependencies", std::move(added)}}));
  }
  return roots.eof() ? 0 : 2;
}
