// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../idioms/source_initializer_witnesses.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/Operator.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Support/JSON.h"

namespace ebpfos::native_set {
// A linker label denotes an address, not a C allocation. Its source uses must
// end in comparisons: no load, store, escaping address or pointer recovery is
// licensed by the typeless ksym interface. The ordinary verifier sees a scalar.
inline bool comparedSymbolAddress(llvm::GlobalVariable &global) {
  using namespace llvm;
  SmallVector<Value *,16> pending{&global};SmallPtrSet<Value *,32> seen;
  bool compared=false;
  while(!pending.empty()) {
    Value *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(User *user:value->users()) {
      if(isa<ICmpInst>(user)) {compared=true;continue;}
      if(auto *op=dyn_cast<Operator>(user)) {
        unsigned opcode=op->getOpcode();
        if(opcode==Instruction::ICmp) {compared=true;continue;}
        if(opcode==Instruction::GetElementPtr || opcode==Instruction::PtrToInt ||
            opcode==Instruction::BitCast ||
            (op->getType()->isIntegerTy() && Instruction::isBinaryOp(opcode)) ||
            (op->getType()->isIntegerTy() && (opcode==Instruction::Trunc ||
             opcode==Instruction::ZExt || opcode==Instruction::SExt))) {
          pending.push_back(op);continue;
        }
      }
      if(isa<PHINode>(user) || isa<SelectInst>(user)) {pending.push_back(user);continue;}
      if(isa<DbgInfoIntrinsic>(user))continue;
      return false;
    }
  }
  return compared;
}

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
        native.getSize() || *area==elf->section_end())continue;
    auto address=symbol.getAddress();
    if(!address) {consumeError(address.takeError());return rows;}
    auto flags=object::ELFSectionRef(**area).getFlags();
    uint64_t start=(**area).getAddress(),bytes=(**area).getSize();
    entry.second=(flags&ELF::SHF_ALLOC) && !(flags&ELF::SHF_TLS) &&
        *address>=start && *address-start<=bytes;
  }
  DIBuilder debug(module,true);auto *fileInfo=debug.createFile("kernel-symbol-addresses","/");
  DICompileUnit *unit=nullptr;SmallPtrSet<DIGlobalVariableExpression *,16> removed;
  for(GlobalVariable &global:make_early_inc_range(module.globals())) {
    auto *array=dyn_cast<ArrayType>(global.getValueType());
    auto found=symbols.find(global.getName().str());
    if(!array || array->getNumElements() || !array->getElementType()->isIntegerTy(8) ||
        !global.isDeclaration() || !global.hasExternalLinkage() || global.isThreadLocal() ||
        global.getAddressSpace() || global.isExternallyInitialized() ||
        global.getSection()==".ksyms" || found==symbols.end() ||
        found->second.first!=1 || !found->second.second ||
        !types.find(BTF_KIND_VAR,global.getName()).empty() || !comparedSymbolAddress(global))continue;
    SmallVector<DIGlobalVariableExpression *,2> source;ebpfos::sourceGlobalDebug(global,source);
    if(any_of(source,[](auto *description) {
      return description->getExpression()->getNumElements() ||
          !description->getVariable()->getAnnotations().empty();
    }))continue;
    if(!unit)unit=debug.createCompileUnit(dwarf::DW_LANG_C11,fileInfo,
        "live kernel address comparison",true,"",0);
    // This is the upstream const-void ksym representation. libbpf resolves
    // the live address through kallsyms, including relocation; no native
    // numeric address or fabricated allocated VAR is embedded in the program.
    auto *description=debug.createGlobalVariableExpression(unit,global.getName(),
        global.getName(),fileInfo,0,debug.createQualifiedType(dwarf::DW_TAG_const_type,nullptr),
        false,false,debug.createExpression());
    auto *replacement=new GlobalVariable(module,global.getValueType(),true,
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
