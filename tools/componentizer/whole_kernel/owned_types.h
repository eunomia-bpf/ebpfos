// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include "../idioms/source_argument_storage.h"
#include "llvm/Analysis/MemoryBuiltins.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include <cstdlib>

namespace ebpfos::owned_types {
inline llvm::DIType *unqualified(llvm::DIType *type) {
  while (auto *alias=llvm::dyn_cast_or_null<llvm::DIDerivedType>(type)) {
    unsigned tag=alias->getTag();
    if (tag!=llvm::dwarf::DW_TAG_typedef && tag!=llvm::dwarf::DW_TAG_const_type &&
        tag!=llvm::dwarf::DW_TAG_volatile_type && tag!=llvm::dwarf::DW_TAG_restrict_type) break;
    type=alias->getBaseType();
  }
  return type;
}
inline llvm::DICompositeType *record(llvm::DIType *type,bool pointer) {
  using namespace llvm;
  type=unqualified(type);
  if (pointer) {
    auto *p=dyn_cast_or_null<DIDerivedType>(type);
    if (!p || p->getTag()!=dwarf::DW_TAG_pointer_type ||
        p->getDWARFAddressSpace() || !p->getAnnotations().empty()) return nullptr;
    type=unqualified(p->getBaseType());
  }
  auto *result=dyn_cast_or_null<DICompositeType>(type);
  return result && result->getTag()==dwarf::DW_TAG_structure_type &&
      !result->isForwardDecl() && result->getSizeInBits() &&
      !result->getName().empty() && result->getAnnotations().empty() ? result : nullptr;
}

// Run on the complete source image before extraction or native imports erase
// allocation sites. An allocation contract is independent of pointer trust:
// the verifier still checks the actual pointer, extent and lifetime at use.
// Without a component partition, multiple allocating functions leave the type
// shared. A supplied partition must include every observed allocator/writer;
// positive facts then require all of them in one component.
inline unsigned analyze(llvm::Module &module,const char *path=nullptr,
    const std::map<std::string,std::string> *components=nullptr) {
  using namespace llvm;
  if(!path)path=std::getenv("EBPFOS_TYPE_BTF");
  if (!path || module.getNamedMetadata("ebpfos.owned.types")) return 0;
  ImageTypes types(path,module.getDataLayout());
  std::map<unsigned,std::map<std::string,DICompositeType *>> owners,writers;
  std::set<unsigned> ambiguous;
  DenseMap<Value *,std::pair<unsigned,DICompositeType *>> objects;
  bool openWriters=!module.getModuleInlineAsm().empty();
  TargetLibraryInfoImpl implementation(Triple(module.getTargetTriple()));
  TargetLibraryInfo library(implementation);
  for (Function &function:module) {
    if (function.isDeclaration()) continue;
    auto observe=[&](DILocalVariable *variable,DIExpression *expression,Value *value,bool address) {
      if (!variable || !expression || expression->getNumElements() || !value ||
          !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace()) return;
      auto *source=record(variable->getType(),!address);
      if (!source) return;
      int64_t offset=0;
      Value *base=GetPointerBaseWithConstantOffset(value,offset,module.getDataLayout());
      if (offset) return;
      unsigned id=0;
      for (unsigned candidate:types.image.find(BTF_KIND_STRUCT,source->getName()))
        if (objectParameterLayout(types,candidate,source)) {
          if (id) return;
          id=candidate;
        }
      if (!id) return;
      auto previous=objects.find(base);
      if (previous!=objects.end() && previous->second.first!=id) {
        ambiguous.insert(id);ambiguous.insert(previous->second.first);
      }
      objects[base]={id,source};
      bool allocation=false;
      if (auto *frame=dyn_cast<AllocaInst>(base)) {
        auto *count=dyn_cast<ConstantInt>(frame->getArraySize());
        allocation=count && count->isOne() && frame->getAllocatedType()->isSized() &&
            module.getDataLayout().getTypeAllocSizeInBits(frame->getAllocatedType())==source->getSizeInBits();
      } else if (auto *call=dyn_cast<CallBase>(base)) {
        allocation=isAllocLikeFn(call,&library) ||
            (call->hasRetAttr(Attribute::NoAlias) && call->getAttributes().getFnAttrs().hasAttribute(Attribute::AllocSize));
      }
      if (!allocation) return;
      if (id) owners[id][function.getName().str()]=source;
    };
    for (Instruction &instruction:instructions(function)) {
      if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
        if (value->getNumVariableLocationOps()==1)
          observe(value->getVariable(),value->getExpression(),value->getVariableLocationOp(0),isa<DbgDeclareInst>(value));
      for (DPValue &value:instruction.getDbgValueRange())
        if (value.getNumVariableLocationOps()==1)
          observe(value.getVariable(),value.getExpression(),value.getVariableLocationOp(0),value.isDbgDeclare());
    }
  }
  for (Function &function:module) if (!function.isDeclaration()) {
    for (Argument &argument:function.args()) {
      unsigned id=sourceArgumentStorage(argument,types,true);
      if (id) if (auto *source=record(scalarArgumentSource(argument),true)) objects[&argument]={id,source};
    }
    for (Instruction &instruction:instructions(function)) {
      if (isa<DbgInfoIntrinsic>(instruction)) continue;
      Value *destination=nullptr;
      if (auto *store=dyn_cast<StoreInst>(&instruction)) destination=store->getPointerOperand();
      else if (auto *atomic=dyn_cast<AtomicRMWInst>(&instruction)) destination=atomic->getPointerOperand();
      else if (auto *atomic=dyn_cast<AtomicCmpXchgInst>(&instruction)) destination=atomic->getPointerOperand();
      else if (auto *memory=dyn_cast<MemIntrinsic>(&instruction)) destination=memory->getRawDest();
      else if (auto *call=dyn_cast<CallBase>(&instruction)) {
        auto *target=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
        // Every available body's stores are considered independently. An
        // opaque writer leaves the exclusive-writer proof open globally;
        // it cannot invalidate the separate allocation ownership rule.
        if (call->mayWriteToMemory() && (!target || target->isDeclaration())) openWriters=true;
      } else if (instruction.mayWriteToMemory()) openWriters=true;
      if (!destination) continue;
      SmallVector<const Value *,4> bases;
      getUnderlyingObjects(destination,bases);
      if (bases.empty()) {openWriters=true;continue;}
      for (const Value *base:bases) {
        auto found=objects.find(const_cast<Value *>(base));
        if (found==objects.end()) {openWriters=true;continue;}
        auto [id,type]=found->second;
        writers[id][function.getName().str()]=type;
      }
    }
  }
  if (!openWriters)
    for (auto &[id,functions]:writers) if (!owners.count(id)) owners[id]=functions;
  auto &context=module.getContext();unsigned count=0;
  // Even an empty result records that the complete image was considered.
  auto *facts=module.getOrInsertNamedMetadata("ebpfos.owned.types");
  for (auto &[id,functions]:owners) if (!functions.empty() && !ambiguous.count(id)) {
    std::set<std::string> groups;bool missing=false;
    for(auto &[name,type]:functions) {
      if(!components)groups.insert(name);
      else if(auto found=components->find(name);found!=components->end())groups.insert(found->second);
      else missing=true;
    }
    if(missing||groups.size()!=1)continue;
    for(auto &[name,type]:functions) {
      facts->addOperand(MDNode::get(context,{MDString::get(context,name),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),id)),type}));
      ++count;
    }
  }
  return count;
}

