// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/BinaryFormat/Dwarf.h"
#include "unit_types.h"
#include "../plan/koperation_result.h"
#include "llvm/ADT/DenseMap.h"
#include "llvm/ADT/MapVector.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Module.h"
#include <algorithm>

namespace component_link {
// Recover an actual promoted pointer value from caller debug bindings and
// exact source field loads. This describes an existing SSA argument; it adds
// neither executable operations nor pointer authority. Values without source
// bindings, ambiguous objects, disagreeing union views and padding supply no
// description.
class PointerSourceDescriptions {
  llvm::Module &module;
  llvm::DenseMap<llvm::Function *, llvm::DenseMap<llvm::Value *, llvm::DIType *>> objects;
  llvm::DenseMap<llvm::Function *, llvm::DenseMap<llvm::Value *, llvm::DIType *>> pointerValues;
  static llvm::DIType *unqualified(llvm::DIType *type) {
    using namespace llvm;
    SmallPtrSet<DIType *, 8> seen;
    while (auto *derived = dyn_cast_or_null<DIDerivedType>(type)) {
      unsigned tag = derived->getTag();
      if (tag != dwarf::DW_TAG_typedef && tag != dwarf::DW_TAG_const_type &&
          tag != dwarf::DW_TAG_volatile_type && tag != dwarf::DW_TAG_restrict_type) break;
      if (!seen.insert(type).second || hasSourceTypeQualifiers(derived->getAnnotations())) return nullptr;
      type = derived->getBaseType();
    }
    return type;
  }
  static bool same(llvm::DIType *left, llvm::DIType *right) {
    std::set<std::pair<llvm::DIType *, llvm::DIType *>> seen;
    return sameSourceType(left, right, seen);
  }
  llvm::DenseMap<llvm::Value *, llvm::DIType *> &bindings(llvm::Function &function) {
    using namespace llvm;
    auto [found, inserted] = objects.try_emplace(&function);
    if (!inserted) return found->second;
    auto &result = found->second;
    auto &values = pointerValues[&function];
    struct Origin { DISubprogram *scope; DILocation *caller; };
    DenseMap<Value *, Origin> origins;
    auto assignedBase = [](DIExpression *expression) {
      auto elements = expression->getElements();
      return elements.empty() || (elements.size() == 3 &&
          elements[0] == dwarf::DW_OP_LLVM_fragment && elements[1] == 0);
    };
    auto bind = [&](Value *value, DILocalVariable *variable, DIExpression *expression, bool address, DILocation *location) {
      if (!value || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
          !expression) return;
      // Optimized address-taken locals can use dbg.value(address, deref)
      // instead of dbg.declare(address). Both describe the same complete
      // stack object. Keep fragments, offsets and composed expressions out;
      // the address path below still checks the exact fixed allocation size.
      if (!address && !variable->getArg() && expression->getNumElements()==1 &&
          expression->getElement(0)==dwarf::DW_OP_deref) address=true;
      else if (expression->getNumElements()) return;
      // These checked argument tags change the caller's obligations, not the
      // source record layout at this exact formal. Recover only that layout;
      // it supplies no trust, extent, lifetime or permission to a loaded value.
      // Offset/context/ownership and other annotations remain separate roles.
      if (!variable->getAnnotations().empty()) {
        auto *argument=dyn_cast<Argument>(value);
        auto *scope=function.getSubprogram();
        if (address || !argument || argument->getParent()!=&function || !scope ||
            variable->getScope()!=scope || variable->getArg()!=argument->getArgNo()+1 ||
            !scope->getType() || scope->getType()->getTypeArray().size()!=function.arg_size()+1 ||
            scope->getType()->getTypeArray()[argument->getArgNo()+1]!=variable->getType()) return;
        for (Metadata *annotation:variable->getAnnotations()->operands()) {
          auto *pair=dyn_cast<MDTuple>(annotation);
          auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)):nullptr;
          auto *tag=kind ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
          if (!tag || kind->getString()!="btf_decl_tag" ||
              (tag->getString()!="arg:trusted" && tag->getString()!="arg:untrusted" &&
               tag->getString()!="arg:nullable" && tag->getString()!="arg:nonnull")) return;
        }
      }
      // Inlined variables describe actual SSA values too. A physical formal
      // keeps its own source identity; an inline cast must not replace it.
      if (variable->getScope()->getSubprogram() != function.getSubprogram()) {
        if (isa<Argument>(value) || !location ||
            location->getScope()->getSubprogram() != variable->getScope()->getSubprogram()) return;
        auto *outer = location;
        while (outer->getInlinedAt()) outer = outer->getInlinedAt();
        if (outer->getScope()->getSubprogram() != function.getSubprogram()) return;
      }
      DIType *type = variable->getType();
      DIType *pointerType = nullptr;
      int64_t offset = 0;
      Value *base = value;
      if (address) {
        base = GetPointerBaseWithConstantOffset(value, offset, module.getDataLayout());
        if (offset) return;
        auto *allocation = dyn_cast<AllocaInst>(base);
        auto *count = allocation ? dyn_cast<ConstantInt>(allocation->getArraySize()) : nullptr;
        if (!allocation || !count || !count->isOne() || !allocation->getAllocatedType()->isSized()) return;
        auto size = module.getDataLayout().getTypeAllocSize(allocation->getAllocatedType());
        type = unqualified(type);
        if (size.isScalable() || !type || type->getSizeInBits() != size.getFixedValue() * 8) return;
      } else {
        // A whole identified pointer value has its actual C pointer type.
        // Bind the value itself, including local and inlined values, rather
        // than assigning its type to a different enclosing object.
        auto *argument = dyn_cast<Argument>(base);
        auto *pointer = dyn_cast_or_null<DIDerivedType>(unqualified(type));
        if ((argument && (argument->getParent() != &function || !variable->getArg())) ||
            (!argument && (isa<AllocaInst>(base) || !isa<Instruction>(base) ||
                cast<Instruction>(base)->getFunction() != &function)) ||
            !pointer || pointer->getTag() != dwarf::DW_TAG_pointer_type ||
            pointer->getSizeInBits() != 64 || hasSourceTypeQualifiers(pointer->getAnnotations())) return;
        pointerType = type;
        type = unqualified(pointer->getBaseType());
      }
      if (!type) return;
      auto *scope = variable->getScope()->getSubprogram();
      auto [origin, firstOrigin] = origins.try_emplace(base, Origin{scope,
          scope == function.getSubprogram() ? nullptr : location->getInlinedAt()});
      bool descendant = false;
      for (auto *frame = location ? location->getInlinedAt() : nullptr;
           frame; frame = frame->getInlinedAt())
        descendant |= frame->getScope()->getSubprogram() == origin->second.scope &&
            frame->getInlinedAt() == origin->second.caller;
      if (!firstOrigin && descendant) {
        // The enclosing C object may itself live in an inline activation.
        // Only an actual descendant activation's exact first subobject can
        // retain that description; sibling/local conflicts remain unresolved.
        auto local = result.find(base);
        SmallPtrSet<DIType *, 8> seen;
        if (local != result.end() && local->second &&
            embeddedObject(local->second, type, 0, zeroBasedSourceArrays(function), seen)) return;
      }
      // A caller can name both an allocated record and its first subobject
      // in the same activation. Its existing call-result extent distinguishes
      // the complete record from that smaller view; it supplies no new bound
      // or permission. Without that extent the conflicting views stay unknown.
      if (!firstOrigin && origin->second.scope == scope &&
          origin->second.caller == (scope == function.getSubprogram() ? nullptr : location->getInlinedAt())) {
        auto *call = dyn_cast<CallInst>(base);
        auto local = result.find(base);
        if (call && !call->isInlineAsm() && !isa<IntrinsicInst>(call) &&
            !call->hasFnAttr("ebpfos.koperation.func") &&
            !ebpfos::existingKoperationMetadata(*call, "ebpfos.koperation.func") &&
            local != result.end() && local->second && pointerType) {
          uint64_t bytes = std::max(call->getRetDereferenceableBytes(),
                                    call->getRetDereferenceableOrNullBytes());
          auto complete = [&](DIType *outer, DIType *inner) {
            SmallPtrSet<DIType *, 8> seen;
            return outer->getSizeInBits() && outer->getSizeInBits() / 8 <= bytes &&
                outer->getSizeInBits() % 8 == 0 &&
                embeddedObject(outer, inner, 0, zeroBasedSourceArrays(function), seen);
          };
          if (complete(local->second, type)) return;
          if (complete(type, local->second)) {
            local->second = type;
            values[base] = pointerType;
            return;
          }
        }
      }
      auto [previous, fresh] = result.try_emplace(base, type);
      if (!fresh && (!previous->second || !same(previous->second, type))) previous->second = nullptr;
      if (pointerType) {
        auto [previousValue, freshValue] = values.try_emplace(base, pointerType);
        if (!freshValue && (!previousValue->second || !same(previousValue->second, pointerType)))
          previousValue->second = nullptr;
      }
    };
    struct Description {
      Value *value; DILocalVariable *variable; DIExpression *expression;
      bool address; DILocation *location;
    };
    SmallVector<Description, 32> descriptions;
    auto describe = [&](Value *value, DILocalVariable *variable, DIExpression *expression,
                        bool address, DILocation *location) {
      descriptions.push_back({value, variable, expression, address, location});
    };
    for (Instruction &instruction : instructions(function)) {
        if (auto *value = dyn_cast<DbgDeclareInst>(&instruction))
          describe(value->getAddress(), value->getVariable(), value->getExpression(), true, value->getDebugLoc().get());
        else if (auto *value = dyn_cast<DbgAssignIntrinsic>(&instruction)) {
          if (assignedBase(value->getExpression()))
            describe(value->getAddress(), value->getVariable(), value->getAddressExpression(), true, value->getDebugLoc().get());
        } else if (auto *value = dyn_cast<DbgValueInst>(&instruction))
          if (value->getNumVariableLocationOps() == 1)
            describe(value->getValue(), value->getVariable(), value->getExpression(), false, value->getDebugLoc().get());
        for (DPValue &value : instruction.getDbgValueRange()) {
          if (value.isDbgAssign()) {
            if (assignedBase(value.getExpression()))
              describe(value.getAddress(), value.getVariable(), value.getAddressExpression(), true, value.getDebugLoc().get());
          }
          else if (value.getNumVariableLocationOps() == 1)
            describe(value.getVariableLocationOp(0), value.getVariable(), value.getExpression(), value.isDbgDeclare(), value.getDebugLoc().get());
        }
    }
    auto depth = [](DILocation *location) {
      unsigned result = 0;
      for (; location && location->getInlinedAt(); location = location->getInlinedAt()) ++result;
      return result;
    };
    // Parent activations precede deeper inline views regardless of record order.
    std::stable_sort(descriptions.begin(), descriptions.end(), [&](const auto &a, const auto &b) {
      return depth(a.location) < depth(b.location);
    });
    for (const auto &item : descriptions)
      bind(item.value, item.variable, item.expression, item.address, item.location);
    return result;
  }
  static llvm::DIType *pointerField(llvm::DIType *type, uint64_t offset, llvm::ArrayRef<uint64_t> strides,
                                    llvm::SmallPtrSetImpl<llvm::DIType *> &seen) {
    using namespace llvm;
    DIType *original = type;
    type = unqualified(type);
    if (!type || !seen.insert(type).second) return nullptr;
    if (auto *pointer = dyn_cast<DIDerivedType>(type))
      return pointer->getTag() == dwarf::DW_TAG_pointer_type && !offset && strides.empty() &&
          pointer->getSizeInBits() == 64 && !hasSourceTypeQualifiers(pointer->getAnnotations()) ? original : nullptr;
    auto *record = dyn_cast<DICompositeType>(type);
    if (!record || record->isForwardDecl() || hasSourceTypeQualifiers(record->getAnnotations()) ||
        offset > record->getSizeInBits() || 64 > record->getSizeInBits() - offset) return nullptr;
    if (record->getTag() == dwarf::DW_TAG_array_type) {
      auto *element = record->getBaseType();
      auto *physical = unqualified(element);
      uint64_t bits = physical ? physical->getSizeInBits() : 0;
      // A dynamic array index preserves the element's source type, not its
      // bounds. The executable GEP/load still needs the ordinary verifier's
      // range and lifetime proof. Reject partial/mixed element selection.
      if (!bits || offset % bits + 64 > bits) return nullptr;
      for (uint64_t stride : strides) if (stride % bits) return nullptr;
      return pointerField(element, offset % bits, {}, seen);
    }
    if (record->getTag() == dwarf::DW_TAG_union_type) {
      // Const and mutable views of one embedded record can share a union.
      // Describe a pointer slot only when every possible view supplies the
      // same source pointer type there. No active-member choice is inferred.
      DIType *result = nullptr;
      for (DINode *node : record->getElements()) {
        auto *member = dyn_cast<DIDerivedType>(node);
        if (!member || member->getTag() != dwarf::DW_TAG_member) continue;
        uint64_t start = member->getOffsetInBits(), bits = member->getSizeInBits();
        if (member->isBitField() || hasSourceTypeQualifiers(member->getAnnotations()) ||
            offset < start || offset - start > bits || 64 > bits - (offset - start)) return nullptr;
        SmallPtrSet<DIType *, 8> branch;
        branch.insert(seen.begin(), seen.end());
        auto *next = pointerField(member->getBaseType(), offset - start, strides, branch);
        if (!next || (result && !same(result, next))) return nullptr;
        result = next;
      }
      return result;
    }
    if (record->getTag() != dwarf::DW_TAG_structure_type && record->getTag() != dwarf::DW_TAG_class_type)
      return nullptr;
    DIDerivedType *selected = nullptr;
    for (DINode *node : record->getElements()) {
      auto *member = dyn_cast<DIDerivedType>(node);
      if (!member || member->getTag() != dwarf::DW_TAG_member) continue;
      uint64_t start = member->getOffsetInBits(), bits = member->getSizeInBits();
      if (offset < start || offset - start > bits || 64 > bits - (offset - start)) continue;
      if (selected || member->isBitField() || hasSourceTypeQualifiers(member->getAnnotations())) return nullptr;
      selected = member;
    }
    return selected ? pointerField(selected->getBaseType(), offset - selected->getOffsetInBits(), strides, seen) : nullptr;
  }
  // GEP reassociation can address an embedded record's field directly from
  // its parent. Recover only that exact complete subobject at a fixed offset;
  // this supplies representation, not a bound, trust or lifetime fact.
  static bool embeddedObject(llvm::DIType *outer,llvm::DIType *object,uint64_t offset,
                             bool zeroBased,llvm::SmallPtrSetImpl<llvm::DIType *> &seen) {
    using namespace llvm;
    outer=unqualified(outer);object=unqualified(object);
    if(!outer || !object || !seen.insert(outer).second)return false;
    std::set<std::pair<DIType *,DIType *>> pairs;
    if(!offset && sameSourceType(object,outer,pairs,zeroBased,true))return true;
    auto *record=dyn_cast<DICompositeType>(outer);
    uint64_t bits=object->getSizeInBits();
    if(!record || record->isForwardDecl() || hasSourceTypeQualifiers(record->getAnnotations()) || !bits ||
        offset>record->getSizeInBits() || bits>record->getSizeInBits()-offset)return false;
    if(record->getTag()==dwarf::DW_TAG_array_type) {
      auto *element=unqualified(record->getBaseType());
      uint64_t stride=element?element->getSizeInBits():0;
      return stride && embeddedObject(element,object,offset%stride,zeroBased,seen);
    }
    if(record->getTag()!=dwarf::DW_TAG_structure_type && record->getTag()!=dwarf::DW_TAG_class_type)return false;
    DIDerivedType *selected=nullptr;
    for(DINode *node:record->getElements()) {
      auto *member=dyn_cast<DIDerivedType>(node);
      if(!member || member->getTag()!=dwarf::DW_TAG_member)continue;
      uint64_t start=member->getOffsetInBits(),size=member->getSizeInBits();
      if(offset<start || offset-start>size || bits>size-(offset-start))continue;
      if(selected || member->isBitField() || hasSourceTypeQualifiers(member->getAnnotations()))return false;
      selected=member;
    }
    return selected && embeddedObject(selected->getBaseType(),object,
                                      offset-selected->getOffsetInBits(),zeroBased,seen);
  }
  llvm::DIType *loadedType(llvm::Value *value, llvm::SmallPtrSetImpl<llvm::Value *> &active) {
    using namespace llvm;
    if (!value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace() ||
        !active.insert(value).second) return nullptr;
    // Optimized record fields can arrive directly from an ordinary call,
    // without an intervening load. Reuse its exact whole-value C description
    // already accepted by bindings(), not the allocator's opaque prototype.
    // Machine-operation results retain their separate semantic obligations.
    if (auto *call = dyn_cast<CallInst>(value);
        call && !call->isInlineAsm() && !isa<IntrinsicInst>(call) &&
        !call->hasFnAttr("ebpfos.koperation.func") &&
        !ebpfos::existingKoperationMetadata(*call, "ebpfos.koperation.func")) {
      auto &source = bindings(*call->getFunction());
      auto &values = pointerValues[call->getFunction()];
      auto object = source.find(value), pointer = values.find(value);
      DIType *result = object != source.end() && object->second && pointer != values.end()
          ? pointer->second : nullptr;
      active.erase(value);
      return result;
    }
    // A private caller can itself have a promoted pointer formal. Follow its
    // real incoming values rather than assigning its stale enclosing-record
    // prototype to that register. Every non-null leaf must identify the same
    // source pointer; cycles and escaping/private-unknown interfaces fail.
    if (auto *argument = dyn_cast<Argument>(value)) {
      auto *function = argument->getParent();
      auto *scope = function->getSubprogram();
      auto *result = (function->hasLocalLinkage() || (scope && scope->isLocalToUnit()))
          ? incoming(*argument, active) : nullptr;
      active.erase(value);
      return result;
    }
    if (isa<PHINode>(value) || isa<SelectInst>(value)) {
      DIType *type = nullptr;
      SmallVector<Value *, 4> alternatives;
      if (auto *phi = dyn_cast<PHINode>(value))
        alternatives.append(phi->incoming_values().begin(), phi->incoming_values().end());
      else {
        auto *select = cast<SelectInst>(value);
        alternatives.append({select->getTrueValue(), select->getFalseValue()});
      }
      for (Value *incoming : alternatives) {
        // A backedge gives no new type evidence. Every other leaf must agree;
        // a cycle without a known loaded pointer remains unresolved.
        if (active.contains(incoming) || isa<ConstantPointerNull>(incoming)) continue;
        auto *next = loadedType(incoming, active);
        if (!next || (type && !same(type, next))) { type = nullptr; break; }
        type = next;
      }
      active.erase(value);
      return type;
    }
    auto *load = dyn_cast<LoadInst>(value);
    if (!load) { active.erase(value); return nullptr; }
    auto &source = bindings(*load->getFunction());
    Value *base = load->getPointerOperand();
    uint64_t offset = 0;
    MapVector<Value *, APInt> variables;
    while (!source.count(base)) {
      auto *gep = dyn_cast<GEPOperator>(base);
      if (!gep || gep->getPointerAddressSpace()) break;
      APInt constant(64, 0);
      MapVector<Value *, APInt> next;
      if (!gep->collectOffset(module.getDataLayout(), 64, next, constant) ||
          constant.isNegative() || constant.getZExtValue() > UINT64_MAX - offset) {
        active.erase(value); return nullptr;
      }
      offset += constant.getZExtValue();
      for (auto &term : next) {
        auto [entry, fresh] = variables.insert({term.first, term.second});
        if (!fresh) {
          bool overflow = false;
          entry->second = entry->second.sadd_ov(term.second, overflow);
          if (overflow) { active.erase(value); return nullptr; }
        }
      }
      base = gep->getPointerOperand();
    }
    DIType *object = nullptr;
    auto found = source.find(base);
    if (found != source.end()) object = found->second;
    else if (auto *pointer = dyn_cast_or_null<DIDerivedType>(unqualified(loadedType(base, active))))
      if (pointer->getTag() == dwarf::DW_TAG_pointer_type && !hasSourceTypeQualifiers(pointer->getAnnotations()))
        object = pointer->getBaseType();
    SmallVector<uint64_t, 4> strides;
    bool valid = offset <= UINT64_MAX / 8;
    for (auto &term : variables) {
      if (term.second.isZero()) continue;
      if (term.second.isNegative() || term.second.getZExtValue() > UINT64_MAX / 8) { valid = false; break; }
      strides.push_back(term.second.getZExtValue() * 8);
    }
    SmallPtrSet<DIType *, 8> seen;
    DIType *result = valid ? pointerField(object, offset * 8, strides, seen) : nullptr;
    active.erase(value);
    return result;
  }

  llvm::DIType *incoming(llvm::Argument &argument,
                         llvm::SmallPtrSetImpl<llvm::Value *> &active) {
    using namespace llvm;
    auto *function = argument.getParent();
    if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
        module.getDataLayout().getPointerSizeInBits(0) != 64 ||
        module.getDataLayout().isNonIntegralAddressSpace(0)) return nullptr;
    DIType *type = nullptr;
    for (User *user : function->users()) {
      auto *call = dyn_cast<CallInst>(user);
      if (!call || call->getCalledOperand() != function ||
          call->getFunctionType() != function->getFunctionType()) return nullptr;
      Value *value = call->getArgOperand(argument.getArgNo());
      if (isa<ConstantPointerNull>(value)) continue;
      auto *next = loadedType(value, active);
      if (!next || (type && !same(type, next))) return nullptr;
      type = next;
    }
    return type;
  }
