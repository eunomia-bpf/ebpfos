// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include <cctype>
#include <map>
#include <set>
namespace ebpfos::native_set {
// A synchronization annotation is still a contract after projecting formals.
// Preserve its exact text only when all referenced source parameters retain
// their names and types. Unknown annotations have no projection rule.
inline bool stableFunctionAnnotations(llvm::Function &body,
    const std::map<unsigned,unsigned> &retained,
    const std::set<unsigned> &changed = {}) {
  using namespace llvm;
  auto *scope=body.getSubprogram();
  if(!scope || scope->getAnnotations().empty())return true;
  if(!scope->getType())return false;
  auto types=scope->getType()->getTypeArray();
  std::map<unsigned,std::string> names;
  std::map<std::string,unsigned> indices;
  auto letter=[](unsigned char c){return (c>='A' && c<='Z') || (c>='a' && c<='z') || c=='_';};
  for(auto &instruction:instructions(body))if(auto *value=dyn_cast<DbgValueInst>(&instruction)) {
    auto *variable=value->getVariable();
    if(variable->getScope()!=scope || !variable->getArg())continue;
    unsigned index=variable->getArg()-1;
    if(index+1>=types.size() || variable->getType()!=types[index+1] || variable->getName().empty())return false;
    auto name=variable->getName();
    if(!letter(name.front()))return false;
    for(unsigned char c:name)if(!letter(c) && !(c>='0' && c<='9'))return false;
    auto [entry,inserted]=names.emplace(index,variable->getName().str());
    if(!inserted && entry->second!=variable->getName())return false;
    auto [prior,unique]=indices.emplace(variable->getName().str(),index);
    if(!unique && prior->second!=index)return false;
  }
  if(names.size()+1!=types.size())return false;
  auto *annotations=dyn_cast_or_null<MDNode>(scope->getRawAnnotations());
  if(!annotations)return false;
  for(const auto &annotation:annotations->operands()) {
    auto *node=dyn_cast_or_null<MDNode>(annotation.get());
    if(!node || node->getNumOperands()!=2)return false;
    auto *kind=dyn_cast_or_null<MDString>(node->getOperand(0));
    auto *value=dyn_cast_or_null<MDString>(node->getOperand(1));
    if(!kind || kind->getString()!="btf_decl_tag" || !value)return false;
    StringRef tag=value->getString();
    if(!tag.consume_front("context_acquire:") && !tag.consume_front("context_release:") &&
        !tag.consume_front("context_try_acquire:") && !tag.consume_front("context_require:") &&
        !tag.consume_front("context_require_shared:") && !tag.consume_front("context_exclude:"))return false;
    // Escaped or non-ASCII identifiers need a different lexer; do not mistake
    // an unsupported spelling for a global instead of an erased formal.
    for(unsigned char c:tag)if(c>=128 || c=='\\')return false;
    // Lex identifiers in the unchanged source expression. Cast/type/global
    // names need no remapping; every occurrence of a formal must stay live.
    for(size_t at=0;at<tag.size();) {
      unsigned char c=tag[at];
      if(!std::isalpha(c) && c!='_'){++at;continue;}
      size_t begin=at++;
      while(at<tag.size() && (std::isalnum(static_cast<unsigned char>(tag[at])) || tag[at]=='_'))++at;
      auto found=indices.find(tag.slice(begin,at).str());
      if(found!=indices.end() && (!retained.count(found->second) || changed.count(found->second)))return false;
    }
  }
  return true;
}
}
