// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Keep emitted BTF callable visibility consistent with LLVM internalization.
#pragma once
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallString.h"
#include "llvm/Support/Path.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include <optional>
#include <cstdlib>
#include <utility>
#include "llvm/Support/FileSystem.h"

namespace ebpfos {
inline std::string debugSourcePath(llvm::StringRef path) {
  llvm::SmallString<256> result(path);
  if (!result.empty()) llvm::sys::fs::make_absolute(result);
  llvm::sys::path::remove_dots(result, true);
  for (auto [prefix, variable] : {
      std::pair{"/ebpfos/source", "EBPFOS_NATIVE_SOURCE_TREE"},
      std::pair{"/ebpfos/build", "EBPFOS_NATIVE_BUILD_TREE"}}) {
    llvm::StringRef suffix(result);
    if (const char *root=std::getenv(variable))
      if (suffix.consume_front(root) && (suffix.empty() || suffix.starts_with("/")))
        return std::string(prefix)+suffix.str();
  }
  return result.str().str();
}
inline std::string sourceFilePath(llvm::StringRef directory, llvm::StringRef filename) {
  llvm::SmallString<256> result;
  if (!llvm::sys::path::is_absolute(filename)) result = directory;
  llvm::sys::path::append(result, filename);
  llvm::sys::path::remove_dots(result, true);
  // Debug identities use reproducible virtual roots. Only filesystem users
  // translate them back; no real job root is written into a debug record.
  for (auto [prefix, variable] : {
      std::pair{"/ebpfos/source", "EBPFOS_NATIVE_SOURCE_TREE"},
      std::pair{"/ebpfos/build", "EBPFOS_NATIVE_BUILD_TREE"}}) {
    llvm::StringRef suffix(result);
    if (suffix.consume_front(prefix) && (suffix.empty() || suffix.starts_with("/")))
      if (const char *root=std::getenv(variable)) return std::string(root)+suffix.str();
  }
  return result.str().str();
}
inline std::string sourceFilePath(const llvm::DIFile &file) {
  return sourceFilePath(file.getDirectory(), file.getFilename());
}
inline std::string sourceFilePath(const llvm::DIFile *file) {
  if (!file) return {};
  return sourceFilePath(*file);
}
inline constexpr const char *SourceScopes = "ebpfos.source.scopes";
inline constexpr const char *SourceScopeGaps = "ebpfos.source.scope.gaps";
struct SourceOwnershipGaps {
  uint64_t withoutLocation=0, withoutScope=0;
  bool unavailable=false;
};
inline std::optional<SourceOwnershipGaps> sourceOwnershipGaps(const llvm::Function &function) {
  using namespace llvm;
  auto *record=function.getMetadata(SourceScopeGaps);
  if(!record || record->getNumOperands()!=3)return std::nullopt;
  uint64_t fields[3];
  for(unsigned index=0;index!=3;++index) {
    auto *text=dyn_cast_or_null<MDString>(record->getOperand(index));
    if(!text || text->getString().getAsInteger(10,fields[index]))return std::nullopt;
  }
  return SourceOwnershipGaps{fields[0],fields[1],bool(fields[2])};
}
// Source identity is independent of the symbol spelling needed by BTF.
// Plain records survive debug-scope rebasing without creating extra DIEs.
inline llvm::MDNode *sourceScopeRecord(const llvm::DISubprogram *scope) {
  using namespace llvm;
  if(!scope || scope->isArtificial() || !scope->getFile())return nullptr;
  auto *file=scope->getFile();auto *unit=scope->getUnit()?scope->getUnit()->getFile():nullptr;
  auto &context=scope->getContext();
  return MDNode::get(context,{MDString::get(context,file->getDirectory()),
    MDString::get(context,file->getFilename()),MDString::get(context,std::to_string(scope->getLine())),
    MDString::get(context,scope->getName()),MDString::get(context,scope->getLinkageName()),
    MDString::get(context,unit?unit->getDirectory():""),
    MDString::get(context,unit?unit->getFilename():"")});
}
struct SourceScopeFields {
  llvm::StringRef directory,filename,name,linkageName,unitDirectory,unitFilename;
  uint64_t line;
};
inline std::optional<SourceScopeFields> sourceScopeFields(const llvm::MDNode *record) {
  using namespace llvm;
  if(!record || record->getNumOperands()!=7)return std::nullopt;
  StringRef fields[7];
  for(unsigned index=0;index!=7;++index) {
    auto *text=dyn_cast_or_null<MDString>(record->getOperand(index));
    if(!text)return std::nullopt;
    fields[index]=text->getString();
  }
  uint64_t line=0;if(fields[2].getAsInteger(10,line))return std::nullopt;
  return SourceScopeFields{fields[0],fields[1],fields[3],fields[4],fields[5],fields[6],line};
}
inline void retainSourceScopes(llvm::Function &target,const llvm::Function &source,
    llvm::ArrayRef<llvm::Instruction *> copied={}) {
  using namespace llvm;
  SmallVector<Metadata *,8> records;SmallPtrSet<Metadata *,8> seen;
  auto keep=[&](MDNode *record){if(record&&seen.insert(record).second)records.push_back(record);};
  if(auto *prior=source.getMetadata(SourceScopes))
    for(const MDOperand &operand:prior->operands())keep(dyn_cast_or_null<MDNode>(operand));
  else keep(sourceScopeRecord(source.getSubprogram()));
  auto inherited=sourceOwnershipGaps(source);
  SourceOwnershipGaps gaps=inherited.value_or(SourceOwnershipGaps{});
  auto *scope=source.getSubprogram();
  if(scope && scope->isArtificial() && !inherited)gaps.unavailable=true;
  for(auto *instruction:copied) {
    if(isa<DbgInfoIntrinsic>(instruction))continue;
    auto *location=instruction->getDebugLoc().get();
    if(!location)++gaps.withoutLocation;
    for(;location;location=location->getInlinedAt()) {
      auto *member=location->getScope()->getSubprogram();
      auto *record=sourceScopeRecord(member);keep(record);
      // Artificial instructions may already carry their original C owners.
      // A missing pre-outline observation remains unavailable, not complete.
      if(!record && !(member && member==scope && member->isArtificial() && inherited))++gaps.withoutScope;
    }
  }
  if(!records.empty())target.setMetadata(SourceScopes,MDNode::get(target.getContext(),records));
  if(!copied.empty()) {
    auto &context=target.getContext();
    target.setMetadata(SourceScopeGaps,MDNode::get(context,{
      MDString::get(context,std::to_string(gaps.withoutLocation)),
      MDString::get(context,std::to_string(gaps.withoutScope)),
      MDString::get(context,gaps.unavailable?"1":"0")}));
  }
}

// A rebased function carries its source ownership beside the executable body,
// and these records survive StripDebugInfo. A comparison that ignores debug
// information must drop them too, or compiler bookkeeping looks like a change
// in the executable code.
inline void stripSourceScopeRecords(llvm::Module &module) {
  for (llvm::Function &function : module) {
    function.setMetadata(SourceScopes, nullptr);
    function.setMetadata(SourceScopeGaps, nullptr);
  }
}
// Remap local scopes without cloning source types, compile units or SSA values.
class DebugLinkageScopes {
  llvm::DISubprogram *old;
  llvm::LLVMContext &context;
  llvm::DenseMap<llvm::Metadata *, llvm::Metadata *> mapped;
public:
  DebugLinkageScopes(llvm::DISubprogram *source, llvm::DISubprogram *replacement)
      : old(source), context(source->getContext()) { mapped[source] = replacement; }
  llvm::Metadata *map(llvm::Metadata *node) {
    using namespace llvm;
    if (!node) return nullptr;
    auto found = mapped.find(node);
    if (found != mapped.end()) return found->second;
    Metadata *result = node;
    if (auto *block = dyn_cast<DILexicalBlock>(node)) {
      if (block->getSubprogram() == old)
        result = DILexicalBlock::getDistinct(context,
            cast<DILocalScope>(map(block->getScope())), block->getFile(),
            block->getLine(), block->getColumn());
    } else if (auto *file = dyn_cast<DILexicalBlockFile>(node)) {
      if (file->getSubprogram() == old)
        result = DILexicalBlockFile::getDistinct(context,
            cast<DILocalScope>(map(file->getScope())), file->getFile(),
            file->getDiscriminator());
    } else if (auto *location = dyn_cast<DILocation>(node)) {
      auto *scope = cast<DILocalScope>(map(location->getScope()));
      auto *inlined = cast_or_null<DILocation>(map(location->getInlinedAt()));
      if (scope != location->getScope() || inlined != location->getInlinedAt())
        result = DILocation::get(context, location->getLine(), location->getColumn(),
                                scope, inlined, location->isImplicitCode());
    } else if (auto *variable = dyn_cast<DILocalVariable>(node)) {
      auto *scope = cast<DILocalScope>(map(variable->getScope()));
      if (scope != variable->getScope())
        result = DILocalVariable::get(context, scope, variable->getName(),
            variable->getFile(), variable->getLine(), variable->getType(),
            variable->getArg(), variable->getFlags(), variable->getAlignInBits(),
            variable->getAnnotations());
    } else if (auto *label = dyn_cast<DILabel>(node)) {
      auto *scope = cast<DILocalScope>(map(label->getScope()));
      if (scope != label->getScope())
        result = DILabel::get(context, scope, label->getName(), label->getFile(),
                              label->getLine());
    } else if (auto *tuple = dyn_cast<MDTuple>(node)) {
      SmallVector<Metadata *, 8> operands;
      for (const MDOperand &operand : tuple->operands())
        operands.push_back(operand.get());
      auto *replacement = MDTuple::getDistinct(context, operands);
      mapped[node] = replacement;
      for (unsigned index = 0; index < operands.size(); ++index)
        replacement->replaceOperandWith(index, map(operands[index]));
      result = replacement;
    }
    mapped[node] = result;
    return result;
  }
};

inline void rebaseDebugSubprogram(llvm::Function &function,
    llvm::DISubprogram *revised) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  if(!function.getMetadata(SourceScopes))retainSourceScopes(function,function);
  DebugLinkageScopes scopes(scope, revised);
  SmallVector<Metadata *, 8> retained;
  for (DINode *node : scope->getRetainedNodes()) retained.push_back(scopes.map(node));
  revised->replaceRetainedNodes(MDTuple::get(function.getContext(), retained));
  for (Instruction &instruction : instructions(function)) {
    if (auto location = instruction.getDebugLoc())
      instruction.setDebugLoc(DebugLoc(cast<DILocation>(scopes.map(location.get()))));
    if (auto *loop = instruction.getMetadata(LLVMContext::MD_loop))
      instruction.setMetadata(LLVMContext::MD_loop, cast<MDNode>(scopes.map(loop)));
    if (auto *variable = dyn_cast<DbgVariableIntrinsic>(&instruction))
      variable->setVariable(cast<DILocalVariable>(scopes.map(variable->getVariable())));
    else if (auto *label = dyn_cast<DbgLabelInst>(&instruction))
      label->setArgOperand(0, MetadataAsValue::get(function.getContext(),
          scopes.map(label->getLabel())));
    for (DPValue &value : instruction.getDbgValueRange()) {
      value.setVariable(cast<DILocalVariable>(scopes.map(value.getVariable())));
      if (auto location = value.getDebugLoc())
        value.setDebugLoc(DebugLoc(cast<DILocation>(scopes.map(location.get()))));
    }
  }
  function.setSubprogram(revised);
}

