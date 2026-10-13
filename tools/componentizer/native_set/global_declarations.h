// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "read_globals.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/DebugInfo.h"

namespace ebpfos::native_set {
// Clang omits extern VAR debug records. Reuse a complete, retained source
// record only when its name and physical LLVM storage match the unique
// persistent image VAR, and either its full source graph matches or every
// use is a fixed scalar read with its complete enclosing layout checked. This emits metadata, not an import,
// allocation, constness, non-null promise, pointer trust or writer authority.
// Run before source-unit extraction loses otherwise unreferenced DI types.
template<class StorageMatches>
unsigned materializeGlobalDeclarations(llvm::Module &module,
    ebpfos::ImageTypes &types, StorageMatches storageMatches) {
  using namespace llvm;
  DebugInfoFinder finder;finder.processModule(module);
  if(!finder.compile_unit_count())return 0;
  auto allocated=persistentGlobalVariables(types);
  DIBuilder debug(module,true);unsigned count=0;
  for(GlobalVariable &global:module.globals()) {
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    ebpfos::sourceGlobalDebug(global,descriptions);
    if(!global.isDeclaration() || global.use_empty() || !descriptions.empty() ||
        !global.hasExternalLinkage() || global.getAddressSpace() || global.isThreadLocal() ||
        global.getSection()==".ksyms" || global.getSection().contains("percpu"))continue;
    auto *storage=dyn_cast<StructType>(global.getValueType());
    if(!storage || !storage->hasName())continue;
    auto name=storage->getName();unsigned tag;
    if(name.consume_front("struct."))tag=dwarf::DW_TAG_structure_type;
    else if(name.consume_front("union."))tag=dwarf::DW_TAG_union_type;
    else continue;
    auto ids=types.image.find(BTF_KIND_VAR,global.getName());
    if(ids.size()!=1)continue;
    auto *variable=types.image.type(ids[0]);
    if(!allocated.count(variable) || btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED ||
        types.declarationTags.count(ids[0]) ||
        !storageMatches(storage,variable->type))continue;
    SmallVector<GlobalScalarRead,8> reads;
    bool scalarOnly=globalScalarReadUses(global,reads);
    DICompositeType *selected=nullptr;bool compatible=true;
    for(DIType *candidate:finder.types()) {
      auto *record=dyn_cast<DICompositeType>(candidate);
      if(!record || record->getTag()!=tag || record->getName()!=name || record->isForwardDecl())continue;
      // Every complete source declaration must describe the same checked
      // interface; choosing the first matching spelling is insufficient.
      if(!record->getAnnotations().empty() ||
         (!types.describes(variable->type,record) &&
          !(scalarOnly && scalarReadDescription(types,variable->type,record,reads)))) {
        compatible=false;break;
      }
      selected=record;
    }
    if(!compatible || !selected)continue;
    auto *description=debug.createGlobalVariableExpression(
        *finder.compile_units().begin(),global.getName(),global.getName(),
        selected->getFile(),selected->getLine(),selected,false,false,
        debug.createExpression(),nullptr,nullptr,global.getAlign().valueOrOne().value()*8);
    global.addDebugInfo(description);++count;
  }
  debug.finalize();return count;
}
} // namespace ebpfos::native_set
