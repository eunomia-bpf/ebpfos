// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "compiler_imports.h"
#include "../native_import_names.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/GlobalIFunc.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/StringExtras.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/JSON.h"

namespace ebpfos::native_set {
inline constexpr llvm::StringLiteral NativeSymbolRelocationProducer="native symbol relocation";
// The const-void ksym form denotes address bits without any memory extent or
// callable contract. All native address producers share this description.
inline void describeNativeSymbolAddress(llvm::GlobalVariable &global,
    llvm::DIBuilder &debug, llvm::DICompileUnit *&unit, llvm::DIFile *file,
    llvm::StringRef producer, llvm::StringRef target = {}) {
  using namespace llvm;
  if (!global.getParent()->getModuleFlag("Debug Info Version"))
    global.getParent()->addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  if (!unit) unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,producer,true,"",0);
  SmallVector<Metadata *,1> annotations;
  if (!target.empty()) annotations.push_back(MDTuple::get(global.getContext(), {
      MDString::get(global.getContext(),"btf_decl_tag"),
      MDString::get(global.getContext(),("ksym:name:"+target).str())}));
  global.addDebugInfo(debug.createGlobalVariableExpression(unit,global.getName(),
      global.getName(),file,0,debug.createQualifiedType(dwarf::DW_TAG_const_type,nullptr),
      false,false,debug.createExpression(),nullptr,nullptr,0,
      debug.getOrCreateArray(annotations)));
}

inline std::string nativeFunctionAddressName(llvm::StringRef target) {
  return "__ebpfos_native_address_"+llvm::toHex(target);
}

// Retained providers can predate identity-derived relocation names. Normalize
// their scalar externs before LLVM links external symbols by spelling; local
// ordinal names from different modules do not identify the same native entry.
inline void normalizeNativeFunctionAddressNames(llvm::Module &module) {
  using namespace llvm;
  for (GlobalVariable &global:module.globals()) {
    if (!global.isDeclaration() || global.getSection()!=".ksyms" ||
        !global.getName().starts_with("__ebpfos_native_address")) continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    ebpfos::sourceGlobalDebug(global,descriptions);
    std::optional<StringRef> target;
    for (auto *description:descriptions)
      if (auto name=ebpfos::nativeImportAnnotation(description->getVariable()->getRawAnnotations()))
        target=name;
    if (!target) continue;
    std::string name=nativeFunctionAddressName(*target);
    if (global.getName()==name) continue;
    global.setName(name);
    // Keep BTF VAR linkage with the actual ELF spelling, retaining the
    // original target annotation, type, scope and declaration properties.
    for (auto *description:descriptions) {
      auto *old=description->getVariable();
      auto *revised=DIGlobalVariable::getDistinct(module.getContext(),old->getScope(),
          global.getName(),global.getName(),old->getFile(),old->getLine(),old->getType(),
          old->isLocalToUnit(),old->isDefinition(),old->getStaticDataMemberDeclaration(),
          old->getTemplateParams(),old->getAlignInBits(),old->getAnnotations());
      description->replaceOperandWith(0,revised);
    }
  }
}

