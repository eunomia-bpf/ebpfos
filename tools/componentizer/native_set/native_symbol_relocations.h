// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "typed_kernel_globals.h"
#include "../idioms/constant_copy_bytes.h"

namespace ebpfos::native_set {
// A missing typed view is not a compilation failure. Use the upstream
// const-void ksym form: it relocates an address without claiming a memory
// extent, pointee type or lifetime. The normal verifier decides whether its
// uses verify; the trusted path and final linker can still consume the body.
// Linux owns its original allocated objects. Address-insignificant immutable
// literal pools instead belong to their source version, using the same policy
// as the component packager's native-import path.
inline llvm::json::Array importNativeSymbolRelocations(llvm::Module &module,
    const char *imagePath, bool preserveConstantPools = false) {
  using namespace llvm;
  auto uses=kernelStorageUses(module);
  const auto &allocations=sharedStaticDataIdentities(imagePath);
  SourceStaticVariables statics(imagePath,allocations);
  DIBuilder debug(module,true);
  auto *file=debug.createFile("native-symbol-relocations","/");
  DICompileUnit *unit=nullptr;
  SmallPtrSet<DIGlobalVariableExpression *,16> removed;
  json::Array rows;
  auto privateStorage=[preserveConstantPools](GlobalVariable &global) {
    return global.getSection()==".maps" || global.getSection()=="license" ||
        global.getName().starts_with("llvm.") ||
        (preserveConstantPools && ebpfos::permitsConstantPoolCopy(global)) ||
        global.getMetadata("ebpfos.version.storage") ||
        ebpfos::isProgramStorage(global) || ebpfos::isBPFFieldRelocation(global) ||
        ebpfos::isSideStorage(global);
  };
  auto declaration=[&](GlobalVariable &global) {
    SmallVector<DIGlobalVariableExpression *,2> source;
    ebpfos::sourceGlobalDebug(global,source);
    if(!source.empty()) {
      SmallVector<Metadata *,2> saved(source.begin(),source.end());
      global.setMetadata("ebpfos.source.global.debug",MDNode::get(module.getContext(),saved));
      for(auto *old:source)removed.insert(old);
    }
    global.eraseMetadata(LLVMContext::MD_dbg);
    describeNativeSymbolAddress(global,debug,unit,file,NativeSymbolRelocationProducer);
    auto linkage=global.hasExternalWeakLinkage()?GlobalValue::ExternalWeakLinkage:
        GlobalValue::ExternalLinkage;
    global.setInitializer(nullptr);global.setLinkage(linkage);
    global.setSection(".ksyms");global.setDSOLocal(false);
    global.setVisibility(GlobalValue::DefaultVisibility);
    global.setComdat(nullptr);global.setUnnamedAddr(GlobalValue::UnnamedAddr::None);
    rows.push_back(json::Object{{"symbol",global.getName().str()},
        {"status","native symbol relocation"}});
  };
  // Generated side fields can precede their original owner in LLVM's list.
  // Bind the native owners first; then the existing role validator can
  // distinguish private side fields from ordinary Linux allocations.
  SmallVector<GlobalVariable *,16> pending;
  for(GlobalVariable &global:module.globals())
    if(!global.getMetadata("ebpfos.side.storage"))pending.push_back(&global);
  for(GlobalVariable &global:module.globals())
    if(global.getMetadata("ebpfos.side.storage"))pending.push_back(&global);
  auto sourceSpellings=statics.bindNames(module,[&](GlobalVariable &global) {
    return global.getSection()!=".ksyms" && !privateStorage(global) &&
        (uses.live.contains(&global) || uses.opaque);
  });
  for(GlobalVariable *candidate:pending) {
    GlobalVariable &global=*candidate;
    if(global.getSection()==".ksyms" || privateStorage(global))continue;
    if(!uses.live.contains(&global) && !uses.opaque)continue;
    // A version can introduce a file-local allocation absent from the
    // frozen Native image. Its real source initializer is program data,
    // rather than a relocation to a kernel object that does not exist.
    // Source-name recovery above has already rebound existing allocations.
    SmallVector<DIGlobalVariableExpression *,2> definitions;
    ebpfos::sourceGlobalDebug(global,definitions);
    bool sourceLocal=global.hasLocalLinkage() || llvm::any_of(definitions,[](auto *description) {
      auto *variable=description->getVariable();
      return variable->isLocalToUnit() && variable->isDefinition();
    });
    // Unit extraction gives file-local definitions weak_odr linkage so they
    // can be composed again. Their retained C declaration still owns the cell.
    if(sourceLocal && global.hasInitializer() &&
        allocations.absent(global.getName())) {
      global.setMetadata("ebpfos.version.storage",MDNode::get(module.getContext(),{}));
      rows.push_back(json::Object{{"symbol",global.getName().str()},
          {"status","version-local source allocation"}});
      continue;
    }
    auto spelling=sourceSpellings.find(&global);
    std::string original=spelling==sourceSpellings.end()?global.getName().str():spelling->second;
    declaration(global);
    if(global.getName()!=original)rows.back().getAsObject()->insert({"source_symbol",original});
  }
  // LLVM aliases must name definitions. A native data alias is another
  // original symbol reference, rather than an alias to an external BPF VAR.
  for(GlobalAlias &alias:make_early_inc_range(module.aliases())) {
    auto *target=dyn_cast_or_null<GlobalVariable>(alias.getAliaseeObject());
    if(!target || privateStorage(*target) ||
        (target->getSection()!=".ksyms" && !target->isDeclaration() &&
         !uses.live.contains(target) && !uses.opaque))continue;
    bool live=uses.live.contains(&alias) || uses.opaque;
    auto *global=new GlobalVariable(module,alias.getValueType(),false,
        GlobalValue::ExternalLinkage,nullptr,"",nullptr,GlobalValue::NotThreadLocal,
        alias.getAddressSpace());
    global->takeName(&alias);alias.replaceAllUsesWith(global);alias.eraseFromParent();
    if(live)declaration(*global);
  }
  for(GlobalVariable &global:module.globals())ebpfos::bindSideStorage(global);
  for(Function &function:module)ebpfos::bindSideWrites(function);
  debug.finalize();
  if(!removed.empty())if(auto *units=module.getNamedMetadata("llvm.dbg.cu"))
    for(auto *node:units->operands()) {
      auto *old=cast<DICompileUnit>(node);SmallVector<Metadata *,16> retained;
      for(auto *description:old->getGlobalVariables())
        if(!removed.contains(description))retained.push_back(description);
      old->replaceGlobalVariables(MDTuple::get(module.getContext(),retained));
    }
  return rows;
}

// Type descriptions are optional input to storage binding. An unavailable
// graph cannot turn a valid LLVM reference into a native-only function.
// Keep ELF/DWARF symbol recovery even when that image has no usable BTF.
template<class StorageMatches>
inline llvm::json::Array importKernelStorage(llvm::Module &module,const char *imagePath,
    StorageMatches storageMatches) {
  llvm::json::Array rows;
  bool typed=false;
  std::string unavailable="native image not supplied";
  if(imagePath && *imagePath) {
    ebpfos::ImageTypes types(imagePath,module.getDataLayout(),/*required=*/false);
    if(types.valid()) {
      typed=true;
      rows=importTypedKernelGlobals(module,types,imagePath,
          [&](llvm::Type *value,unsigned id){return storageMatches(types,value,id);});
    } else unavailable=types.image.error;
  }
  if(!typed)rows.push_back(llvm::json::Object{
      {"status","native type information unavailable"},{"reason",unavailable}});
  for(auto &row:importNativeSymbolRelocations(module,imagePath,/*preserveConstantPools=*/true))
    rows.push_back(std::move(row));
  return rows;
}
} // namespace ebpfos::native_set
