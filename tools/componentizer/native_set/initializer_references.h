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
#include "../idioms/image_nonnull_assembly.h"
#include "../idioms/source_initializer_witnesses.h"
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
     !linkedAddressabilityDiscarded(image))return 0;
  llvm::SmallPtrSet<llvm::GlobalVariable *,16> markers;
  for(auto &global:module.globals())if(retentionOnlyAddressability(global)) {
    auto *function=llvm::cast<llvm::Function>(global.getInitializer()->stripPointerCasts());
    if(sources.count(function->getName().str()))markers.insert(&global);
  }
  if(markers.empty())return 0;
  // Unrelated module assembly is not a runtime use of discarded retention.
  // MC sees references in instructions, emitted values, aliases and symbol
  // directives. Failed expansion/parsing stays open. Raw numeric code bytes
  // cannot name this unallocated, private object; ELF discard and complete
  // IR uses above remain required, independently of code target analysis.
  image_nonnull_assembly_detail::ReferenceDecoder decoder;
  auto inspect=[&](llvm::StringRef text,unsigned dialect) {
    auto references=decoder.decode(text,dialect,true);
    if(references.failed || references.opaqueExpression)return false;
    for(auto *marker:llvm::SmallVector<llvm::GlobalVariable *,16>(markers.begin(),markers.end()))
      if(references.names.count(marker->getName().str()))markers.erase(marker);
    return true;
  };
  if(!inspect(module.getModuleInlineAsm(),0))return 0;
  std::set<std::pair<std::string,unsigned>> inspected;
  for(auto &owner:module)for(auto &instruction:llvm::instructions(owner)) {
    auto *call=llvm::dyn_cast<llvm::CallBase>(&instruction);
    auto *assembly=call ? llvm::dyn_cast<llvm::InlineAsm>(call->getCalledOperand()) : nullptr;
    if(!assembly || assembly->getAsmString().empty())continue;
    std::string text;
    if(!asm_lifter::directionAssembly(*call,*assembly,text))return 0;
    unsigned dialect=assembly->getDialect()==llvm::InlineAsm::AD_ATT ? 0 : 1;
    if(inspected.emplace(text,dialect).second && !inspect(text,dialect))return 0;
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
// A non-emitting source initializer may still have constant users from other
// non-emitting witnesses. Follow their complete use graph, including cycles;
// any executable use, alias, retention request or emitted owner stays live.
inline bool nonEmittingInitializerWitness(llvm::GlobalVariable &root) {
  using namespace llvm;
  SmallVector<User *,16> pending{&root};SmallPtrSet<User *,32> seen;
  while(!pending.empty()) {
    auto *user=pending.pop_back_val();if(!seen.insert(user).second)continue;
    if(auto *global=dyn_cast<GlobalVariable>(user)) {
      if(!global->hasAvailableExternallyLinkage() ||
         !initializerWitnessEligible(*global) || !initializerWitnessInfo(*global))return false;
    } else if(isa<GlobalValue>(user) || !isa<Constant>(user))return false;
    pending.append(user->user_begin(),user->user_end());
  }
  return true;
}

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
      // Witness-only dependency graphs emit no data relocations. A live
      // user anywhere in that graph retains the original obligation.
      if(nonEmittingInitializerWitness(*global))continue;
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
