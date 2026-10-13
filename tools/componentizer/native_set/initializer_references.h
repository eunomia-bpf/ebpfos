// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Function.h"
#include "llvm/IR/GlobalVariable.h"
#include "llvm/IR/Module.h"
#include "llvm/Object/ELFObjectFile.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <set>

namespace ebpfos::native_set {
// Linux's __ADDRESSABLE emits retention storage in this linker-discarded
// section. A missing symbol alone proves nothing about allocation: inspect
// the linked executable's sections, then retain every source runtime use.
inline bool linkedAddressabilityDiscarded(const llvm::object::ObjectFile &image) {
  auto *elf=llvm::dyn_cast<llvm::object::ELFObjectFileBase>(&image);
  if(!elf || (elf->getEType()!=llvm::ELF::ET_EXEC &&
              elf->getEType()!=llvm::ELF::ET_DYN))return false;
  for(auto section:image.sections()) {
    auto name=section.getName();
    if(!name) {llvm::consumeError(name.takeError());return false;}
    if(*name==".discard.addressable" && section.getSize())return false;
  }
  return true;
}

inline bool retentionOnlyAddressability(llvm::GlobalVariable &global) {
  if(!global.hasLocalLinkage() || !global.hasInitializer() ||
     global.isThreadLocal() || global.isExternallyInitialized() ||
     global.getAddressSpace() || !global.getValueType()->isPointerTy() ||
     global.getValueType()->getPointerAddressSpace() ||
     global.getSection()!=".discard.addressable" ||
     !llvm::isa<llvm::Function>(global.getInitializer()->stripPointerCasts()))return false;
  llvm::SmallVector<llvm::User *,16> pending(global.users());
  llvm::SmallPtrSet<llvm::User *,32> seen;
  while(!pending.empty()) {
    auto *user=pending.pop_back_val();if(!seen.insert(user).second)continue;
    if(auto *owner=llvm::dyn_cast<llvm::GlobalVariable>(user)) {
      if(owner->getName()=="llvm.used" || owner->getName()=="llvm.compiler.used")continue;
      return false;
    }
    if(llvm::isa<llvm::GlobalValue>(user))return false;
    if(!llvm::isa<llvm::Constant>(user))return false;
    pending.append(user->user_begin(),user->user_end());
  }
  return true;
}

inline unsigned discardNativeAddressability(llvm::Module &module,
    const llvm::object::ObjectFile &image,const std::set<std::string> &sources) {
  // Lazy bodies can conceal a load, store or escape of the marker. This pass
  // never materializes a whole source module merely to remove retention.
  if(llvm::any_of(module,[](auto &f){return f.isMaterializable();}) ||
     !module.getModuleInlineAsm().empty() || !linkedAddressabilityDiscarded(image))return 0;
  llvm::SmallPtrSet<llvm::GlobalVariable *,16> markers;
  for(auto &global:module.globals())if(retentionOnlyAddressability(global)) {
    auto *function=llvm::cast<llvm::Function>(global.getInitializer()->stripPointerCasts());
    if(sources.count(function->getName().str()))markers.insert(&global);
  }
  if(markers.empty())return 0;
  llvm::removeFromUsedLists(module,[&](llvm::Constant *value) {
    return markers.contains(llvm::dyn_cast<llvm::GlobalVariable>(value->stripPointerCasts()));
  });
  for(auto *marker:markers) {
    marker->removeDeadConstantUsers();
    assert(marker->use_empty() && "addressability retained a runtime use");
    marker->eraseFromParent();
  }
  return markers.size();
}

inline unsigned discardNativeAddressability(llvm::Module &module,
    const char *path,const std::set<std::string> &sources) {
  if(!path || !*path)return 0;
  auto image=llvm::object::ObjectFile::createObjectFile(path);
  if(!image) {llvm::consumeError(image.takeError());return 0;}
  return discardNativeAddressability(module,*image->getBinary(),sources);
}

// A ksym declaration describes code references, not a materialized value in
// global data. LLVM can omit its FUNC BTF when only a data initializer uses it;
// libbpf also skips the resulting .rel.data. Preserve that initialization
// obligation instead of importing a symbol whose stored value becomes zero.
inline llvm::GlobalVariable *nativeDataInitializer(llvm::Function &source) {
  llvm::SmallVector<llvm::User *, 16> pending(source.users());
  llvm::SmallPtrSet<llvm::User *, 32> seen;
  while (!pending.empty()) {
    auto *user = pending.pop_back_val();
    if (!seen.insert(user).second)
      continue;
    if (auto *global = llvm::dyn_cast<llvm::GlobalVariable>(user)) {
      // Compiler retention has no runtime stored-value obligation.
      if (global->getName() == "llvm.used" ||
          global->getName() == "llvm.compiler.used")
        continue;
      return global;
    }
    // Follow nested aggregate/cast/alias constants. Instructions consume
    // values at runtime and are handled by the ordinary import/call checks.
    if (llvm::isa<llvm::Constant>(user))
      pending.append(user->user_begin(), user->user_end());
  }
  return nullptr;
}
} // namespace ebpfos::native_set
