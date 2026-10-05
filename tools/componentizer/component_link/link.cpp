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
#include "llvm/Support/CommandLine.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/IPO/GlobalDCE.h"
#include "llvm/Transforms/IPO/StripSymbols.h"
#include "llvm/Passes/PassBuilder.h"
#include "scopes.h"
#include <fstream>
#include <map>
#include <set>
#include <vector>
using namespace llvm;
static cl::opt<std::string> Input("input", cl::Required);
static cl::opt<std::string> Members("members", cl::Required);
static cl::opt<std::string> Output("out", cl::Required);
static cl::opt<std::string> Graph("graph", cl::Required);
static cl::list<std::string> Entries("entry", cl::ZeroOrMore);
static cl::opt<bool> Scalar("scalar-diagnostic", cl::init(false));
static cl::opt<bool> ScalarEntries("scalar-entries", cl::init(false));
static cl::opt<std::string> Layout("layout", cl::init(""));
static cl::opt<std::string> StubImports("stub-imports", cl::init(""));
static cl::opt<std::string> StaticMembers("static-members", cl::init(""));
static cl::opt<bool> EntryDebug("entry-debug", cl::init(false));
static cl::opt<std::string> Inventory("inventory", cl::init(""));
static cl::opt<std::string> NativeAddresses("native-addresses", cl::init(""));
static cl::opt<std::string> NativeBtf("native-btf-functions", cl::init(""));
static cl::opt<std::string> ComponentImports("component-imports", cl::init(""));
static cl::opt<std::string> ScopeJoins("scope-joins", cl::init(""));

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

