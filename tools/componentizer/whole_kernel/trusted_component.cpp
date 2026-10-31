// SPDX-License-Identifier: GPL-2.0-only
// Cut a discovered component from native source IR. Calls leaving the group
// keep their original ABI and bind to the native entry, not a per-call adapter.
#include "../native_set/native_entry_convention.h"
#include "../debug_linkage.h"
#include "../native_sections.h"
#include "../native_import_names.h"
#include "../native_set/kernel_symbol_addresses.h"
#include "../component_link/parameter_debug.h"
#include "../component_link/value_debug.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/InitLLVM.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <set>
using namespace llvm;

class TrustedReferences : public ValueMaterializer {
  Module &module;
  ValueToValueMapTy &map;
  const std::set<std::string> &members;
public:
  SmallVector<std::pair<GlobalVariable *, GlobalVariable *>,16> globals;
  SmallVector<std::pair<Function *, Function *>,16> functions;
  TrustedReferences(Module &module, ValueToValueMapTy &map, const std::set<std::string> &members)
      : module(module), map(map), members(members) {}
  Value *materialize(Value *value) override {
    if (auto *function=dyn_cast<Function>(value)) {
      auto *copy=Function::Create(function->getFunctionType(),GlobalValue::ExternalLinkage,
          function->getAddressSpace(),function->getName(),&module);
      copy->copyAttributesFrom(function);copy->setLinkage(function->hasExternalWeakLinkage() ?
          GlobalValue::ExternalWeakLinkage : GlobalValue::ExternalLinkage);
      copy->setComdat(nullptr);copy->setSection("");
      functions.emplace_back(function,copy);return copy;
    }
    if (auto *global=dyn_cast<GlobalVariable>(value)) {
      auto *copy=new GlobalVariable(module,global->getValueType(),global->isConstant(),
          GlobalValue::ExternalLinkage,nullptr,global->getName(),nullptr,
          global->getThreadLocalMode(),global->getAddressSpace());
      copy->copyAttributesFrom(global);copy->setComdat(nullptr);
      copy->setLinkage(global->hasExternalWeakLinkage() ?
          GlobalValue::ExternalWeakLinkage : GlobalValue::ExternalLinkage);
      globals.emplace_back(global,copy);return copy;
    }
    if (auto *alias=dyn_cast<GlobalAlias>(value)) {
      // A non-interposable alias of a private member denotes that private
      // body, including when its address is stored for later callbacks.
      // Other aliases retain their original Native binding and ABI.
      Value *target=alias;
      while (auto *next=dyn_cast<GlobalAlias>(target->stripPointerCasts())) {
        if (next->isInterposable()) break;
        target=next->getAliasee();
      }
      if (auto *function=dyn_cast<Function>(target->stripPointerCasts()))
        if (members.count(function->getName().str()))
          if (auto found=map.find(function);found!=map.end())
            return ConstantExpr::getPointerCast(cast<Constant>(found->second),alias->getType());
      if (auto *type=dyn_cast<FunctionType>(alias->getValueType()))
        return Function::Create(type,GlobalValue::ExternalLinkage,
            alias->getAddressSpace(),alias->getName(),&module);
      return new GlobalVariable(module,alias->getValueType(),false,
          GlobalValue::ExternalLinkage,nullptr,alias->getName(),nullptr,
          GlobalVariable::NotThreadLocal,alias->getAddressSpace());
    }
    return nullptr;
  }
};

