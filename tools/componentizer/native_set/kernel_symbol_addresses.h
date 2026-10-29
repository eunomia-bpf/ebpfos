// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/JSON.h"

namespace ebpfos::native_set {
// A linker label denotes its live native address, not a C allocation.
// The upstream const-void ksym representation gives the verifier a scalar;
// it grants no memory extent, pointer permission or callable prototype.
// Keep source operations and let ordinary load-time checks decide their use.
inline llvm::json::Array importKernelSymbolAddresses(llvm::Module &module,
    const ebpfos::BTF &types,const char *imagePath,bool opaqueAssembly) {
  using namespace llvm;
  json::Array rows;
  if(opaqueAssembly || module.getDataLayout().getPointerSizeInBits()!=64)return rows;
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
    if(!unit)unit=debug.createCompileUnit(dwarf::DW_LANG_C11,fileInfo,
        "live kernel symbol address",true,"",0);
    // This is the upstream const-void ksym representation. libbpf resolves
    // the live address through kallsyms, including relocation; no native
    // numeric address or fabricated allocated VAR is embedded in the program.
    auto *description=debug.createGlobalVariableExpression(unit,global.getName(),
        global.getName(),fileInfo,0,debug.createQualifiedType(dwarf::DW_TAG_const_type,nullptr),
        false,false,debug.createExpression());
    auto *replacement=new GlobalVariable(module,global.getValueType(),global.isConstant(),
        GlobalValue::ExternalLinkage,nullptr,"");
    replacement->setSection(".ksyms");replacement->setAlignment(Align(1));
    replacement->addDebugInfo(description);replacement->takeName(&global);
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