// Type recovery may replace source DI with the matching native description.
// Compare byte layouts and nominal pointer targets; no pointer capability or
// lifetime is inferred here. Keep this stage dependent only on LLVM metadata,
// so the upstream BPF target does not need to link a BTF reader.
inline bool sameLayout(llvm::DIType *left,llvm::DIType *right,
    std::set<std::pair<llvm::DIType *,llvm::DIType *>> &seen) {
  using namespace llvm;
  left=unqualified(left);right=unqualified(right);
  if (left==right) return true;
  if (!left || !right || left->getTag()!=right->getTag() ||
      left->getSizeInBits()!=right->getSizeInBits()) return false;
  if (!seen.emplace(left,right).second) return true;
  if (auto *a=dyn_cast<DIBasicType>(left)) {
    auto *b=dyn_cast<DIBasicType>(right);
    return b && a->getEncoding()==b->getEncoding();
  }
  if (auto *a=dyn_cast<DIDerivedType>(left)) {
    auto *b=dyn_cast<DIDerivedType>(right);
    if (!b) return false;
    auto *x=unqualified(a->getBaseType()),*y=unqualified(b->getBaseType());
    if (a->getTag()==dwarf::DW_TAG_pointer_type && x && y &&
        isa<DICompositeType>(x) && isa<DICompositeType>(y) && !x->getName().empty())
      return x->getTag()==y->getTag() && x->getName()==y->getName();
    return sameLayout(x,y,seen);
  }
  auto *a=dyn_cast<DICompositeType>(left),*b=dyn_cast<DICompositeType>(right);
  if (!a || !b || a->getName()!=b->getName() || a->getElements().size()!=b->getElements().size()) return false;
  if (!sameLayout(a->getBaseType(),b->getBaseType(),seen)) return false;
  for (unsigned i=0;i<a->getElements().size();++i) {
    auto *x=a->getElements()[i],*y=b->getElements()[i];
    if (x==y) continue;
    if (auto *member=dyn_cast<DIDerivedType>(x)) {
      auto *other=dyn_cast<DIDerivedType>(y);
      if (!other || member->getName()!=other->getName() ||
          member->getOffsetInBits()!=other->getOffsetInBits() ||
          member->isBitField()!=other->isBitField() || !sameLayout(member,other,seen)) return false;
    } else if (auto *range=dyn_cast<DISubrange>(x)) {
      auto *other=dyn_cast<DISubrange>(y);
      if (!other || range->getRawCountNode()!=other->getRawCountNode() ||
          range->getRawLowerBound()!=other->getRawLowerBound()) return false;
    } else if (auto *value=dyn_cast<DIEnumerator>(x)) {
      auto *other=dyn_cast<DIEnumerator>(y);
      if (!other || value->getName()!=other->getName() || value->getValue()!=other->getValue()) return false;
    } else return false;
  }
  return true;
}