int main(int argc, char **argv) {
  cl::ParseCommandLineOptions(argc, argv);
  LLVMContext context;
  SMDiagnostic error;
  auto source = parseIRFile(Input, error, context);
  if (!source) { error.print(argv[0], errs()); return 1; }
  std::ifstream list(Members);
  if (!list) { errs() << "cannot read members\n"; return 1; }
  std::set<std::string> names;
  std::string name;
  while (list >> name) names.insert(name);
  if (names.empty()) { errs() << "empty component\n"; return 1; }
  if (!Inventory.empty()) {
    std::error_code ec;
    raw_fd_ostream inventory(Inventory, ec);
    if (ec) { errs() << ec.message() << '\n'; return 1; }
    inventory << "function\tscalar_diagnostic\tcallees\tasm_sites\texternal_linkage\taddress_taken\toutside_callers\tinside_callers\n";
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
      inventory << '\n';
    }
    return 0;
  }
  if ((Scalar || ScalarEntries) && (!Entries.empty() || (Scalar && ScalarEntries))) {
    errs() << "choose existing entries, a scalar selector, or scalar entries\n"; return 1;
  }
  std::set<std::string> entries(Entries.begin(), Entries.end());
  names.insert(entries.begin(), entries.end());
  std::set<std::string> statics;
  if (!StaticMembers.empty()) {
    std::ifstream policy(StaticMembers);
    if (!policy) { errs() << "cannot read static members\n"; return 1; }
    while (policy >> name) {
      if (!names.count(name) || entries.count(name)) {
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
        // Dispatch acquires an epoch lease and can reach a replacement. It
        // must not inherit the original native body's purity assumptions.
        for (auto kind : {Attribute::Memory, Attribute::NoSync,
                          Attribute::NoFree, Attribute::Speculatable})
          call->removeFnAttr(kind);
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
    for (Function &function : *module)
      for (auto kind : {Attribute::Memory, Attribute::NoSync,
                        Attribute::NoFree, Attribute::Speculatable})
        function.removeFnAttr(kind);
  }
  for (const std::string &symbol : stubs) {
    Function *function = module->getFunction(symbol);
    if (!function || function->isVarArg() ||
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
    std::ifstream addresses(NativeAddresses), btf(NativeBtf);
    if (!addresses || !btf) { errs() << "native binding files missing\n"; return 1; }
    std::set<std::string> typed;
    while (btf >> name) typed.insert(name);
    std::string hex;
    while (addresses >> name >> hex) {
      Function *function = module->getFunction(name);
      if (!function || !function->isDeclaration() || !typed.count(name)) continue;
      auto *original = source->getFunction(name);
      for (User *user : make_early_inc_range(function->users())) {
        auto *call = dyn_cast<CallInst>(user);
        if (!call || call->getCalledOperand() != function) continue;
        auto *record = MDNode::get(context, {MDString::get(context, name),
              original->getSubprogram() ? original->getSubprogram()->getType() : nullptr});
        call->setMetadata("ebpfos.indirect.targets", MDNode::get(context, {
              MDString::get(context, "direct-native"), record}));
        call->setCalledOperand(ConstantExpr::getIntToPtr(
              ConstantInt::get(Type::getInt64Ty(context), std::stoull(hex, nullptr, 16)),
              function->getType()));
      }
    }
  }
  module->setModuleInlineAsm(""); // Native registration asm has no function owner.
  if (!ScopeJoins.empty()) {
    component_scopes::Analysis scopes(*module);
    std::error_code ec;
    raw_fd_ostream report(ScopeJoins, ec);
    if (ec) { errs() << ec.message() << '\n'; return 1; }
    report << "entry\tscope\topen_function\topen_site\tclose_function\tclose_site\n";
    unsigned joins = 0;
    for (const std::string &entry : entries) {
      auto effect = scopes.function(module->getFunction(entry));
      if (!effect || !effect->balanced()) continue;
      for (const auto &pair : effect->pairs) { report << entry << '\t' << pair << '\n'; ++joins; }
    }
    for (Function &function : *module) {
      if (function.isDeclaration() || entries.count(function.getName().str())) continue;
      auto effect = scopes.function(&function);
      if (effect && !effect->balanced()) statics.insert(function.getName().str());
    }
    errs() << "LK_SCOPE_JOINS instances=" << joins << " analysis=explicit-kfunc-placement-only\n";
  }
  for (StringRef used : {"llvm.used", "llvm.compiler.used"})
    if (auto *global = module->getGlobalVariable(used, true)) global->eraseFromParent();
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
    if (function.isDeclaration()) continue;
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
      auto *updated = DISubprogram::getDistinct(context, old->getScope(), old->getName(),
        function.getName(), old->getFile(), old->getLine(), old->getType(), old->getScopeLine(),
        old->getContainingType(), old->getVirtualIndex(), old->getThisAdjustment(),
        old->getFlags(), local ? old->getSPFlags() | DISubprogram::SPFlagLocalToUnit
                              : old->getSPFlags() & ~DISubprogram::SPFlagLocalToUnit,
        old->getUnit(), old->getTemplateParams(), old->getDeclaration());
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
          << (!callee ? "indirect_or_machine" : callee->isDeclaration()
                ? "import_boundary" : stubs.count(callee->getName().str())
                ? "compiled_import_stub" : "compiled_direct") << '\n';
      }
  if (!Layout.empty()) {
    raw_fd_ostream layout(Layout, ec);
    if (ec) { errs() << ec.message() << '\n'; return 1; }
    std::map<std::string, std::set<std::string>> users;
    for (const std::string &root : entries) {
      std::set<std::string> visited;
      auto walk = [&](auto &&self, Function *function) -> void {
        if (!function || function->isDeclaration() ||
            !visited.insert(function->getName().str()).second) return;
        users[function->getName().str()].insert(root);
        for (Instruction &instruction : instructions(function))
          if (auto *call = dyn_cast<CallBase>(&instruction))
            self(self, dyn_cast<Function>(call->getCalledOperand()->stripPointerCasts()));
      };
      walk(walk, module->getFunction(root));
    }
    layout << "function\tentry_programs\tentry_users\tpolicy\n";
    for (const auto &[member, roots] : users) {
      layout << member << '\t' << roots.size() << '\t';
      bool first = true;
      for (const std::string &root : roots) {
        if (!first) layout << ',';
        layout << root; first = false;
      }
      layout << '\t' << (statics.count(member) ? "static" : "global") << '\n';
    }
  }
  raw_fd_ostream output(Output, ec);
  if (ec) { errs() << ec.message() << '\n'; return 1; }
  WriteBitcodeToFile(*module, output);
}