// NativeSet-bound or exact image/source-matched declarations retain callable
// identity. Explicit integer addresses and functions without that binding use scalar
// symbol relocations. An original entry keeps its native symbol even when its
// translated definition is present; compiler-private definitions retain local
// BPF function references. Direct calls keep their existing operands.
inline void importNativeFunctionAddresses(llvm::Module &module,
    llvm::ArrayRef<llvm::Function *> nativeDefinitions = {}) {
  using namespace llvm;
  DIBuilder debug(module,true);auto *file=debug.createFile("native-function-addresses","/");
  DICompileUnit *unit=nullptr;
  std::unique_ptr<ImageTypes> addressTypes;
  if (const char *path=std::getenv("EBPFOS_TYPE_BTF"))
    addressTypes=std::make_unique<ImageTypes>(path,module.getDataLayout());
  SmallVector<Function *,16> functions;
  for (Function &function:module) functions.push_back(&function);
  for (Function *item:functions) {
    Function &function=*item;
    bool nativeDefinition=llvm::is_contained(nativeDefinitions,&function);
    if (function.isIntrinsic() || (!function.isDeclaration() &&
        !nativeDefinition)) continue;
    SmallVector<GlobalValue *,4> spellings{&function};
    for (GlobalAlias &alias:module.aliases())
      if (alias.getAliaseeObject()==&function) spellings.push_back(&alias);
    auto *binding=function.getMetadata("ebpfos.native.entry");
    auto [nativeId,prototype]=binding && binding->getNumOperands()==4 ?
      ebpfos::nativeEntryIds(*binding):ebpfos::NativeEntryIds{};
    bool callable=nativeId && prototype && !nativeId->isZero() && !prototype->isZero();
    auto integerAddress=[](Use &use) {
      return isa<PtrToIntInst>(use.getUser()) ||
        (isa<ConstantExpr>(use.getUser()) &&
         cast<ConstantExpr>(use.getUser())->getOpcode()==Instruction::PtrToInt);
    };
    auto isAddress=[](Use &use) {
      // Aliasees, resolvers and block owners are structural function
      // operands. Address uses of aliases still name the native entry.
      if (isa<GlobalAlias,GlobalIFunc,BlockAddress>(use.getUser())) return false;
      auto *call=dyn_cast<CallBase>(use.getUser());
      return !call || !call->isCallee(&use);
    };
    if (!binding && addressTypes && any_of(spellings,[&](GlobalValue *spelling) {
          return any_of(spelling->uses(),[&](Use &use) {return isAddress(use) && !integerAddress(use);});
        })) {
      if (auto *record=compilerImportBinding(function,*addressTypes)) {
        function.setMetadata("ebpfos.native.entry",record);
        module.getOrInsertNamedMetadata("ebpfos.native.entries")->addOperand(record);
        binding=record;callable=true;
      }
    }
    if (callable && any_of(spellings,[&](GlobalValue *spelling) {
          return any_of(spelling->uses(),[&](Use &use) {return isAddress(use) && !integerAddress(use);});
        })) {
      // A NativeSet binding retains the actual function/prototype identity.
      // Keep its pointer uses as function relocations: the kernel resolves the
      // resident FUNC and supplies the callable type, never a data extent or
      // provider effect. Explicit integer-address uses keep the scalar view.
      Function *code=&function;
      if (nativeDefinition) {
        StringRef target=ebpfos::nativeImportTarget(function);
        std::string name=ebpfos::nativeImportName(module,target,function.getFunctionType());
        code=Function::Create(function.getFunctionType(),GlobalValue::ExternalLinkage,name,module);
        code->copyAttributesFrom(&function);code->setLinkage(GlobalValue::ExternalLinkage);
        code->setSection(".ksyms");code->setDSOLocal(false);code->setVisibility(GlobalValue::DefaultVisibility);
        code->setMetadata("ebpfos.native.entry",binding);
        if (auto *scope=function.getSubprogram()) {
          auto *declaration=debug.createFunction(scope->getScope(),name,name,scope->getFile(),
            scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getFlags() & ~DINode::FlagAllCallsDescribed,
            DISubprogram::SPFlagZero,scope->getTemplateParams(),scope->getDeclaration(),
            scope->getThrownTypes(),scope->getAnnotations());
          ebpfos::DebugLinkageScopes scopes(scope,declaration);
          SmallVector<Metadata *,8> parameters;
          for (DINode *node:scope->getRetainedNodes())
            if (auto *parameter=dyn_cast<DILocalVariable>(node);
                parameter && parameter->getArg() && parameter->getScope()==scope)
              parameters.push_back(scopes.map(parameter));
          declaration->replaceRetainedNodes(debug.getOrCreateArray(parameters));
          code->setSubprogram(declaration);
        }
        ebpfos::renameNativeImport(*code,name,target);
      }
      for (GlobalValue *spelling:spellings)
        if (spelling!=code) spelling->replaceUsesWithIf(code,[&](Use &use) {
          return isAddress(use) && !integerAddress(use);
        });
    }
    auto scalarAddress=[&](Use &use) {
      return isAddress(use) && (!callable || integerAddress(use));
    };
    if (!any_of(spellings,[&](GlobalValue *spelling) {
          return any_of(spelling->uses(),scalarAddress);
        })) continue;
    StringRef target=nativeDefinition?function.getName():ebpfos::nativeImportTarget(function);
    // Independently packaged providers share LLVM's external symbol namespace.
    // Preserve the actual address identity when those providers are composed.
    // Hex spelling is injective and cannot overlap LLVM's numeric suffixes.
    std::string name=nativeFunctionAddressName(target);
    auto *global=new GlobalVariable(module,Type::getInt8Ty(module.getContext()),false,
        function.hasExternalWeakLinkage() ? GlobalValue::ExternalWeakLinkage :
        GlobalValue::ExternalLinkage,nullptr,name);
    global->setSection(".ksyms");global->setAlignment(Align(1));
    describeNativeSymbolAddress(*global,debug,unit,file,"native function address",
        target);
    // LLVM constants are uniqued: rebuild their users through Value's API
    // rather than mutating cached operand Uses and corrupting the constant
    // table (including nested expressions shared with debug metadata).
    for (GlobalValue *spelling:spellings)
      spelling->replaceUsesWithIf(global,scalarAddress);
  }
  debug.finalize();
}