// Emit last, after type recovery has completed its source-layout comparisons.
// This is normal LLVM DI annotation metadata consumed by LLVM's BTF emitter;
// it changes no instructions and creates no object or run-time operation.
inline unsigned emit(llvm::Module &module) {
  using namespace llvm;
  auto *facts=module.getNamedMetadata("ebpfos.owned.types");
  if (!facts || !facts->getNumOperands()) return 0;
  SmallVector<DICompositeType *,16> owned;
  for (auto *fact:facts->operands()) {
    if (fact->getNumOperands()!=3) report_fatal_error("invalid owned-type fact");
    auto *owner=dyn_cast<MDString>(fact->getOperand(0));
    auto *id=mdconst::dyn_extract<ConstantInt>(fact->getOperand(1));
    auto *source=dyn_cast<DICompositeType>(fact->getOperand(2));
    if (!owner || !id || !source) report_fatal_error("invalid owned-type source fact");
    auto *function=module.getFunction(owner->getString());
    if (function && !function->isDeclaration()) owned.push_back(source);
  }
  DebugInfoFinder debug;debug.processModule(module);
  SmallVector<TrackingMDRef,16> records;
  for (auto *type:debug.types()) if (auto *r=dyn_cast<DICompositeType>(type)) records.emplace_back(r);
  SmallVector<TrackingMDRef,16> selected;
  for (auto &reference:records) {
    auto *type=cast<DICompositeType>(reference.get());
    if (!type->getAnnotations().empty()) continue;
    bool matches=false;
    for (auto *source:owned) {
      std::set<std::pair<DIType *,DIType *>> seen;
      if (sameLayout(source,type,seen)) {matches=true;break;}
    }
    if (!matches) continue;
    selected.emplace_back(type);
  }
  unsigned count=0;
  for (auto &reference:selected) {
    auto *type=cast<DICompositeType>(reference.get());
    auto *tag=MDTuple::get(module.getContext(),{MDString::get(module.getContext(),"btf_decl_tag"),
      MDString::get(module.getContext(),"owned_type:component")});
    type->replaceOperandWith(13,MDTuple::get(module.getContext(),{tag}));
    ++count;
  }
  module.eraseNamedMetadata(facts);
  return count;
}
} // namespace ebpfos::owned_types
