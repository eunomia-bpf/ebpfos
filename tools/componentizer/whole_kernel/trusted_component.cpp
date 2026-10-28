// SPDX-License-Identifier: GPL-2.0-only
// Cut a discovered component from native source IR. Calls leaving the group
// keep their original ABI and bind to the native entry, not a per-call adapter.
#include "../native_set/native_entry_convention.h"
#include "../debug_linkage.h"
#include "../native_import_names.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <set>
using namespace llvm;

static int extractComponent(Module *source, const json::Object *component, StringRef outputPath) {
  std::set<std::string> members, entries;
  for (auto key : {"members", "entry_points"}) {
    auto *names = component->getArray(key);if (!names) return 2;
    for (auto &name : *names) {
      auto text = name.getAsString();if (!text || text->empty()) return 2;
      (StringRef(key)=="members" ? members : entries).insert(text->str());
    }
  }
  if (members.empty() || entries.empty()) return 2;
  auto &context=source->getContext();
  for (auto &name : members) {
    auto *function = source->getFunction(name);
    if (!function || function->isDeclaration()) {
      errs()<<"missing source member: "<<name<<'\n';return 1;
    }
  }
  for (auto &name : entries) if (!members.count(name)) return 2;
  ValueToValueMapTy map;
  auto module = CloneModule(*source, map, [&](const GlobalValue *value) {
    if (isa<Function>(value)) return members.count(value->getName().str()) != 0;
    // Unnamed constants have program-local value semantics. All named Linux
    // storage remains a declaration for the existing native-storage binder.
    auto *global = dyn_cast<GlobalVariable>(value);
    return global && global->isConstant() && global->hasLocalLinkage() &&
        global->hasGlobalUnnamedAddr();
  });
  // These roots describe the original image's boot/assembly inventory. They
  // are not registrations or assembly definitions in a component object.
  for (auto name : {"llvm.used", "llvm.compiler.used"})
    if (auto *global = module->getNamedGlobal(name)) global->eraseFromParent();
  module->setModuleInlineAsm("");
  // Drop unrelated declarations/initializers cloned for debug inventories.
  bool changed;
  do {
    changed = false;
    for (auto it=module->global_begin(); it!=module->global_end();) {
      auto &global=*it++;global.removeDeadConstantUsers();
      if (global.use_empty()) {global.eraseFromParent();changed=true;}
    }
    for (auto it=module->begin(); it!=module->end();) {
      auto &function=*it++;function.removeDeadConstantUsers();
      if (function.isDeclaration() && function.use_empty()) {
        function.eraseFromParent();changed=true;
      }
    }
  } while (changed);
  DIBuilder debug(*module, true);
  for (auto &function : *module) {
    if (!function.isDeclaration()) {
      function.setLinkage(GlobalValue::ExternalLinkage);
      function.setVisibility(GlobalValue::DefaultVisibility);
      function.setComdat(nullptr);
      function.removeFnAttr(Attribute::AlwaysInline);
      function.addFnAttr(Attribute::NoInline);
      ebpfos::normalizeDebugLinkage(function);
      continue;
    }
    if (function.isIntrinsic()) continue;
    auto *original=source->getFunction(function.getName());
    auto *scope=original ? original->getSubprogram() : nullptr;
    // A specialized physical prototype must not be advertised as its old C
    // prototype. Leave that function native until its ABI lowering is ready.
    if (!original || original->getCallingConv()!=CallingConv::C || !scope ||
        !ebpfos::native_set::NativeEntryConvention::sourceSignature(*original)) {
      errs()<<"native import needs its original C register ABI: "<<function.getName()<<'\n';return 1;
    }
    auto *declaration=debug.createFunction(scope->getScope(),function.getName(),
        function.getName(),scope->getFile(),scope->getLine(),scope->getType(),
        scope->getScopeLine(),DINode::FlagPrototyped,DISubprogram::SPFlagZero);
    function.setSubprogram(declaration);
    for (auto &argument : function.args()) {
      auto *type=cast<DIType>(scope->getType()->getTypeArray()[argument.getArgNo()+1]);
      debug.createParameterVariable(declaration,"arg"+Twine(argument.getArgNo()).str(),
          argument.getArgNo()+1,scope->getFile(),scope->getLine(),type,true);
    }
    function.setSection(".ksyms");function.setDSOLocal(false);
    function.setVisibility(GlobalValue::DefaultVisibility);
    function.setLinkage(GlobalValue::ExternalLinkage);
  }
  // CloneModule's cut declarations do not retain a definition's variable DI.
  // Keep the original storage type for the existing BTF storage binder.
  for (auto &global : module->globals()) if (global.isDeclaration()) {
    if (auto *original=source->getGlobalVariable(global.getName(),true)) {
      SmallVector<DIGlobalVariableExpression *,2> descriptions, existing;
      original->getDebugInfo(descriptions);
      global.getDebugInfo(existing);
      if (existing.empty()) for (auto *description:descriptions) global.addDebugInfo(description);
    }
    global.setLinkage(GlobalValue::ExternalLinkage);global.setDSOLocal(false);
  }
  debug.finalize();
  // A literal ___ in a native symbol is not a BTF type flavor. Use the
  // shared import spelling so libbpf retains the entire actual symbol.
  for (auto &function:*module) if (function.isDeclaration() && function.getSection()==".ksyms") {
    auto name=ebpfos::nativeImportName(*module,function.getName(),function.getFunctionType());
    if (!name) {errs()<<"unavailable native import spelling: "<<function.getName()<<'\n';return 1;}
    if (*name!=function.getName()) ebpfos::renameNativeImport(function,*name);
  }
  if (verifyModule(*module,&errs())) return 1;
  std::error_code error;raw_fd_ostream output(outputPath,error);if (error) return 2;
  WriteBitcodeToFile(*module,output);return 0;
}