// A linker label denotes its live native address, not a C allocation.
// The upstream const-void ksym representation gives the verifier a scalar;
// it grants no memory extent, pointer permission or callable prototype.
// Keep source operations and let ordinary load-time checks decide their use.
inline llvm::json::Array importKernelSymbolAddresses(llvm::Module &module,
    const ebpfos::BTF &types,const char *imagePath,bool opaqueAssembly) {
  using namespace llvm;
  json::Array rows;
  if(opaqueAssembly || module.getDataLayout().getPointerSizeInBits()!=64)return rows;
  // Only a zero-length external array declaration can bind below; read the
  // image's symbols only for a module that has one.
  if(none_of(module.globals(),[](GlobalVariable &global) {
    auto *array=dyn_cast<ArrayType>(global.getValueType());
    return array && !array->getNumElements() && global.isDeclaration() &&
        global.hasExternalLinkage() && !global.isThreadLocal() && !global.getAddressSpace() &&
        !global.isExternallyInitialized() && global.getSection()!=".ksyms";
  }))return rows;
  auto file=object::ObjectFile::createObjectFile(imagePath);
  if(!file) {consumeError(file.takeError());return rows;}
  auto *elf=dyn_cast<object::ELFObjectFileBase>(file->getBinary());
  if(!elf || (elf->getEType()!=ELF::ET_EXEC && elf->getEType()!=ELF::ET_DYN))return rows;
  std::map<std::string,std::pair<unsigned,bool>> symbols;
  for(auto symbol:elf->symbols()) {
    auto name=symbol.getName();auto area=symbol.getSection();
    if(!name || !area) {
      if(!name)consumeError(name.takeError());if(!area)consumeError(area.takeError());
      return rows;
    }
    auto &entry=symbols[name->str()];++entry.first;
    object::ELFSymbolRef native(symbol);
    if(native.getELFType()!=ELF::STT_NOTYPE || native.getBinding()!=ELF::STB_GLOBAL ||
        native.getSize())continue;
    auto flags=symbol.getFlags();
    if(!flags) {consumeError(flags.takeError());return rows;}
    if(*flags&object::SymbolRef::SF_Undefined)continue;
    // Linker boundary values can be rounded beyond their owning section,
    // or absolute. They still name only scalar address bits, not storage.
    if(*flags&object::SymbolRef::SF_Absolute) {entry.second=true;continue;}
    if(*area==elf->section_end())continue;
    auto areaFlags=object::ELFSectionRef(**area).getFlags();
    entry.second=(areaFlags&ELF::SHF_ALLOC) && !(areaFlags&ELF::SHF_TLS);
  }
  DIBuilder debug(module,true);auto *fileInfo=debug.createFile("kernel-symbol-addresses","/");
  DICompileUnit *unit=nullptr;SmallPtrSet<DIGlobalVariableExpression *,16> removed;
  for(GlobalVariable &global:make_early_inc_range(module.globals())) {
    auto *array=dyn_cast<ArrayType>(global.getValueType());
    auto found=symbols.find(global.getName().str());
    if(!array || array->getNumElements() ||
        !global.isDeclaration() || !global.hasExternalLinkage() || global.isThreadLocal() ||
        global.getAddressSpace() || global.isExternallyInitialized() ||
        global.getSection()==".ksyms" || found==symbols.end() ||
        found->second.first!=1 || !found->second.second ||
        !types.find(BTF_KIND_VAR,global.getName()).empty())continue;
    SmallVector<DIGlobalVariableExpression *,2> source;ebpfos::sourceGlobalDebug(global,source);
    if(any_of(source,[](auto *description) {
      return description->getExpression()->getNumElements() ||
          !description->getVariable()->getAnnotations().empty();
    }))continue;

    // This is the upstream const-void ksym representation. libbpf resolves
    // the live address through kallsyms, including relocation; no native
    // numeric address or fabricated allocated VAR is embedded in the program.
    auto *replacement=new GlobalVariable(module,global.getValueType(),global.isConstant(),
        GlobalValue::ExternalLinkage,nullptr,"");
    replacement->setSection(".ksyms");replacement->setAlignment(Align(1));
    replacement->takeName(&global);
    describeNativeSymbolAddress(*replacement,debug,unit,fileInfo,"live kernel symbol address");
    for(auto *old:source)removed.insert(old);
    global.replaceAllUsesWith(replacement);global.eraseFromParent();
    rows.push_back(json::Object{{"symbol",replacement->getName().str()},
        {"status","live kernel symbol address"}});
  }
  debug.finalize();
  if(!removed.empty())if(auto *units=module.getNamedMetadata("llvm.dbg.cu"))
    for(auto *node:units->operands()) {
      auto *old=cast<DICompileUnit>(node);SmallVector<Metadata *,16> retained;
      for(auto *item:old->getGlobalVariables())if(!removed.contains(item))retained.push_back(item);
      old->replaceGlobalVariables(MDTuple::get(module.getContext(),retained));
    }
  return rows;
}
} // namespace ebpfos::native_set
