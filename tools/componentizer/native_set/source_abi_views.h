// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "source_boundary_calls.h"
#include "../btf_image.h"
#include <llvm/ADT/SmallVector.h>
#include <llvm/IR/Module.h>
#include <tuple>

namespace ebpfos::native_set {
// A saved compiler selection can describe IPO's scalar projection rather than
// a fresh C call. An explicit full registry may also retain the original ABI.
// Select that original only on a physical mismatch, with identical effects and
// no additional declaration contracts to translate. NativeSet and the ordinary
// verifier subsequently check every actual argument against the chosen entry.
template<class Match>
unsigned sourceABIViews(llvm::Module &module,List &selected,const List &registry,
                        BTF &image,Match match) {
  auto plain=[&](const List &list,const std::string &name) {
    for(const auto &row:list.contracts)if(row.arguments[0]==name)return false;
    auto ids=image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return false;
    auto tags=image.storageDeclTags.find(ids[0]);
    if(tags!=image.storageDeclTags.end())for(const auto &tag:tags->second)
      if(std::get<2>(tag)!="bpf_kfunc")return false;
    return true;
  };
  auto flags=[](llvm::StringRef text) {
    std::set<std::string> result;llvm::SmallVector<llvm::StringRef,8> words;
    text.split(words,'|');
    for(auto word:words)if(word.trim()!="0")result.insert(word.trim().str());
    return result;
  };
  unsigned changed=0;
  for(auto &[name,target]:selected.sources) {
    if(name==target)continue;
    auto *source=module.getFunction(name);if(!source || !source->isDeclaration())continue;
    llvm::StringRef originalName(name);originalName.consume_back(sourceBoundarySuffix);
    std::string candidateName=originalName.str();
    auto old=image.find(BTF_KIND_FUNC,target),original=image.find(BTF_KIND_FUNC,candidateName);
    // A complete source-register export keeps the original instructions but
    // restores IPO-erased argument slots. Its deterministic name alone grants
    // nothing: registration, flags, prototype and ordinary call checks remain.
    auto *before=old.size()==1?image.type(image.type(old[0])->type):nullptr;
    if(before && btf_is_func_proto(before) && match(*source,before))continue;
    if(original.size()!=1 || !match(*source,image.type(image.type(original[0])->type)) ||
       !registry.entries.count(candidateName)) {
      candidateName="__ebpfos_native_source_abi_"+originalName.str();
      original=image.find(BTF_KIND_FUNC,candidateName);
    }
    if(old.size()!=1 || original.size()!=1)continue;
    auto *after=image.type(image.type(original[0])->type);
    if(!before || !after || !btf_is_func_proto(before) || !btf_is_func_proto(after) ||
       match(*source,before) || !match(*source,after))continue;
    auto chosen=selected.entries.find(target);
    auto registered=registry.entries.find(target),candidate=registry.entries.find(candidateName);
    if(chosen==selected.entries.end() || registered==registry.entries.end() ||
       candidate==registry.entries.end() || chosen->second.macro!="NATIVE_FUNCTION" ||
       registered->second.macro!="NATIVE_FUNCTION" || candidate->second.macro!="NATIVE_FUNCTION" ||
       registered->second.arguments[0]!=originalName ||
       candidate->second.arguments[0]!=candidateName ||
       chosen->second.arguments!=registered->second.arguments ||
       flags(chosen->second.arguments.back())!=flags(candidate->second.arguments.back()) ||
       !plain(selected,target) || !plain(registry,target) || !plain(registry,candidateName))continue;
    if(auto existing=selected.entries.find(candidateName);existing!=selected.entries.end() &&
       existing->second.arguments!=candidate->second.arguments)continue;
    llvm::errs()<<"native source ABI view "<<name<<": "<<target<<" -> "<<candidateName<<'\n';
    selected.entries.emplace(candidateName,candidate->second);target=candidateName;++changed;
  }
  return changed;
}
} // namespace ebpfos::native_set
