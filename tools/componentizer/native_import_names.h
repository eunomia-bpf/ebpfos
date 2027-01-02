// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "debug_linkage.h"
#include "idioms/source_initializer_witnesses.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Support/ErrorHandling.h"
#include <istream>
#include <optional>
#include <set>
#include <string>
#include <utility>

namespace ebpfos {
// Callable inventories contain one complete symbol per line. Whitespace at
// the edges is transport formatting; whitespace inside a name is retained.
inline std::set<std::string> readNameList(std::istream &input) {
  std::set<std::string> names;
  for (std::string line; std::getline(input, line);) {
    auto name=llvm::StringRef(line).trim();
    if (!name.empty()) names.insert(name.str());
  }
  return names;
}

// Read only the numeric slots of an already selected four-field record.
// Each field stays independent: this accessor adds no name, width or value
// policy and leaves record selection and error handling with its callers.
using NativeEntryIds=std::pair<llvm::ConstantInt *,llvm::ConstantInt *>;
inline NativeEntryIds nativeEntryIds(const llvm::MDNode &record) {
  return {
    llvm::mdconst::dyn_extract_or_null<llvm::ConstantInt>(record.getOperand(2).get()),
    llvm::mdconst::dyn_extract_or_null<llvm::ConstantInt>(record.getOperand(3).get())};
}

// libbpf removes the last X___Y suffix, with non-underscore X and Y.
// A native symbol can itself contain that spelling. Its import needs another
// suffix so that the entire actual symbol remains the essential name.
inline llvm::StringRef nativeEssentialName(llvm::StringRef name) {
  if(name.size()<5)return name;
  for(size_t i=name.size()-4;i--;) {
    if(name[i]!='_' && name[i+1]=='_' && name[i+2]=='_' &&
        name[i+3]=='_' && name[i+4]!='_')return name.take_front(i+1);
  }
  return name;
}
// The BPF symbol and a carried native assembly relocation share one binding.
inline std::optional<llvm::StringRef> nativeImportAnnotation(const llvm::Metadata *annotations) {
  using namespace llvm;
  if (auto *raw=dyn_cast_or_null<MDTuple>(annotations))
  for (const MDOperand &operand:raw->operands()) {
    auto *tuple=dyn_cast_or_null<MDTuple>(operand.get());
    auto *kind=tuple && tuple->getNumOperands()==2 ? dyn_cast<MDString>(tuple->getOperand(0)):nullptr;
    auto *name=kind && kind->getString()=="btf_decl_tag" ? dyn_cast<MDString>(tuple->getOperand(1)):nullptr;
    if (name && name->getString().starts_with("ksym:name:"))return name->getString().drop_front(10);
  }
  return std::nullopt;
}
// NativeSet and a prior compiler alias identify literal native symbols.
// An unmarked user declaration keeps the stock flavor convention.
inline llvm::StringRef nativeImportTarget(const llvm::Function &function) {
  using namespace llvm;
  if (auto *binding=function.getMetadata("ebpfos.native.entry");
      binding && binding->getNumOperands()==4)
    if (auto *name=dyn_cast<MDString>(binding->getOperand(1)))return name->getString();
  if (auto *scope=function.getSubprogram())
    if (auto target=nativeImportAnnotation(scope->getRawAnnotations()))return *target;
  return nativeEssentialName(function.getName());
}
inline llvm::StringRef nativeImportTarget(const llvm::GlobalValue &value) {
  using namespace llvm;
  if (auto *function=dyn_cast<Function>(&value))return nativeImportTarget(*function);
  if (auto *global=dyn_cast<GlobalVariable>(&value)) {
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    sourceGlobalDebug(*global,descriptions);
    for (auto *description:descriptions)
      if (auto target=nativeImportAnnotation(description->getVariable()->getRawAnnotations()))return *target;
  }
  return value.getName();
}
// libbpf resolves a kfunc declaration's ___ flavor to its native BTF name.
// Use that ordinary relocation mechanism when the source image also retains
// a compiled definition of the same function. Keep every original body and
// reference intact; the verifier still checks the native prototype.
inline std::string nativeImportName(llvm::Module &module,
    llvm::StringRef name, llvm::FunctionType *type) {
  auto available=[&](llvm::StringRef candidate) {
    auto *value=module.getNamedValue(candidate);
    if (!value)return true;
    auto *function=llvm::dyn_cast<llvm::Function>(value);
    return function && function->isDeclaration() &&
        function->getFunctionType()==type && function->getSection()==".ksyms";
  };
  if (nativeEssentialName(name)==name && available(name))return name.str();
  // This spelling is a compiler temporary, not a capability requirement.
  // Leave every existing definition and declaration intact and choose a free
  // flavor; the declaration tag preserves the actual native name exactly.
  std::string base=(name+"___ebpfos_compiler").str();
  for (unsigned long long ordinal=0;;++ordinal) {
    std::string flavored=base+(ordinal ? "."+std::to_string(ordinal) : "");
    if (!module.getNamedValue(flavored))return flavored;
  }
}

// Keep the BTF declaration and any parameter scopes with the ELF symbol.
inline void renameNativeImport(llvm::Function &function, llvm::StringRef name,
    llvm::StringRef actual = {}) {
  using namespace llvm;
  std::string target=(actual.empty() ? function.getName() : actual).str();
  function.setName(name);
  if (auto *scope=function.getSubprogram()) {
    SmallVector<Metadata *,4> annotations;
    // A compiler alias must retain the exact native name, including literal
    // flavor separators and trailing underscores. Unmarked user flavors keep
    // their ordinary libbpf interpretation.
    if (auto *raw=dyn_cast_or_null<MDTuple>(scope->getRawAnnotations()))
    for (const MDOperand &operand:raw->operands()) {
      auto *annotation=operand.get();
      auto *tuple=dyn_cast_or_null<MDTuple>(annotation);
      auto *kind=tuple && tuple->getNumOperands()==2 ?
          dyn_cast<MDString>(tuple->getOperand(0)):nullptr;
      auto *value=kind && kind->getString()=="btf_decl_tag" ?
          dyn_cast<MDString>(tuple->getOperand(1)):nullptr;
      if (!value || !value->getString().starts_with("ksym:name:"))
        annotations.push_back(annotation);
    }
    annotations.push_back(MDTuple::get(function.getContext(),{
        MDString::get(function.getContext(),"btf_decl_tag"),
        MDString::get(function.getContext(),"ksym:name:"+target)}));
    auto *revised=DISubprogram::get(function.getContext(),scope->getScope(),
        name,name,scope->getFile(),scope->getLine(),scope->getType(),
        scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
        scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),scope->getUnit(),
        scope->getTemplateParams(),scope->getDeclaration(),nullptr,scope->getThrownTypes(),
        MDTuple::get(function.getContext(),annotations),scope->getTargetFuncName());
    // A declaration with retained parameters needs their lexical scopes rebased.
    if(scope->getRetainedNodes().empty())function.setSubprogram(revised);
    else rebaseDebugSubprogram(function,revised);
  }
}

// Final BPF name emission, after source/native prototype recovery. NativeSet's
// binding identifies the actual native symbol; unmarked kfunc flavors retain
// their producer's meaning. Renaming the declaration changes no call operand,
// prototype, annotation, native ID or source instruction.
inline bool finalizeNativeImportNames(llvm::Module &module) {
  using namespace llvm;
  if(!Triple(module.getTargetTriple()).isBPF())return false;
  bool changed=false;
  for(Function &function:module) {
    auto *binding=function.getMetadata("ebpfos.native.entry");
    auto *target=binding && binding->getNumOperands()==4 ?
        dyn_cast<MDString>(binding->getOperand(1)):nullptr;
    if(!function.isDeclaration() || function.getSection()!=".ksyms" || !target)continue;
    StringRef actual=target->getString(),local=function.getName();
    if(nativeEssentialName(local)==actual)continue;
    if(local!=actual)continue;
    auto imported=nativeImportName(module,actual,function.getFunctionType());
    renameNativeImport(function,imported,actual);
    changed=true;
  }
  return changed;
}
} // namespace ebpfos
