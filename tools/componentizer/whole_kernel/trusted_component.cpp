// SPDX-License-Identifier: GPL-2.0-only
// Cut a discovered component from native source IR. Calls leaving the group
// keep their original ABI and bind to the native entry, not a per-call adapter.
#include "../native_set/native_entry_convention.h"
#include "../debug_linkage.h"
#include "../native_import_names.h"
#include "private_parameter_abi.h"
#include "local_recursion.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <set>
using namespace llvm;

class TrustedReferences : public ValueMaterializer {
  Module &module;
public:
  SmallVector<std::pair<GlobalVariable *, GlobalVariable *>,16> globals;
  explicit TrustedReferences(Module &module) : module(module) {}
  Value *materialize(Value *value) override {
    if (auto *function=dyn_cast<Function>(value)) {
      auto *copy=Function::Create(function->getFunctionType(),GlobalValue::ExternalLinkage,
          function->getAddressSpace(),function->getName(),&module);
      copy->copyAttributesFrom(function);copy->setLinkage(GlobalValue::ExternalLinkage);
      copy->setComdat(nullptr);copy->setSection("");return copy;
    }
    if (auto *global=dyn_cast<GlobalVariable>(value)) {
      auto *copy=new GlobalVariable(module,global->getValueType(),global->isConstant(),
          GlobalValue::ExternalLinkage,nullptr,global->getName(),nullptr,
          global->getThreadLocalMode(),global->getAddressSpace());
      copy->copyAttributesFrom(global);copy->setComdat(nullptr);
      copy->setLinkage(GlobalValue::ExternalLinkage);
      globals.emplace_back(global,copy);return copy;
    }
    if (auto *alias=dyn_cast<GlobalAlias>(value)) {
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
  std::set<std::string> members, entries;
  for (auto key : {"members", "entry_points"}) {
    auto *names = component->getArray(key);if (!names) return 2;
    for (auto &name : *names) {
      auto text = name.getAsString();if (!text || text->empty()) return 2;
      (StringRef(key)=="members" ? members : entries).insert(text->str());
    }
  }
  if (members.empty() || entries.empty()) return 2;
  if(wk::hasLocalRecursion(*source,members)) {
    errs()<<"recursive local calls require a native component\n";return 1;
  }
  auto &context=source->getContext();
  for (auto &name : members) {
    auto *function = source->getFunction(name);
    if (!function || function->isDeclaration()) {
      errs()<<"missing source member: "<<name<<'\n';return 1;
    }
  }
  for (auto &name : entries) if (!members.count(name)) return 2;
  for (auto &name:entries) {
    auto *function=source->getFunction(name);auto *scope=function->getSubprogram();
    auto *signature=scope?scope->getType():nullptr;
    bool compatible=signature && !function->isVarArg() &&
        signature->getTypeArray().size()==function->arg_size()+1;
    if (compatible) {
      auto types=signature->getTypeArray();
      compatible=ebpfos::native_set::NativeEntryConvention::sourceRegister(
          function->getReturnType(),dyn_cast_or_null<DIType>(types[0]));
      for (auto &argument:function->args())
        compatible &= ebpfos::native_set::NativeEntryConvention::sourceRegister(
            argument.getType(),dyn_cast_or_null<DIType>(types[argument.getArgNo()+1]));
    }
    if (!compatible) {
      errs()<<"native entry needs physical ABI lowering: "<<name<<'\n';return 1;
    }
  }
  auto module=std::make_unique<Module>(source->getModuleIdentifier(),context);
  module->setSourceFileName(source->getSourceFileName());
  module->setTargetTriple(source->getTargetTriple());module->setDataLayout(source->getDataLayout());
  if (auto *flags=source->getModuleFlagsMetadata())
    for (auto *node:flags->operands()) module->getOrInsertNamedMetadata("llvm.module.flags")->addOperand(node);
  ValueToValueMapTy map;TrustedReferences references(*module);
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
  for (size_t index=0;index<references.globals.size();++index) {
    auto [original,copy]=references.globals[index];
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
    global.setLinkage(GlobalValue::ExternalLinkage);
    global.setVisibility(GlobalValue::DefaultVisibility);global.setDSOLocal(false);
  }
  debug.finalize();
  for(auto &function:*module)if(!function.isDeclaration() && !entries.count(function.getName().str())) {
    if(wk::hasPrunedRegisterParameters(function) && !wk::describePrunedPrivateParameters(function)) {
      errs()<<"private source parameters do not describe the compiled ABI: "<<function.getName()<<'\n';
      return 1;
    }
  }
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
  std::unique_ptr<LLVMContext> context;
  std::unique_ptr<Module> source;
  auto reload=[&]() {
    source.reset();context=std::make_unique<LLVMContext>();
    SMDiagnostic diagnostic;
    source=parseIRFile(argv[first],diagnostic,*context);
    if (!source) {diagnostic.print(argv[0],errs());return false;}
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
    if (!component->getBoolean("replaceable").value_or(false)) continue;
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
