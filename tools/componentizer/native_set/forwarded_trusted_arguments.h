// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image_types.h"
#include "../btf_object_layout.h"
#include "../idioms/object_writes.h"
#include "../idioms/checked_pointer_reads.h"
#include "call_witness.h"
#include "llvm/IR/DebugProgramInstruction.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include <set>

namespace ebpfos::native_set {
// Native arguments have independent contracts. A size/address/reference tag
// on another formal must not erase this formal's nominal object obligation.
// Function-wide and unknown annotations remain conservative; each actual
// native call still checks every original argument contract.
inline bool nativeParameterHasContracts(ImageTypes &types,unsigned function,
                                        unsigned prototype,unsigned argument) {
  auto *native=types.image.type(function),*signature=types.image.type(prototype);
  if(!native || !btf_is_func(native) || native->type!=prototype ||
      !signature || !btf_is_func_proto(signature) || argument>=btf_vlen(signature))return true;
  for(unsigned target:{function,prototype}) {
    auto found=types.image.storageDeclTags.find(target);
    if(found==types.image.storageDeclTags.end())continue;
    for(auto [flag,index,name]:found->second) {
      if(flag)return true;
      if(index>=0) {
        if(unsigned(index)>=btf_vlen(signature) || unsigned(index)==argument)return true;
        continue;
      }
      llvm::StringRef tag(name);
      if(index!=-1 || (tag!="bpf_kfunc" &&
          !tag.starts_with("context_acquire:") && !tag.starts_with("context_release:") &&
          !tag.starts_with("context_try_acquire:")))return true;
    }
  }
  return false;
}
// Only an ordinary erased C pointer can acquire a checked consumer's nominal
// interface without retargeting source field offsets. Qualifiers and source
// pointer tags keep their separate contracts.
inline bool erasedObjectPointer(llvm::DIType *source) {
  using namespace llvm;
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(source)) {
    if(alias->getTag()!=dwarf::DW_TAG_typedef)break;
    if(!alias->getAnnotations().empty())return false;
    source=alias->getBaseType();
  }
  auto *pointer=dyn_cast_or_null<DIDerivedType>(source);
  return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
      pointer->getSizeInBits()==64 && !pointer->getBaseType() &&
      !pointer->getDWARFAddressSpace() && pointer->getAnnotations().empty();
}
// A void source formal can be cast to a complete object inside its body.
// Keep an actual, whole-value source debug assignment as the layout witness;
// neither a GEP spelling nor the native consumer's demand supplies that layout.
// This only narrows the checked global-call interface. It grants no capability
// to an incoming value and leaves every load/store and native call unchanged.
inline llvm::DIType *erasedObjectSourceLayout(llvm::Argument &argument,
                                             ImageTypes &types,unsigned native) {
  using namespace llvm;
  auto *scope=argument.getParent()->getSubprogram();
  DIType *result=nullptr;bool conflict=false;
  auto observe=[&](Value *value,DILocalVariable *variable,DIExpression *expression,
                    DILocation *location) {
    if(value!=&argument || variable->getArg() || expression->getNumElements())return;
    auto *sourceScope=variable->getScope()->getSubprogram();
    if(sourceScope!=scope) {
      // An inline cast is a witness only at its actual source scope and with
      // a complete inline-location chain back to this executable body.
      if(!location || location->getScope()->getSubprogram()!=sourceScope)return;
      auto *outer=location;
      while(outer->getInlinedAt())outer=outer->getInlinedAt();
      if(outer->getScope()->getSubprogram()!=scope)return;
    }
    auto *source=variable->getType();
    if(erasedObjectPointer(source))return;
    // All other same-value source descriptions must agree. Unrelated inline
    // scopes, fragments and loaded aliases cannot establish this layout.
    if(!variable->getAnnotations().empty() ||
        !objectParameterLayout(types,native,source)) {conflict=true;return;}
    if(!result)result=source;
  };
  for(Instruction &instruction:instructions(*argument.getParent())) {
    if(auto *value=dyn_cast<DbgValueInst>(&instruction);
        value && value->getNumVariableLocationOps()==1)
      observe(value->getValue(),value->getVariable(),value->getExpression(),value->getDebugLoc().get());
    for(DPValue &value:instruction.getDbgValueRange())
      if(value.isDbgValue() && value.getNumVariableLocationOps()==1)
        observe(value.getValue(),value.getVariable(),value.getExpression(),value.getDebugLoc().get());
  }
  return conflict ? nullptr : result;
}
// A pointer-bearing record cannot use the native scalar-memory alternative.
// Retaining a source non-null fact must not force a plain scalar buffer into
// a trusted-object interface that its native consumer did not require.
inline bool nativeStorageHasPointer(ImageTypes &types,unsigned object) {
  llvm::SmallVector<unsigned,16> pending{object};std::set<unsigned> seen;
  while(!pending.empty()) {
    unsigned id=types.image.strip(pending.pop_back_val());
    if(!id || !seen.insert(id).second)continue;
    auto *record=types.image.type(id);if(!record)return false;
    if(btf_is_ptr(record))return true;
    if(btf_is_struct(record) || btf_is_union(record))
      for(unsigned i=0;i<btf_vlen(record);++i)pending.push_back(btf_members(record)[i].type);
    else if(btf_is_array(record))pending.push_back(btf_array(record)->type);
  }
  return false;
}
inline bool nativeRecordHasPointer(ImageTypes &types,unsigned pointer) {
  auto *type=types.image.type(types.image.strip(pointer));
  return type && btf_is_ptr(type) && nativeStorageHasPointer(types,type->type);
}
// A constant member address retains its enclosing source allocation. A
// scalar-only native consumer can impose that allocation requirement through
// pointer-free union storage, without choosing an active arm or granting
// loaded-pointer facts. Every union alternative must be pointer-free;
// pointer-bearing consumers keep the ordinary struct-only walk.
inline bool embeddedStructAtOffset(ImageTypes &types,unsigned object,
                                   unsigned member,uint64_t offset,bool scalarStorage=false) {
  std::set<std::pair<unsigned,uint64_t>> seen;
  llvm::SmallVector<std::pair<unsigned,uint64_t>,8> pending{{object,offset}};
  while(!pending.empty()) {
    auto [object,offset]=pending.pop_back_val();
    if(!seen.insert({object,offset}).second)continue;
    auto *record=types.image.type(object);
    if(!record || (!btf_is_struct(record) && !(scalarStorage && btf_is_union(record))) ||
        offset>=record->size)continue;
    if(btf_is_union(record) && nativeStorageHasPointer(types,object))continue;
    if(!offset && object==member)return true;
    llvm::SmallVector<std::pair<unsigned,uint64_t>,4> children;
    unsigned covering=0;
    for(unsigned i=0;i<btf_vlen(record);++i) {
      auto field=btf_members(record)[i];
      uint64_t bits=btf_member_bit_offset(record,i);
      if(bits%8 || btf_member_bitfield_size(record,i))continue;
      int64_t size=btf__resolve_size(types.image.data,field.type);
      if(size<=0 || offset<bits/8 || offset-bits/8>=uint64_t(size))continue;
      ++covering;
      unsigned id=field.type;
      while(id && btf_is_typedef(types.image.type(id)))id=types.image.type(id)->type;
      auto *child=types.image.type(id);
      if(!child || (!btf_is_struct(child) && !(scalarStorage && btf_is_union(child))))continue;
      children.push_back({id,offset-bits/8});
    }
    if(btf_is_struct(record) && covering!=1)continue;
    pending.append(children.begin(),children.end());
  }
  return false;
}
// A required native object argument is also a precondition of a compiled
// forwarder. Every ordinary BPF caller must satisfy that object requirement;
// no arbitrary source address becomes trusted. Mandatory source accesses can
// expose the needed object type without proving the input non-NULL. Checked
// source facts retain their non-null interface; otherwise incoming pointers
// remain nullable and the normal checked-use pass guards required uses.
// Closed forwarding under a source NULL check retains that existing branch.
// Field reloads, integer addresses and scoped lifetimes do not become trusted.
template<class CompletePointer>
inline unsigned describeForwardedTrustedArguments(llvm::Module &module,
    ImageTypes &types, CompletePointer completePointer,bool erasedOnly=false) {
  using namespace llvm;
  std::map<Function *,std::map<unsigned,unsigned>> required;
  std::map<Function *,std::set<unsigned>> nullable;
  std::map<Function *,std::map<unsigned,uint64_t>> interiorOffsets;
  for(Function &function:module) {
    auto *record=function.getMetadata("ebpfos.native.entry");
    if(!function.isDeclaration() || function.isVarArg() || function.getSection()!=".ksyms" ||
        !record || record->getNumOperands()!=4)continue;
    auto *name=dyn_cast<MDString>(record->getOperand(1));
    auto *id=mdconst::dyn_extract<ConstantInt>(record->getOperand(2));
    auto *protoId=mdconst::dyn_extract<ConstantInt>(record->getOperand(3));
    auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
    if(!name || name->getString()!=function.getName() || !id || !protoId ||
        ids.size()!=1 || id->getZExtValue()!=ids[0])continue;
    auto *native=types.image.type(ids[0]);
    auto *proto=types.image.type(native->type);
    if(protoId->getZExtValue()!=native->type || !btf_is_func_proto(proto) ||
        btf_vlen(proto)!=function.arg_size())continue;
    for(unsigned i=0;i<btf_vlen(proto);++i) {
      // A size contract describes the immediately preceding buffer, not
      // every pointer in the prototype. Mixed object/packet interfaces still
      // require the other native objects at each compiled caller. Keep the
      // sized buffer's ordinary checked memory role, even for record storage.
      if(i+1<btf_vlen(proto) &&
          StringRef(btf__name_by_offset(types.image.data,
              btf_params(proto)[i+1].name_off)).ends_with("__sz"))continue;
      StringRef argumentName=btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off);
      if(argumentName.ends_with("__nullable") || argumentName.ends_with("__opt"))continue;
      auto *pointer=types.image.type(types.image.strip(btf_params(proto)[i].type));
      auto *object=pointer && btf_is_ptr(pointer) ? types.image.type(types.image.strip(pointer->type)) : nullptr;
      if(!function.getArg(i)->getType()->isPointerTy() ||
          function.getArg(i)->getType()->getPointerAddressSpace() || !object ||
          !btf_is_struct(object) || !object->size)continue;
      bool tagged=false;
      // Parameter contracts need their own composition. Do not infer through
      // a declaration with any non-registration tag or qualified pointee.
      unsigned raw=btf_params(proto)[i].type;
      while(raw) {
        auto *type=types.image.type(raw);
        if(btf_is_type_tag(type)){tagged=true;break;}
        if(btf_is_ptr(type) || btf_is_const(type) || btf_is_volatile(type) ||
            btf_is_restrict(type) || btf_is_typedef(type))raw=type->type;
        else break;
      }
      if(!nativeParameterHasContracts(types,ids[0],native->type,i) && !tagged)
        required[&function][i]=btf_params(proto)[i].type;
    }
  }
  // A linked compiled global is checked against its own emitted argument
  // contract too. Compose that requirement before inspecting its callers;
  // matching pointer registers alone do not carry a callee's trust role.
  // A fixed interior contract names the complete enclosing object. Compose
  // it with the caller's actual constant source offset below, after the real
  // compiled consumer definition is available.
  // Reference, context, address-space and other contracts stay separate.
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(function.isDeclaration() || function.hasLocalLinkage() || function.isVarArg() ||
        function.hasFnAttribute("ebpfos.scalar-tail") || !scope || !scope->getType())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)continue;
    for(Argument &argument:function.args()) {
      unsigned index=argument.getArgNo();
      if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
          argument.hasByValAttr() || argument.hasStructRetAttr() || argument.hasInAllocaAttr() ||
          argument.hasPreallocatedAttr())continue;
      auto *source=dyn_cast_or_null<DIType>(signature[index+1]);
      bool trusted=false,mayNull=false,valid=true,seen=false,hasOffset=false;
      uint64_t interior=0;
      for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
        if(variable->getScope()==scope && variable->getArg()==index+1) {
          seen=true;valid &= variable->getType()==source;
          if(variable->getAnnotations().empty()) {valid=false;continue;}
          bool localTrusted=false;
          for(Metadata *annotation:variable->getAnnotations()->operands()) {
            auto *pair=dyn_cast<MDTuple>(annotation);
            auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)):nullptr;
            auto *value=kind ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
            if(!kind || !value || kind->getString()!="btf_decl_tag") {valid=false;break;}
            if(value->getString()=="arg:trusted")localTrusted=true;
            else if(value->getString()=="arg:nullable")mayNull=true;
            else if(StringRef text=value->getString();text.consume_front("arg:offset:")) {
              if(hasOffset || text.getAsInteger(10,interior) || interior>INT32_MAX)valid=false;
              hasOffset=true;
            } else valid=false;
          }
          trusted |= localTrusted;valid &= localTrusted;
        }
      unsigned type=seen && trusted && valid && source ? objectParameterPointer(types,source):0;
      auto *pointer=types.image.type(types.image.strip(type));
      auto *object=pointer && btf_is_ptr(pointer) ? types.image.type(types.image.strip(pointer->type)):nullptr;
      if(!object || !btf_is_struct(object) || !object->size ||
          (hasOffset && (mayNull || interior>=object->size)) ||
          !objectParameterLayout(types,type,source))continue;
      required[&function][index]=type;
      if(hasOffset)interiorOffsets[&function][index]=interior;
      if(mayNull)nullable[&function].insert(index);
    }
  }
  // Registration markers are intentionally not argument annotations.
  // Propagate only requirements actually emitted below, keeping source tags
  // intact and refusing ambiguous or incomplete source record descriptions.
  unsigned count=0;bool changed=true;
  while(changed) {
    changed=false;
    for(Function &function:module) {
      auto *scope=function.getSubprogram();
      if(function.isDeclaration() || function.hasLocalLinkage() || function.isVarArg() ||
          !scope || !scope->getType() || (!erasedOnly && function.arg_size()>5))continue;
      auto signature=scope->getType()->getTypeArray();
      if(signature.size()!=function.arg_size()+1)continue;
      std::map<unsigned,unsigned> selected;
      std::set<unsigned> selectedNullable;
      auto enclosingParameter=[&](unsigned consumer,DIType *source,uint64_t offset)->unsigned {
        auto *pointer=dyn_cast_or_null<DIDerivedType>(source);
        if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
            pointer->getSizeInBits()!=types.layout.getPointerSizeInBits(0))return 0;
        DIType *target=pointer->getBaseType();
        while(auto *alias=dyn_cast_or_null<DIDerivedType>(target)) {
          if(alias->getTag()!=dwarf::DW_TAG_typedef)return 0;
          target=alias->getBaseType();
        }
        auto *record=dyn_cast_or_null<DICompositeType>(target);
        auto *nativePointer=types.image.type(types.image.strip(consumer));
        if(!record || record->isForwardDecl() ||
            record->getTag()!=dwarf::DW_TAG_structure_type ||
            !nativePointer || !btf_is_ptr(nativePointer))return 0;
        unsigned member=types.image.strip(nativePointer->type),result=0,resultObject=0;
        for(unsigned enclosing:types.image.find(BTF_KIND_STRUCT,record->getName())) {
          if(!embeddedStructAtOffset(types,enclosing,member,offset,
                !nativeRecordHasPointer(types,consumer)))continue;
          auto found=types.recordPointers.find(enclosing);
          if(found==types.recordPointers.end())continue;
          for(unsigned candidate:found->second) {
            // The source formal is an ordinary pointer. Other image
            // pointers to this record may carry RCU, per-CPU or qualifiers;
            // they cannot describe this enclosing argument.
            auto *pointerType=types.image.type(types.image.strip(candidate));
            if(!pointerType || !btf_is_ptr(pointerType))continue;
            unsigned pointee=pointerType->type;
            while(pointee && btf_is_typedef(types.image.type(pointee)))
              pointee=types.image.type(pointee)->type;
            if(pointee!=enclosing || !objectParameterLayout(types,candidate,source))continue;
            // Distinct pointer IDs can spell T * and typedef_T * for the
            // same exact enclosing record. Both passed the qualifier and
            // full source-layout checks above. These are one allocation
            // requirement; different enclosing record IDs remain ambiguous.
            if(result && resultObject!=enclosing)return 0;
            if(!result)result=candidate;
            resultObject=enclosing;
          }
        }
        return result;
      };
      auto inferredNominalObject=[&](unsigned index) {
        auto *source=dyn_cast_or_null<DIType>(signature[index+1]);
        auto attributes=function.getAttributes();
        if(!attributes.hasParamAttr(index,"ebpfos.inferred.read.object"))return false;
        if(nativeRecordHasPointer(types,objectParameterPointer(types,source)))return true;
        // A pointer-free record may already have a nominal read interface.
        // Compose its consumer's object requirement even after another call
        // or on a conditional path. A retained byte-window role still takes
        // precedence for scalar buffers; only a selected typed interface with
        // no such memory role qualifies here. This adds a caller obligation,
        // never trust to an arbitrary incoming address or loaded field.
        return attributes.hasParamAttr(index,"ebpfos.typed.object") &&
            !attributes.hasParamAttr(index,"ebpfos.required.memory.extent") &&
            !attributes.hasParamAttr(index,"ebpfos.record.writer.extent") &&
            !attributes.hasParamAttr(index,"ebpfos.enclosing.writer.extent");
      };
      auto select=[&](unsigned index,unsigned type,bool mayNull,uint64_t offset=0) {
        // A pointer-free native consumer accepts the existing checked byte
        // window. Requiring a trusted enclosing object would unnecessarily
        // reject valid bounded-memory callers of a compiled writer. An
        // inferred nominal read interface has already selected a typed
        // object instead of that byte window. Its retained extent does not
        // satisfy a native consumer's trust requirement; compose the checked
        // object requirement below, without changing explicit contracts.
        auto attributes=function.getAttributes();
        if(!nativeRecordHasPointer(types,type) &&
            !inferredNominalObject(index) &&
            (attributes.hasParamAttr(index,"ebpfos.required.memory.extent") ||
             attributes.hasParamAttr(index,"ebpfos.record.writer.extent") ||
             attributes.hasParamAttr(index,"ebpfos.enclosing.writer.extent")))return;
        auto *source=dyn_cast_or_null<DIType>(signature[index+1]);
        // A consumer may receive an embedded member at a checked fixed
        // offset. Its different pointee cannot replace the enclosing source
        // parameter description or conflict with a matching whole-object
        // consumer. The verifier still checks that member at the native call.
        if(!source)return;
        bool erased=erasedObjectPointer(source) && nativeRecordHasPointer(types,type);
        if(erasedOnly && !erased)return;
        if(offset || (!erased && !(objectParameterLayout(types,type,source) || types.describesParameter(type,source)))) {
          type=enclosingParameter(type,source,offset);
          if(!type)return;
        }
        // Forwarding imposes a type/lifetime requirement at every caller;
        // a consumer's demand does not prove this input non-NULL. Preserve
        // checked source facts, otherwise the normal NULL-use pass checks
        // each unproved required use instead of guessing a live object.
        if(!ebpfos::provenNonnullObjectInput(*function.getArg(index)))mayNull=true;
        auto [old,inserted]=selected.emplace(index,type);
        if(!inserted && !types.equivalent(old->second,type))old->second=0;
        if(inserted && mayNull)selectedNullable.insert(index);
        if(!mayNull)selectedNullable.erase(index);
      };
      auto sourceRequiresObject=[&](Argument *argument) {
        // Optimization-only attributes do not establish a checked incoming
        // interface. A mandatory source access below can require a valid
        // object; conditional forwarding alone cannot do so.
        // An existing BTF non-null contract is checked at every global call,
        // so a conditional native consumer may compose its object requirement
        // with that precondition without deriving a fact from LLVM attributes.
        for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node)) {
          if(variable->getScope()!=scope || variable->getArg()!=argument->getArgNo()+1 ||
              variable->getType()!=signature[argument->getArgNo()+1] ||
              variable->getAnnotations().empty())continue;
          bool nonnull=true;
          for(Metadata *annotation:variable->getAnnotations()->operands()) {
            auto *pair=dyn_cast<MDTuple>(annotation);
            auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)) : nullptr;
            auto *value=kind ? dyn_cast<MDString>(pair->getOperand(1)) : nullptr;
            nonnull &= kind && value && kind->getString()=="btf_decl_tag" &&
                value->getString()=="arg:nonnull";
          }
          if(nonnull)return true;
        }
        for(Instruction &instruction:function.getEntryBlock()) {
          Value *address=nullptr;
          if(auto *load=dyn_cast<LoadInst>(&instruction))address=load->getPointerOperand();
          if(auto *store=dyn_cast<StoreInst>(&instruction))address=store->getPointerOperand();
          while(auto *gep=dyn_cast_or_null<GEPOperator>(address)) {
            APInt offset(types.layout.getIndexTypeSizeInBits(gep->getType()),0);
            if(!gep->accumulateConstantOffset(types.layout,offset)){address=nullptr;break;}
            address=gep->getPointerOperand();
          }
          if(address==argument)return true;
          if(isa<CallBase>(instruction) && !isa<DbgInfoIntrinsic>(instruction))break;
        }
        // A preceding call can terminate, but every normal returning path may
        // still require this same object. Reuse that source demand proof;
        // it supplies no incoming non-NULL fact. Existing writable-memory
        // roles keep their ordinary buffer interface.
        auto attrs=function.getAttributes();
        if(attrs.hasParamAttr(argument->getArgNo(),"ebpfos.record.writer.extent") ||
            attrs.hasParamAttr(argument->getArgNo(),"ebpfos.enclosing.writer.extent"))return false;
        DIType *source=dyn_cast_or_null<DIType>(signature[argument->getArgNo()+1]);
        while(auto *alias=dyn_cast_or_null<DIDerivedType>(source)) {
          if(alias->getTag()!=dwarf::DW_TAG_typedef)break;
          source=alias->getBaseType();
        }
        auto *pointer=dyn_cast_or_null<DIDerivedType>(source);
        // Typedefs/qualifiers on the pointee do not change its physical extent.
        DIType *object=pointer ? pointer->getBaseType() : nullptr;
        while(auto *alias=dyn_cast_or_null<DIDerivedType>(object)) {
          if(alias->getTag()!=dwarf::DW_TAG_typedef && alias->getTag()!=dwarf::DW_TAG_const_type &&
              alias->getTag()!=dwarf::DW_TAG_volatile_type && alias->getTag()!=dwarf::DW_TAG_restrict_type)break;
          object=alias->getBaseType();
        }
        auto *record=dyn_cast_or_null<DICompositeType>(object);
        return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
            !pointer->getDWARFAddressSpace() && record && !record->isForwardDecl() &&
            record->getTag()==dwarf::DW_TAG_structure_type && record->getSizeInBits() &&
            !(record->getSizeInBits()%8) &&
            ebpfos::requiresIncomingMemoryObject(*argument,record->getSizeInBits()/8);
      };
      // Source casts impose checked nominal caller preconditions even when
      // the native consumer sees only a field loaded from the cast object.
      for(Argument &argument:function.args()) {
        if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
            !erasedObjectPointer(dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1])))continue;
        // A source cast does not require trust when every resulting address
        // stays in the existing closed read/representation graph. Keep that
        // graph available to ordinary read outlining and address-word
        // lowering; no loaded bits acquire a pointer capability. A native
        // object consumer, write or escape fails this complete use proof and
        // retains the checked nominal requirement below.
        SmallVector<LoadInst *,8> reads;
        if(ebpfos::chainReads(argument,function,reads,true,true))continue;
        std::set<unsigned> candidates;
        auto observe=[&](Value *value,DILocalVariable *variable,DIExpression *expression) {
          if(value!=&argument || variable->getArg() || expression->getNumElements())return;
          unsigned type=objectParameterPointer(types,variable->getType()),raw=type;
          while(raw && btf_is_typedef(types.image.type(raw)))raw=types.image.type(raw)->type;
          auto *pointer=types.image.type(raw);
          raw=pointer && btf_is_ptr(pointer) ? pointer->type:0;
          while(raw && btf_is_typedef(types.image.type(raw)))raw=types.image.type(raw)->type;
          // A cast supplies an ordinary object layout, never a user/RCU/
          // per-CPU address-space contract or a new pointee qualifier.
          auto *object=types.image.type(raw);
          if(object && btf_is_struct(object) && nativeRecordHasPointer(types,type))
            candidates.insert(type);
        };
        for(Instruction &instruction:instructions(function)) {
          if(auto *value=dyn_cast<DbgValueInst>(&instruction);value && value->getNumVariableLocationOps()==1)
            observe(value->getValue(),value->getVariable(),value->getExpression());
          for(DPValue &value:instruction.getDbgValueRange())
            if(value.isDbgValue() && value.getNumVariableLocationOps()==1)
              observe(value.getValue(),value.getVariable(),value.getExpression());
        }
        for(unsigned type:candidates)if(erasedObjectSourceLayout(argument,types,type))
          select(argument.getArgNo(),type,true);
      }
      for(Instruction &instruction:instructions(function)) {
        auto *call=dyn_cast<CallInst>(&instruction);
        auto *callee=call ? call->getCalledFunction() : nullptr;
        auto found=required.find(callee);
        if(!call || found==required.end() || call->isMustTailCall() ||
            call->hasOperandBundles() || call->getFunctionType()!=callee->getFunctionType() ||
            call->getCallingConv()!=callee->getCallingConv())continue;
        // A source alias and its declaration can retain different source
        // binding names for the same checked image function/prototype.
        // Reuse import validation rather than comparing metadata identity.
        if(callee->isDeclaration() && !checkedNativeCall(*call))continue;
        for(auto [i,nativeType]:found->second) {
          Value *value=call->getArgOperand(i);APInt offset(64,0);bool exact=true;
          while(auto *gep=dyn_cast<GEPOperator>(value)) {
            APInt part(64,0);bool overflow=false;
            if(gep->getPointerAddressSpace() ||
                !gep->accumulateConstantOffset(types.layout,part)) {exact=false;break;}
            offset=offset.sadd_ov(part,overflow);
            if(overflow) {exact=false;break;}
            value=gep->getPointerOperand();
          }
          auto *argument=exact && !offset.isNegative() && offset.isIntN(31) ? dyn_cast<Argument>(value) : nullptr;
          uint64_t interior=interiorOffsets[callee][i];
          // A pointer-bearing native consumer cannot accept byte memory on
          // any path. Propagate its exact object requirement even when the
          // call is conditional. This is a nullable checked precondition at
          // every compiled caller, never a source non-NULL or lifetime fact;
          // all original uses and native argument checks remain unchanged.
          if(argument && offset.getZExtValue()>=interior && argument->getParent()==&function &&
              argument->getType()->isPointerTy() && !argument->getType()->getPointerAddressSpace() &&
              (call->getParent()==&function.getEntryBlock() || sourceRequiresObject(argument) ||
               inferredNominalObject(argument->getArgNo()) ||
               nativeRecordHasPointer(types,nativeType)))
          {
            select(argument->getArgNo(),nativeType,
                offset.isZero() && nullable[callee].count(i),offset.getZExtValue()-interior);
          }
        }
      }
      DominatorTree dominance(function);
      auto nullComparison=[](User *user,Argument *argument)->ICmpInst * {
        auto *compare=dyn_cast<ICmpInst>(user);
        if(!compare || !compare->isEquality())return nullptr;
        for(unsigned i=0;i<2;++i)
          if(compare->getOperand(i)==argument && isa<ConstantPointerNull>(compare->getOperand(1-i)))return compare;
        return nullptr;
      };
      // A nullable object may have ordinary source accesses as well as native
      // forwarding. Every access and required non-null call must follow the
      // source's non-null edge. This describes the incoming object only;
      // loaded pointers gain no capability; saved values keep store checks.
      for(Argument &argument:function.args()) {
        if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
            selected.count(argument.getArgNo()))continue;
        unsigned type=0;bool valid=true,observed=false;
        auto guarded=[&](Instruction *instruction) {
          // Share the source-edge proof with checked uses, including a
          // combined NULL/address-equality condition. Neither LLVM nonnull
          // attributes nor another pointer's value establish this edge.
          return ebpfos::image_nonnull_detail::sourceNonnullByBranch(
              &argument,*instruction,dominance);
        };
        SmallVector<Value *,8> pending{&argument};SmallPtrSet<Value *,16> seen;
        while(valid && !pending.empty()) {
         Value *value=pending.pop_back_val();
         if(!seen.insert(value).second)continue;
         for(User *user:value->users()) {
          if(isa<DbgInfoIntrinsic>(user) || (value==&argument && nullComparison(user,&argument)))continue;
          // Address equality observes the pointer without publishing it or
          // deriving an object capability from the other operand. The source
          // comparison stays; the incoming object requirement is checked at
          // every caller independently of its result.
          if(auto *compare=dyn_cast<ICmpInst>(user);compare && compare->isEquality() &&
              compare->getOperand(0)->getType()->isPointerTy() &&
              compare->getOperand(0)->getType()==compare->getOperand(1)->getType())continue;
          if(auto *gep=dyn_cast<GetElementPtrInst>(user)) {
            APInt offset(types.layout.getIndexTypeSizeInBits(gep->getType()),0);
            if(gep->getPointerOperand()!=value || gep->getPointerAddressSpace() ||
                !gep->accumulateConstantOffset(types.layout,offset) || offset.isNegative()) {valid=false;break;}
            pending.push_back(gep);continue;
          }
          if(auto *load=dyn_cast<LoadInst>(user)) {
            if(load->getPointerOperand()==value && guarded(load))continue;
            valid=false;break;
          }
          if(auto *store=dyn_cast<StoreInst>(user)) {
            // Saving the address imposes no pointee access or non-NULL
            // requirement. Native consumers below still need the source's
            // non-NULL edge; the ordinary verifier independently checks this
            // store's destination, value, address space and lifetime.
            if(store->getValueOperand()==value && store->getPointerOperand()!=value)continue;
            if(store->getPointerOperand()==value && store->getValueOperand()!=value && guarded(store))continue;
            valid=false;break;
          }
          if(auto *set=dyn_cast<MemSetInst>(user)) {
            if(set->getDest()==value && guarded(set))continue;
            valid=false;break;
          }
          auto *call=dyn_cast<CallInst>(user);
          auto *callee=call ? call->getCalledFunction() : nullptr;
          auto contract=required.find(callee);
          if(!call || contract==required.end() || call->getCalledOperand()==&argument ||
              call->isMustTailCall() || call->hasOperandBundles() ||
              call->getFunctionType()!=callee->getFunctionType() ||
              call->getCallingConv()!=callee->getCallingConv() ||
              (callee->isDeclaration() && !checkedNativeCall(*call))) {
            valid=false;break;
          }
          for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==value) {
            auto found=contract->second.find(i);
            // A further ordinary void-pointer input adds no object contract.
            // Its actual native prototype/call is still checked, and its use
            // must follow the same source NULL edge. Never apply this to an
            // unregistered declaration, a typed/qualified input or a reload.
            if(found==contract->second.end()) {
              auto *native=callee->getMetadata("ebpfos.native.entry");
              auto *protoId=native && native->getNumOperands()==4 ?
                  mdconst::dyn_extract<ConstantInt>(native->getOperand(3)) : nullptr;
              auto *proto=protoId ? types.image.type(protoId->getZExtValue()) : nullptr;
              auto *pointer=proto && btf_is_func_proto(proto) && i<btf_vlen(proto) ?
                  types.image.type(types.image.strip(btf_params(proto)[i].type)) : nullptr;
              if(value==&argument && pointer && btf_is_ptr(pointer) &&
                  !pointer->type && guarded(call))continue;
              valid=false;break;
            }
            unsigned incoming=found->second;
            uint64_t interior=interiorOffsets[callee][i];
            if(value!=&argument || interior) {
              int64_t offset=0;
              auto *base=GetPointerBaseWithConstantOffset(value,offset,types.layout);
              auto *source=dyn_cast_or_null<DIType>(signature[argument.getArgNo()+1]);
              // The callee's offset is relative to its complete object, not
              // another embedded member. Subtract it from the actual source
              // GEP before reusing the enclosing-layout proof. No loaded or
              // integer-derived value supplies an incoming object requirement.
              if(base!=&argument || offset<0 || uint64_t(offset)<interior) {valid=false;break;}
              uint64_t remaining=uint64_t(offset)-interior;
              if(remaining && !(incoming=enclosingParameter(incoming,source,remaining))) {valid=false;break;}
            }
            if(type && !types.equivalent(type,incoming)) {valid=false;break;}
            type=incoming;observed=true;
            if(!nullable[callee].count(i) && !guarded(call)){valid=false;break;}
          }
          if(!valid)break;
         }
        }
        if(valid && observed && type)select(argument.getArgNo(),type,true);
      }
      DenseMap<DILocalVariable *,DILocalVariable *> replacements;
      SmallVector<Metadata *,8> described(signature.begin(),signature.end());
      for(const auto &selection:selected) {
        unsigned index=selection.first,nativeType=selection.second;
        if(required[&function].count(index))continue;
        auto *source=dyn_cast_or_null<DIType>(signature[index+1]);
        unsigned id=nativeType;
        if(!id)continue;
        auto *pointer=id ? types.image.type(types.image.strip(id)) : nullptr;
        auto *object=pointer && btf_is_ptr(pointer) ? types.image.type(types.image.strip(pointer->type)) : nullptr;
        bool addressOnly=all_of(function.getArg(index)->users(),[&](User *user) {
          if(isa<DbgInfoIntrinsic>(user))return true;
          if(nullComparison(user,function.getArg(index)))return true;
          // Saving the address embeds no offsets from its incomplete source
          // pointee. The store itself still checks its destination, stored
          // value, address space and lifetime in the ordinary verifier.
          if(auto *store=dyn_cast<StoreInst>(user))
            return store->getValueOperand()==function.getArg(index) &&
                store->getPointerOperand()!=function.getArg(index);
          auto *call=dyn_cast<CallInst>(user);
          auto *callee=call ? call->getCalledFunction() : nullptr;
          auto contract=required.find(callee);
          if(!call || contract==required.end() || call->getCalledOperand()==function.getArg(index) ||
              call->isMustTailCall() || call->hasOperandBundles() ||
              call->getFunctionType()!=callee->getFunctionType() ||
              call->getCallingConv()!=callee->getCallingConv())return false;
          bool observed=false;
          for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==function.getArg(index)) {
            auto found=contract->second.find(i);
            if(found==contract->second.end() || interiorOffsets[callee][i] ||
                !types.equivalent(found->second,id))return false;
            observed=true;
          }
          return observed;
        });
        DIType *erasedLayout=erasedObjectPointer(source) ?
            erasedObjectSourceLayout(*function.getArg(index),types,id) : nullptr;
        if(!object || !btf_is_struct(object) || !object->size || !source ||
            !(objectParameterLayout(types,id,source) || erasedLayout ||
              (addressOnly && (types.describesParameter(id,source) ||
               (erasedObjectPointer(source) && nativeRecordHasPointer(types,id))))))continue;
        SmallVector<DILocalVariable *,4> variables;
        bool valid=true,explicitRequirement=false;
        for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
          if(variable->getScope()==scope && variable->getArg()==index+1) {
            valid &= variable->getType()==source;
            // A checked non-null memory precondition composes with a native
            // object requirement. The trusted object contract keeps non-null
            // and adds nominal type/lifetime checks at every caller. Scalar
            // buffers retain their memory ABI; other annotations are separate
            // obligations and must never be replaced here.
            if(!variable->getAnnotations().empty())for(Metadata *annotation:variable->getAnnotations()->operands()) {
              auto *pair=dyn_cast<MDTuple>(annotation);
              auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)) : nullptr;
              auto *value=kind ? dyn_cast<MDString>(pair->getOperand(1)) : nullptr;
              bool inferredRead=kind && value && kind->getString()=="btf_decl_tag" &&
                  value->getString()=="arg:untrusted" &&
                  function.getAttributes().hasParamAttr(index,"ebpfos.inferred.read.object");
              valid &= inferredRead || (kind && value && kind->getString()=="btf_decl_tag" &&
                  value->getString()=="arg:nonnull" && !selectedNullable.count(index) &&
                  nativeRecordHasPointer(types,id));
              explicitRequirement |= kind && value && kind->getString()=="btf_decl_tag" &&
                  value->getString()=="arg:nonnull";
            }
            variables.push_back(variable);
          }
        if(!valid || variables.empty())continue;
        // Address-only opaque arguments need the complete matching-image
        // record in BTF: a FWD cannot satisfy the stock trusted resolver.
        // No source field access is retargeted by this description.
        if(erasedLayout) {
          source=erasedLayout;described[index+1]=source;
        } else if(addressOnly && !objectParameterLayout(types,id,source)) {
          auto *complete=completePointer(id);
          if(!complete)continue;
          source=complete;described[index+1]=source;
        }
        auto &context=module.getContext();
        auto *tag=MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:trusted")});
        SmallVector<Metadata *,2> annotations{tag};
        if(selectedNullable.count(index))
          annotations.push_back(MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:nullable")}));
        for(auto *variable:variables)
          replacements[variable]=DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),
              variable->getLine(),source,index+1,variable->getFlags(),variable->getAlignInBits(),MDTuple::get(context,annotations));
        if(selectedNullable.count(index))nullable[&function].insert(index);
        function.removeParamAttr(index,"ebpfos.inferred.read.object");
        // This requirement was derived from the retained source consumer,
        // rather than written as a source annotation. Preserve that role so
        // composing the real body can expose all of its ordinary checks.
        // Remaining calls still enforce the emitted nominal input contract.
        // A composed explicit non-NULL requirement is represented by the
        // resulting trusted (non-nullable) interface. Keep it at the call,
        // including when an earlier inferred read role carried this marker.
        if(explicitRequirement)function.removeParamAttr(index,"ebpfos.typed.object");
        else function.addParamAttr(index,Attribute::get(context,"ebpfos.typed.object"));
        required[&function][index]=id;++count;changed=true;
      }
      if(replacements.empty())continue;
      SmallVector<Metadata *,8> retained;
      for(DINode *node:scope->getRetainedNodes()) {
        auto *variable=dyn_cast<DILocalVariable>(node);
        auto *replacement=variable ? replacements.lookup(variable) : nullptr;
        retained.push_back(replacement ? replacement : node);
      }
      scope->replaceType(DISubroutineType::get(module.getContext(),scope->getType()->getFlags(),
          scope->getType()->getCC(),MDTuple::get(module.getContext(),described)));
      scope->replaceRetainedNodes(MDTuple::get(module.getContext(),retained));
      for(Instruction &instruction:instructions(function)) {
        if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
          if(auto *replacement=replacements.lookup(debug->getVariable()))debug->setVariable(replacement);
        for(DPValue &debug:instruction.getDbgValueRange())
          if(auto *replacement=replacements.lookup(debug.getVariable()))debug.setVariable(replacement);
      }
    }
  }
  // SelectionDAG can turn select(cond, pointer, NULL) into mask & pointer.
  // At a checked nullable contract this loses the selected capability. Keep
  // both source values as separate control-flow arms with a private spill.
  // Freezing the predicate introduces no branch-on-poison undefined behavior;
  // defined conditions select exactly the original arm. No pointer is frozen,
  // reconstructed or given a new lifetime, and the verifier checks the spill.
  SmallVector<SelectInst *,8> selections;
  for(Function &function:module)for(Instruction &instruction:instructions(function)) {
    auto *selection=dyn_cast<SelectInst>(&instruction);
    if(!selection || !selection->getType()->isPointerTy() ||
        selection->getType()->getPointerAddressSpace() ||
        !(isa<ConstantPointerNull>(selection->getTrueValue()) ||
          isa<ConstantPointerNull>(selection->getFalseValue())))continue;
    bool checked=false;
    for(User *user:selection->users())if(auto *call=dyn_cast<CallInst>(user)) {
      auto *callee=call->getCalledFunction();
      if(!callee || call->hasOperandBundles() || call->isMustTailCall() ||
          call->getFunctionType()!=callee->getFunctionType() ||
          call->getCallingConv()!=callee->getCallingConv())continue;
      for(unsigned i=0;i<call->arg_size();++i)
        checked |= call->getArgOperand(i)==selection && required[callee].count(i) && nullable[callee].count(i);
    }
    if(checked)selections.push_back(selection);
  }
  for(SelectInst *selection:selections) {
    Function &function=*selection->getFunction();
    IRBuilder<> entry(&*function.getEntryBlock().getFirstInsertionPt());
    auto *slot=entry.CreateAlloca(selection->getType(),nullptr,"nullable.pointer.slot");slot->setAlignment(Align(8));
    IRBuilder<> before(selection);before.SetCurrentDebugLocation(selection->getDebugLoc());
    auto *bytes=before.getInt64(module.getDataLayout().getPointerSize(0));
    before.CreateLifetimeStart(slot,bytes);
    auto *condition=before.CreateFreeze(selection->getCondition(),"nullable.pointer.condition");
    Instruction *yes,*no;SplitBlockAndInsertIfThenElse(condition,selection,&yes,&no);
    IRBuilder<> left(yes),right(no);left.SetCurrentDebugLocation(selection->getDebugLoc());right.SetCurrentDebugLocation(selection->getDebugLoc());
    left.CreateAlignedStore(selection->getTrueValue(),slot,Align(8))->setVolatile(true);
    right.CreateAlignedStore(selection->getFalseValue(),slot,Align(8))->setVolatile(true);
    IRBuilder<> join(selection);join.SetCurrentDebugLocation(selection->getDebugLoc());
    auto *value=join.CreateAlignedLoad(selection->getType(),slot,Align(8),"nullable.pointer.value");value->setVolatile(true);
    join.CreateLifetimeEnd(slot,bytes);selection->replaceAllUsesWith(value);selection->eraseFromParent();
  }
  return count;
}
} // namespace ebpfos::native_set