// Append declarations once and rebase the source scope once for the batch.
inline void declareDebugTags(llvm::Function &function, llvm::StringRef kind,
    llvm::ArrayRef<std::string> values) {
  using namespace llvm;
  auto *scope=function.getSubprogram();if(!scope)return;
  auto &context=function.getContext();
  SmallVector<Metadata *,8> annotations;
  if(scope->getAnnotations())for(const MDOperand &annotation:scope->getAnnotations()->operands())
    annotations.push_back(annotation.get());
  auto previous=annotations.size();
  for(StringRef value:values) {
    bool present=false;
    for(Metadata *annotation:annotations) {
      auto *node=dyn_cast_or_null<MDNode>(annotation);
      auto *name=node && node->getNumOperands()==2 ? dyn_cast<MDString>(node->getOperand(0)):nullptr;
      auto *text=node && node->getNumOperands()==2 ? dyn_cast<MDString>(node->getOperand(1)):nullptr;
      present |= name && text && name->getString()==kind && text->getString()==value;
    }
    if(!present)annotations.push_back(MDTuple::get(context,
      {MDString::get(context,kind),MDString::get(context,value)}));
  }
  if(annotations.size()==previous)return;
  auto *replacement=DISubprogram::getDistinct(context,scope->getScope(),scope->getName(),scope->getLinkageName(),
    scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getContainingType(),scope->getVirtualIndex(),
    scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),scope->getUnit(),scope->getTemplateParams(),scope->getDeclaration(),
    scope->getRetainedNodes(),scope->getThrownTypes(),MDTuple::get(context,annotations),scope->getTargetFuncName());
  rebaseDebugSubprogram(function,replacement);
}

inline bool normalizeDebugLinkage(llvm::Function &function) {
  using namespace llvm;
  auto *scope = function.getSubprogram();
  if (function.isDeclaration() || !scope || !scope->getType() ||
      scope->isLocalToUnit() == function.hasLocalLinkage()) return false;
  auto flags = DISubprogram::DISPFlags(function.hasLocalLinkage() ?
      scope->getSPFlags() | DISubprogram::SPFlagLocalToUnit :
      scope->getSPFlags() & ~DISubprogram::SPFlagLocalToUnit);
  auto *revised = DISubprogram::getDistinct(function.getContext(),
      scope->getScope(), scope->getName(), scope->getLinkageName(), scope->getFile(),
      scope->getLine(), scope->getType(), scope->getScopeLine(),
      scope->getContainingType(), scope->getVirtualIndex(), scope->getThisAdjustment(),
      scope->getFlags(), flags, scope->getUnit(), scope->getTemplateParams(),
      scope->getDeclaration(), nullptr, scope->getThrownTypes(), scope->getAnnotations(),
      scope->getTargetFuncName());
  rebaseDebugSubprogram(function, revised);
  return true;
}
} // namespace ebpfos