static int extractComponent(Module *source, const json::Object *component, StringRef outputPath) {
  ebpfos::rememberNativeSections(*source);
  std::set<std::string> members, entries;
  for (auto key : {"members", "entry_points"}) {
    auto *names = component->getArray(key);if (!names) return 2;
    for (auto &name : *names) {
      auto text = name.getAsString();if (!text || text->empty()) return 2;
      (StringRef(key)=="members" ? members : entries).insert(text->str());
    }
  }
  if (members.empty()) return 2;
  auto &context=source->getContext();
  for (auto &name : members) {
    auto *function = source->getFunction(name);
    if (!function || function->isDeclaration()) {
      errs()<<"missing source member: "<<name<<'\n';return 1;
    }
  }
  for (auto &name : entries) if (!members.count(name)) return 2;
  auto module=std::make_unique<Module>(source->getModuleIdentifier(),context);
  module->setSourceFileName(source->getSourceFileName());
  module->setTargetTriple(source->getTargetTriple());module->setDataLayout(source->getDataLayout());
  if (auto *flags=source->getModuleFlagsMetadata())
    for (auto *node:flags->operands()) module->getOrInsertNamedMetadata("llvm.module.flags")->addOperand(node);
  ValueToValueMapTy map;TrustedReferences references(*module,map,members);
  // Materialize only operands reached from these bodies. Cloning the full
  // image and deleting its unrelated declarations repeats whole-image work
  // for every small component, even after debug inventories are stripped.
  for (auto &name:members) {
    auto *original=source->getFunction(name);
    auto *copy=cast<Function>(references.materialize(original));map[original]=copy;
    auto argument=copy->arg_begin();
    for (auto &value:original->args()) {argument->setName(value.getName());map[&value]=&*argument++;}
  }
  for (auto &name:members) {
    auto *original=source->getFunction(name);SmallVector<ReturnInst *,8> returns;
    CloneFunctionInto(cast<Function>(map[original]),original,map,
        CloneFunctionChangeType::DifferentModule,returns,"",nullptr,nullptr,&references);
  }
  size_t functionIndex=0,globalIndex=0;
  while (functionIndex<references.functions.size() || globalIndex<references.globals.size()) {
    if (functionIndex<references.functions.size()) {
      auto [original,copy]=references.functions[functionIndex++];
      if (!copy->isDeclaration()) continue;
      SmallVector<std::pair<unsigned,MDNode *>,8> metadata;
      original->getAllMetadata(metadata);
      // Constant-formal and other source facts can contain symbol operands.
      // Remap them like instruction operands; a source-module value in the
      // clone's metadata can pass IR verification and crash BitcodeWriter.
      for (auto [kind,node]:metadata) if (kind!=LLVMContext::MD_dbg)
        copy->setMetadata(kind,MapMetadata(node,map,RF_None,nullptr,&references));
      continue;
    }
    auto [original,copy]=references.globals[globalIndex++];
    // Only source constants with insignificant addresses can be local
    // values. Named Linux storage is left for the existing native binder.
    if (original->hasInitializer() && original->isConstant() &&
        original->hasLocalLinkage() && original->hasGlobalUnnamedAddr()) {
      copy->setLinkage(original->getLinkage());
      copy->setInitializer(cast<Constant>(MapValue(original->getInitializer(),map,RF_None,nullptr,&references)));
    }
    SmallVector<std::pair<unsigned,MDNode *>,4> metadata;original->getAllMetadata(metadata);
    for (auto [kind,node]:metadata) copy->addMetadata(kind,*MapMetadata(node,map,RF_None,nullptr,&references));
  }
  DIBuilder debug(*module, true);
  for (auto &function : *module) {
    if (!function.isDeclaration()) {
      function.setLinkage(GlobalValue::ExternalLinkage);
      function.setVisibility(GlobalValue::DefaultVisibility);
      function.setComdat(nullptr);
      // A private always-inline body carries its caller's constant context.
      // Preserve that Source requirement; the packager keeps its inlined
      // instructions in every holder and need not emit an unused entry.
      if (!function.hasFnAttribute(Attribute::AlwaysInline) || entries.count(function.getName().str())) {
        function.removeFnAttr(Attribute::AlwaysInline);
        function.addFnAttr(Attribute::NoInline);
      }
      ebpfos::normalizeDebugLinkage(function);
      continue;
    }
    if (function.isIntrinsic()) continue;
    auto *original=source->getFunction(function.getName());
    auto *scope=original ? original->getSubprogram() : nullptr;
    // Cutting a body is not an ABI conversion. Retain its actual LLVM
    // prototype, calling convention and source description, just as the
    // census does. The shared lowerings and native linker handle the ABI;
    // requiring the old six-scalar C subset here rejected supported calls.
    if (scope && scope->getType()) {
      auto pending=DISubprogram::getTemporary(context,scope->getScope(),scope->getName(),
        function.getName(),scope->getFile(),scope->getLine(),scope->getType(),
        scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
        scope->getThisAdjustment(),scope->getFlags() & ~DINode::FlagAllCallsDescribed,
        DISubprogram::SPFlagZero,nullptr,scope->getTemplateParams(),scope->getDeclaration(),
        nullptr,scope->getThrownTypes(),scope->getAnnotations(),scope->getTargetFuncName());
      auto *declaration=pending.get();
      auto types=scope->getType()->getTypeArray();
      SmallVector<Metadata *,8> parameters;
      for (auto &argument : function.args()) {
        unsigned index=argument.getArgNo()+1;
        bool described=false;
        for (DINode *node:scope->getRetainedNodes()) if (auto *variable=dyn_cast<DILocalVariable>(node))
          if (variable->getScope()==scope && variable->getArg()==index) {
            parameters.push_back(debug.createParameterVariable(declaration,variable->getName(),index,
                variable->getFile(),variable->getLine(),variable->getType(),false,
                variable->getFlags(),variable->getAnnotations()));
            described=true;
          }
        if (described) continue;
        if (index<types.size()) if (auto *type=dyn_cast_or_null<DIType>(types[index]))
          parameters.push_back(debug.createParameterVariable(declaration,"arg"+Twine(argument.getArgNo()).str(),
              index,scope->getFile(),scope->getLine(),type,false));
      }
      // DIBuilder does not retain variables for a declaration automatically.
      declaration->replaceRetainedNodes(MDTuple::get(context,parameters));
      declaration=MDNode::replaceWithUniqued(std::move(pending));
      declaration->resolveCycles();
      function.setSubprogram(declaration);
    }
    function.setSection(".ksyms");function.setDSOLocal(false);
    function.setVisibility(GlobalValue::DefaultVisibility);
    if (!function.hasExternalWeakLinkage()) function.setLinkage(GlobalValue::ExternalLinkage);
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
    if (!global.hasExternalWeakLinkage()) global.setLinkage(GlobalValue::ExternalLinkage);
    global.setVisibility(GlobalValue::DefaultVisibility);global.setDSOLocal(false);
  }
  debug.finalize();
  // A literal ___ in a native symbol is not a BTF type flavor. Use the
  // shared import spelling so libbpf retains the entire actual symbol.
  for (auto &function:*module) if (function.isDeclaration() && function.getSection()==".ksyms") {
    auto name=ebpfos::nativeImportName(*module,function.getName(),function.getFunctionType());
    if (name!=function.getName()) ebpfos::renameNativeImport(function,name);
  }
  // Native callback addresses keep their existing symbol relocations even
  // when Clang omitted declaration DI. Direct calls retain their typed imports.
  ebpfos::native_set::importNativeFunctionAddresses(*module);
  if (verifyModule(*module,&errs())) return 1;
  std::error_code error;raw_fd_ostream output(outputPath,error);if (error) return 2;
  WriteBitcodeToFile(*module,output);return 0;
}

