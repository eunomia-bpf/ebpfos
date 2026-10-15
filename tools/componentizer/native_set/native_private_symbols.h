// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include "../debug_linkage.h"
#include "../plan/asm_module_symbols.h"
#include "llvm/Support/MD5.h"
#include "llvm/Support/JSON.h"
#include <optional>

namespace ebpfos::native_set {
// Pahole groups dotted LLVM-private copies by their common symbol prefix and
// refuses different addresses. Give each actual Function value a unique C
// identifier. This is no cross-module identity match or callable permission.
inline llvm::json::Array nativePrivateSymbols(llvm::Module &module,const List &list) {
  using namespace llvm;
  std::optional<asm_lifter::ModuleSymbols> assembly;
  json::Array rows;
  for(auto &function:module) {
    auto *scope=function.getSubprogram();auto old=function.getName().str();
    if(function.isDeclaration() || !function.hasLocalLinkage() || !scope ||
       !StringRef(old).contains('.') || old.front()=='\1' || list.entries.count(old) ||
       (scope->getLinkageName().empty()?scope->getName():scope->getLinkageName())==old)continue;
    if(!assembly)assembly=asm_lifter::readModuleSymbols(module.getModuleInlineAsm());
    json::Object row{{"original",old},{"source",scope->getName()}};
    if(assembly->parseFailed || assembly->diagnostics || assembly->bindings.count(old) || assembly->references.count(old)) {
      row["status"]="refused assembly binding";rows.push_back(std::move(row));continue;
    }
    MD5 digest;MD5::MD5Result hash;digest.update(old);digest.final(hash);
    SmallString<32> hex;MD5::stringifyResult(hash,hex);
    std::string name="__ebpfos_native_private_"+hex.str().str();
    if(module.getNamedValue(name))report_fatal_error("native private symbol collision");
    auto *revised=MDNode::replaceWithDistinct(scope->clone());
    revised->replaceOperandWith(2,MDString::get(module.getContext(),name));
    revised->replaceLinkageName(MDString::get(module.getContext(),name));
    function.setName(name);ebpfos::rebaseDebugSubprogram(function,revised);
    row["native"]=name;row["status"]="renamed";rows.push_back(std::move(row));
  }
  return rows;
}
} // namespace ebpfos::native_set