public:
  explicit PointerSourceDescriptions(llvm::Module &source) : module(source) {}
  // Recover a loaded pointer's declared source slot, including its qualifiers.
  // This describes representation and layout only, never pointee authority.
  llvm::DIType *loadedPointer(llvm::LoadInst &load) {
    llvm::SmallPtrSet<llvm::Value *,16> active;
    return loadedType(&load,active);
  }
  llvm::DIType *incoming(llvm::Argument &argument) {
    llvm::SmallPtrSet<llvm::Value *, 16> active{&argument};
    return incoming(argument, active);
  }
  bool incomingFieldLoad(llvm::LoadInst &load, llvm::DIType *object,
                         uint64_t byteOffset, llvm::Function &sourceFunction) {
    using namespace llvm;
    if (load.isVolatile() || load.isAtomic()) return false;
    auto &source=bindings(*load.getFunction());Value *base=load.getPointerOperand();
    uint64_t offset=0;
    while (!source.count(base)) {
      auto *gep=dyn_cast<GEPOperator>(base);APInt displacement(64,0);
      if (!gep || gep->getPointerAddressSpace() ||
          !gep->accumulateConstantOffset(module.getDataLayout(),displacement) ||
          displacement.isNegative() || displacement.getZExtValue()>UINT64_MAX-offset)return false;
      offset+=displacement.getZExtValue();base=gep->getPointerOperand();
    }
    auto found=source.find(base);
    SmallPtrSet<DIType *,8> objects;
    return offset>=byteOffset && offset-byteOffset<=UINT64_MAX/8 && found->second &&
        embeddedObject(found->second,object,(offset-byteOffset)*8,
                       zeroBasedSourceArrays(sourceFunction),objects);
  }
  // Read-only Native ABI observation, following values forwarded through
  // private formals. Every leaf must be the same exact source-field load.
  bool forwardedField(llvm::Value *value, llvm::DIType *object,
                      uint64_t byteOffset,
                      llvm::SmallPtrSetImpl<llvm::Value *> &active) {
    using namespace llvm;
    if (!active.insert(value).second) return false;
    bool result=false;
    if (auto *load=dyn_cast<LoadInst>(value))
      result=incomingFieldLoad(*load,object,byteOffset,*load->getFunction());
    else if (auto *argument=dyn_cast<Argument>(value)) {
      auto *function=argument->getParent();auto *scope=function->getSubprogram();
      result=(function->hasLocalLinkage() || (scope && scope->isLocalToUnit())) &&
          !function->use_empty();
      for (User *user:function->users()) {
        auto *call=dyn_cast<CallInst>(user);
        if (!call || call->getCalledOperand()!=function ||
            call->getFunctionType()!=function->getFunctionType() ||
            !forwardedField(call->getArgOperand(argument->getArgNo()),object,byteOffset,active)) {
          result=false;break;
        }
      }
    }
    active.erase(value);return result;
  }
  // Stronger than a pointee description: every physical input must be an
  // actual load of this exact enclosing source record and byte offset. This
  // is used when exporting an argument-promoted native body. Equal pointer
  // types alone cannot distinguish two fields of the same type.
  llvm::DIType *incomingField(llvm::Argument &argument, llvm::DIType *object,
                              uint64_t byteOffset) {
    using namespace llvm;
    auto *function=argument.getParent();auto *scope=function->getSubprogram();
    if ((!function->hasLocalLinkage() && (!scope || !scope->isLocalToUnit())) ||
        !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
        module.getDataLayout().getPointerSizeInBits(0)!=64 ||
        module.getDataLayout().isNonIntegralAddressSpace(0) ||
        byteOffset>UINT64_MAX/8 || function->use_empty())return nullptr;
    SmallPtrSet<DIType *,8> seen;
    DIType *field=pointerField(object,byteOffset*8,{},seen);
    if (!field)return nullptr;
    for (User *user:function->users()) {
      auto *call=dyn_cast<CallInst>(user);
      if (!call || call->getCalledOperand()!=function ||
          call->getFunctionType()!=function->getFunctionType())return nullptr;
      auto *load=dyn_cast<LoadInst>(call->getArgOperand(argument.getArgNo()));
      if (!load || !incomingFieldLoad(*load,object,byteOffset,*function))return nullptr;
    }
    return field;
  }
};
} // namespace component_link