int main(int argc, char **argv) {
  InitLLVM init(argc,argv);
  bool batch=argc==5 && StringRef(argv[1])=="--catalog";
  if (!batch && argc!=4) {
    errs()<<"trusted-component [--catalog] SOURCE_IR COMPONENT_JSON OUTPUT\n";return 2;
  }
  unsigned first=batch?2:1;
  std::unique_ptr<LLVMContext> context;
  std::unique_ptr<Module> source;
  auto reload=[&]() {
    source.reset();context=std::make_unique<LLVMContext>();
    SMDiagnostic diagnostic;
    source=parseIRFile(argv[first],diagnostic,*context);
    if (!source) {diagnostic.print(argv[0],errs());return false;}
    // Use the census's debug-only physical-parameter projection while the
    // real bodies and callers still exist. No argument or call is rewritten.
    component_link::PointerSourceDescriptions pointers(*source);
    for (auto &function:*source) if (!function.isIntrinsic()) {
      component_link::normalizeFragmentParameters(function);
      component_link::normalizePrivateParameters(function,&pointers,true);
      component_link::retainSourceParameters(function);
    }
    // Keep signatures and locations; unrelated inventories dominate cloning.
    if (auto *units=source->getNamedMetadata("llvm.dbg.cu"))
      for (auto *node:units->operands()) if (auto *unit=dyn_cast<DICompileUnit>(node)) {
        unit->replaceEnumTypes(nullptr);unit->replaceRetainedTypes(nullptr);
        unit->replaceGlobalVariables(nullptr);unit->replaceImportedEntities(nullptr);
        unit->replaceMacros(nullptr);
      }
    return true;
  };
  if (!reload()) return 2;
  auto bytes=MemoryBuffer::getFile(argv[first+1]);if (!bytes) return 2;
  auto value=json::parse((*bytes)->getBuffer());
  auto *document=value?value->getAsObject():nullptr;if (!document) return 2;
  if (!batch) return extractComponent(source.get(),document,argv[first+2]);
  auto *components=document->getArray("components");if (!components) return 2;
  json::Array statuses;unsigned ordinal=0,attempted=0;
  for (auto &item:*components) {
    auto *component=item.getAsObject();if (!component) return 2;
    unsigned index=ordinal++;
    // Destroying a clone does not release its context's uniqued metadata.
    // Refresh the source context in bounded batches rather than retaining
    // every component's debug graph for the lifetime of a whole-image cut.
    if (attempted==512) {if (!reload()) return 2;attempted=0;}
    ++attempted;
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
