// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// A Source unit carries the debug types its code can depend on, so a kernel
// type change reaches the units that use that type (tools/aot/units.mk).
// Full definitions remain for the types of the unit's functions, variables,
// globals and facts, for the records its instructions name, for what those
// hold by value, and for records reached from them through at most `depth`
// pointers. A named record reached only farther away is a declaration marked
// artificial, which type descriptions match by name against the native graph
// (ImageTypes::describes), no type keeps its declaration line, and no file
// keeps its checksum or source text. An anonymous record has no name for a
// declaration to carry (BTF refuses a nameless forward type), so it stays
// defined at any distance. An edit to
// a header then changes the units whose code uses the edited types, and a
// shifted line or a file checksum alone changes none (operator, 2026-11-07: "13038 个单元变化这个要先修").
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/BinaryFormat/Dwarf.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/DerivedTypes.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include <deque>
#include <map>
#include <string>
#include <vector>

namespace ebpfos::units {

inline void keepUsedDebugTypes(llvm::Module &module, unsigned depth) {
  using namespace llvm;
  LLVMContext &context = module.getContext();

  // The unit's metadata graph. A type is a root when a node outside the types
  // names it: the module's metadata, or a scope reached through a type (a
  // function's local record names its subprogram, which retains the record).
  // Lists a type owns (members, parameters) are part of that type. Every
  // record is indexed by name, for the records the instructions name.
  std::vector<DIType *> roots;
  std::vector<DIFile *> files;
  std::vector<MDNode *> scopes;
  std::map<std::string, std::vector<DICompositeType *>> records;
  {
    SmallPtrSet<MDNode *, 32> visited, rooted;
    std::vector<std::pair<MDNode *, bool>> work;
    auto add = [&](Metadata *md, bool fromType) {
      if (auto *node = dyn_cast_or_null<MDNode>(md))
        if (visited.insert(node).second) work.emplace_back(node, fromType);
    };
    SmallVector<std::pair<unsigned, MDNode *>, 8> attached;
    auto attachments = [&](auto &object) {
      attached.clear();
      object.getAllMetadata(attached);
      for (auto &entry : attached) add(entry.second, false);
    };
    for (Function &function : module) {
      attachments(function);
      for (Instruction &instruction : instructions(function)) {
        attachments(instruction);
        for (Value *operand : instruction.operands())
          if (auto *value = dyn_cast<MetadataAsValue>(operand)) add(value->getMetadata(), false);
      }
    }
    for (GlobalVariable &global : module.globals()) attachments(global);
    for (NamedMDNode &named : module.named_metadata())
      for (MDNode *operand : named.operands()) add(operand, false);
    while (!work.empty()) {
      MDNode *node = work.back().first;
      bool fromType = work.back().second;
      work.pop_back();
      auto *type = dyn_cast<DIType>(node);
      bool owned = type || (fromType && isa<MDTuple>(node));
      if (!owned && fromType) scopes.push_back(node);
      if (auto *file = dyn_cast<DIFile>(node)) files.push_back(file);
      if (auto *record = dyn_cast_or_null<DICompositeType>(type); record && !record->getName().empty())
        records[record->getName().str()].push_back(record);
      for (const MDOperand &operand : node->operands()) {
        auto *next = dyn_cast_or_null<MDNode>(operand.get());
        if (!next) continue;
        if (auto *named = dyn_cast<DIType>(next); named && !owned && rooted.insert(named).second)
          roots.push_back(named);
        add(next, owned);
      }
    }
  }

  // Minimum pointer count from the roots; a pointer edge costs one.
  DenseMap<DIType *, unsigned> distance;
  std::deque<std::pair<DIType *, unsigned>> queue;
  for (DIType *root : roots) queue.emplace_back(root, 0);
  {
    SmallPtrSet<Type *, 32> named;
    std::vector<Type *> work;
    auto add = [&](Type *type) {
      if (type && named.insert(type).second) work.push_back(type);
    };
    for (GlobalVariable &global : module.globals()) add(global.getValueType());
    for (Function &function : module) {
      for (unsigned index = 0; index < function.arg_size(); ++index) {
        add(function.getParamByValType(index));
        add(function.getParamStructRetType(index));
      }
      for (Instruction &instruction : instructions(function)) {
        if (auto *access = dyn_cast<GetElementPtrInst>(&instruction)) add(access->getSourceElementType());
        else if (auto *slot = dyn_cast<AllocaInst>(&instruction)) add(slot->getAllocatedType());
      }
    }
    while (!work.empty()) {
      Type *type = work.back();
      work.pop_back();
      for (Type *contained : type->subtypes()) add(contained);
      auto *structure = dyn_cast<StructType>(type);
      if (!structure || !structure->hasName()) continue;
      StringRef name = structure->getName();
      if (!name.consume_front("struct.") && !name.consume_front("union.")) continue;
      auto found = records.find(name.split('.').first.str());
      if (found != records.end())
        for (DICompositeType *record : found->second) queue.emplace_back(record, 0);
    }
  }
  while (!queue.empty()) {
    DIType *type = queue.front().first;
    unsigned steps = queue.front().second;
    queue.pop_front();
    auto known = distance.find(type);
    if (known != distance.end() && known->second <= steps) continue;
    distance[type] = steps;
    auto near = [&](Metadata *md) {
      if (auto *next = dyn_cast_or_null<DIType>(md)) queue.emplace_front(next, steps);
    };
    if (auto *derived = dyn_cast<DIDerivedType>(type)) {
      unsigned tag = derived->getTag();
      if (tag == dwarf::DW_TAG_pointer_type || tag == dwarf::DW_TAG_reference_type ||
          tag == dwarf::DW_TAG_rvalue_reference_type || tag == dwarf::DW_TAG_ptr_to_member_type) {
        if (DIType *next = derived->getBaseType()) queue.emplace_back(next, steps + 1);
      } else {
        near(derived->getRawBaseType());
      }
      near(derived->getRawExtraData());
    } else if (auto *record = dyn_cast<DICompositeType>(type)) {
      unsigned tag = record->getTag();
      bool named = tag == dwarf::DW_TAG_structure_type || tag == dwarf::DW_TAG_union_type ||
                   tag == dwarf::DW_TAG_class_type || tag == dwarf::DW_TAG_enumeration_type;
      if (named && steps > depth && !record->getName().empty()) continue;
      near(record->getRawBaseType());
      for (DINode *element : record->getElements()) near(element);
    } else if (auto *function = dyn_cast<DISubroutineType>(type)) {
      for (DIType *parameter : function->getTypeArray()) near(parameter);
    }
  }

  // New type nodes: declarations for the farther records, no lines.
  DenseMap<Metadata *, Metadata *> done;
  auto plain = [&](Metadata *md) -> Metadata * {
    auto *file = dyn_cast_or_null<DIFile>(md);
    if (!file || (!file->getRawChecksum() && !file->getRawSource())) return md;
    auto found = done.find(file);
    if (found != done.end()) return found->second;
    return done[file] = DIFile::get(context, file->getRawFilename(), file->getRawDirectory());
  };
  std::function<Metadata *(Metadata *)> rebuild;
  auto tuple = [&](Metadata *md) -> Metadata * {
    auto *list = dyn_cast_or_null<MDTuple>(md);
    if (!list) return md;
    SmallVector<Metadata *, 16> operands;
    for (const MDOperand &operand : list->operands()) operands.push_back(rebuild(operand.get()));
    return list->isDistinct() ? MDTuple::getDistinct(context, operands) : MDTuple::get(context, operands);
  };
  rebuild = [&](Metadata *md) -> Metadata * {
    auto *type = dyn_cast_or_null<DIType>(md);
    if (!type) return plain(md);
    auto found = done.find(type);
    if (found != done.end()) return found->second;
    if (auto *record = dyn_cast<DICompositeType>(type)) {
      unsigned tag = record->getTag();
      bool named = tag == dwarf::DW_TAG_structure_type || tag == dwarf::DW_TAG_union_type ||
                   tag == dwarf::DW_TAG_class_type || tag == dwarf::DW_TAG_enumeration_type;
      auto steps = distance.find(record);
      bool far = steps == distance.end() || steps->second > depth;
      auto placeholder = MDTuple::getTemporary(context, std::nullopt);
      done[type] = placeholder.get();
      if (named && far && !record->isForwardDecl() && !record->getName().empty()) {
        MDNode *declaration = DICompositeType::get(
            context, tag, record->getRawName(), plain(record->getRawFile()), 0, rebuild(record->getRawScope()),
            nullptr, 0, 0, 0, DINode::FlagFwdDecl | DINode::FlagArtificial, nullptr, record->getRuntimeLang(), nullptr, nullptr,
            record->getRawIdentifier());
        placeholder->replaceAllUsesWith(declaration);
        return done[type] = declaration;
      }
      Metadata *scope = rebuild(record->getRawScope()), *base = rebuild(record->getRawBaseType()),
               *elements = tuple(record->getRawElements()), *holder = rebuild(record->getRawVTableHolder()),
               *discriminator = rebuild(record->getRawDiscriminator());
      auto make = [&](auto get) {
        return get(context, tag, record->getRawName(), plain(record->getRawFile()), 0, scope, base,
                   record->getSizeInBits(), record->getAlignInBits(), record->getOffsetInBits(),
                   record->getFlags(), elements, record->getRuntimeLang(), holder,
                   record->getRawTemplateParams(), record->getRawIdentifier(), discriminator,
                   record->getRawDataLocation(), record->getRawAssociated(), record->getRawAllocated(),
                   record->getRawRank(), record->getRawAnnotations());
      };
      MDNode *copy = record->isDistinct()
          ? make([](auto &&...arguments) { return DICompositeType::getDistinct(arguments...); })
          : make([](auto &&...arguments) { return DICompositeType::get(arguments...); });
      placeholder->replaceAllUsesWith(copy);
      return done[type] = copy;
    }
    if (auto *derived = dyn_cast<DIDerivedType>(type)) {
      auto placeholder = MDTuple::getTemporary(context, std::nullopt);
      done[type] = placeholder.get();
      Metadata *scope = rebuild(derived->getRawScope()), *base = rebuild(derived->getRawBaseType()),
               *extra = rebuild(derived->getRawExtraData());
      auto make = [&](auto get) {
        return get(context, derived->getTag(), derived->getRawName(), plain(derived->getRawFile()), 0, scope,
                   base, derived->getSizeInBits(), derived->getAlignInBits(), derived->getOffsetInBits(),
                   derived->getDWARFAddressSpace(), derived->getFlags(), extra,
                   derived->getRawAnnotations());
      };
      MDNode *copy = derived->isDistinct()
          ? make([](auto &&...arguments) { return DIDerivedType::getDistinct(arguments...); })
          : make([](auto &&...arguments) { return DIDerivedType::get(arguments...); });
      placeholder->replaceAllUsesWith(copy);
      return done[type] = copy;
    }
    if (auto *function = dyn_cast<DISubroutineType>(type)) {
      auto placeholder = MDTuple::getTemporary(context, std::nullopt);
      done[type] = placeholder.get();
      Metadata *types = tuple(function->getRawTypeArray());
      MDNode *copy = function->isDistinct()
          ? DISubroutineType::getDistinct(context, function->getFlags(), function->getCC(), types)
          : DISubroutineType::get(context, function->getFlags(), function->getCC(), types);
      placeholder->replaceAllUsesWith(copy);
      return done[type] = copy;
    }
    return done[type] = type;
  };

  ValueToValueMapTy mapping;
  for (DIType *root : roots) mapping.MD()[root].reset(rebuild(root));
  for (DIFile *file : files) mapping.MD()[file].reset(plain(file));
  ValueMapper mapper(mapping, RF_IgnoreMissingLocals | RF_ReuseAndMutateDistinctMDs);
  for (Function &function : module) mapper.remapFunction(function);
  for (GlobalVariable &global : module.globals()) mapper.remapGlobalObjectMetadata(global);
  for (NamedMDNode &named : module.named_metadata())
    for (unsigned index = 0; index < named.getNumOperands(); ++index)
      named.setOperand(index, mapper.mapMDNode(*named.getOperand(index)));
  // Scopes the new types still name take the new types as well.
  for (MDNode *scope : scopes) mapper.mapMDNode(*scope);
}

} // namespace ebpfos::units