int main(int argc, char **argv) {
  bool batch=argc==5 && StringRef(argv[1])=="--catalog";
  if (!batch && argc!=4) {
    errs()<<"trusted-component [--catalog] SOURCE_IR COMPONENT_JSON OUTPUT\n";return 2;
  }
  unsigned first=batch?2:1;
  LLVMContext context;SMDiagnostic diagnostic;
  auto source=parseIRFile(argv[first],diagnostic,context);
  if (!source) {diagnostic.print(argv[0],errs());return 2;}
  // Do this before cloning, once per source image. Cloning the unrelated
  // whole-image debug inventories for each group dominates component cuts.
  // Signatures, instruction locations and attached variable types remain.
  if (auto *units=source->getNamedMetadata("llvm.dbg.cu"))
    for (auto *node:units->operands()) if (auto *unit=dyn_cast<DICompileUnit>(node)) {
      unit->replaceEnumTypes(nullptr);unit->replaceRetainedTypes(nullptr);
      unit->replaceGlobalVariables(nullptr);unit->replaceImportedEntities(nullptr);
      unit->replaceMacros(nullptr);
    }
  auto bytes=MemoryBuffer::getFile(argv[first+1]);if (!bytes) return 2;
  auto value=json::parse((*bytes)->getBuffer());
  auto *document=value?value->getAsObject():nullptr;if (!document) return 2;
  if (!batch) return extractComponent(source.get(),document,argv[first+2]);
  auto *components=document->getArray("components");if (!components) return 2;
  json::Array statuses;unsigned ordinal=0;
  for (auto &item:*components) {
    auto *component=item.getAsObject();if (!component) return 2;
    unsigned index=ordinal++;
    if (!component->getBoolean("replaceable").value_or(false)) continue;
    std::string directory=(Twine(argv[first+2])+"/component-"+Twine(index)).str();
    if (sys::fs::create_directories(directory)) return 2;
    errs()<<"COMPONENT "<<index<<' '<<component->getString("id").value_or("")<<'\n';
    int result=extractComponent(source.get(),component,directory+"/source.bc");
    statuses.push_back(json::Object{{"index",index},{"returncode",result}});
  }
  std::error_code error;
  raw_fd_ostream output((Twine(argv[first+2])+"/source-status.json").str(),error);
  if (error) return 2;
  output<<json::Value(std::move(statuses))<<'\n';return 0;
}
