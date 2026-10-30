// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../scope/tiers.h"
// Shared source read-only argument proof. Describe it before outlining hides
// the original uses; the resulting untrusted interface grants no write,
// trust, bounds or lifetime permission.
#include "../btf_image_types.h"
#include "../debug_linkage.h"
#include "readonly_source_types.h"
#include "numeric_address_uses.h"
#include "numeric_pointer_reads.h"
#include "scalar_data_results.h"
#include "llvm/ADT/DenseMap.h"
#include "writable_byte_arguments.h"
#include "record_representation_transfers.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IntrinsicInst.h"
#include <functional>
namespace ebpfos::readonly_arguments {
using namespace llvm;
// Source primitive/void pointers use stock untrusted memory rather than a
// native record identity. Recognizing this shape establishes no memory extent.
inline bool primitiveMemoryPointer(Function &function, unsigned index,
                                   DIType *source) {
    auto *argument=function.getArg(index);
    if (!argument->getType()->isPointerTy() ||
        argument->getType()->getPointerAddressSpace()!=0)return false;
    auto unqualified=[](DIType *type) {
      while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
        unsigned tag=derived->getTag();
        if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
            tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
        type=derived->getBaseType();
      }
      return type;
    };
    auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(source));
    if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
        pointer->getSizeInBits()!=function.getParent()->getDataLayout().getPointerSizeInBits(0) ||
        !ImageTypes::pointerTags(pointer).empty())return false;
    auto *base=unqualified(pointer->getBaseType());
    // BTF floats are not primitive memory arguments in the stock contract.
    bool primitive=!base;
    if (auto *basic=dyn_cast_or_null<DIBasicType>(base))
      primitive=basic->getEncoding()!=dwarf::DW_ATE_float &&
                basic->getEncoding()!=dwarf::DW_ATE_complex_float;
    if (auto *record=dyn_cast_or_null<DICompositeType>(base))
      primitive=record->getTag()==dwarf::DW_TAG_enumeration_type;
    return primitive;
}

inline bool observesArgument(Argument &argument) {
    SmallVector<Argument *,8> pending{&argument};
    SmallPtrSet<Argument *,32> seen;
    while (!pending.empty()) {
      Argument *next=pending.pop_back_val();
      if (!seen.insert(next).second)continue;
      if (next->hasNonNullAttr() || next->getDereferenceableBytes() ||
          next->hasByValAttr() || next->hasInAllocaAttr() ||
          next->hasPreallocatedAttr())return true;
      if (auto *scope=next->getParent()->getSubprogram())
        for (DINode *node:scope->getRetainedNodes()) {
          auto *variable=dyn_cast<DILocalVariable>(node);
          if (!variable || variable->getArg()!=next->getArgNo()+1)continue;
          if (auto *array=dyn_cast_or_null<MDNode>(variable->getRawAnnotations()))
            for (const MDOperand &operand:array->operands()) {
              auto *tag=dyn_cast_or_null<MDNode>(operand.get());
              if (!tag || tag->getNumOperands()!=2)continue;
              auto *kind=dyn_cast<MDString>(tag->getOperand(0));
              auto *value=dyn_cast<MDString>(tag->getOperand(1));
              if (kind && value && kind->getString()=="btf_decl_tag" &&
                  value->getString().starts_with("arg:"))return true;
            }
        }
      for (Use &use:next->uses()) {
        if (isa<DbgVariableIntrinsic>(use.getUser()))continue;
        auto *call=dyn_cast<CallBase>(use.getUser());
        if (!call || !call->isArgOperand(&use))return true;
        auto *callee=call->getCalledFunction();
        unsigned index=call->getArgOperandNo(&use);
        // A by-value call reads the argument before entering its callee.
        // Declarations, indirect calls and all non-forwarding uses also
        // need their ordinary pointer contract.
        if (!callee || callee->isDeclaration() || index>=callee->arg_size() ||
            call->paramHasAttr(index,Attribute::NonNull) ||
            call->paramHasAttr(index,Attribute::Dereferenceable) ||
            call->paramHasAttr(index,Attribute::ByVal) ||
            callee->getArg(index)->hasByValAttr())return true;
        pending.push_back(callee->getArg(index));
      }
    }
    return false;
}

// Equality observes an address but needs no pointee size or memory authority.
// Do not extend this profile to encodings, ordering, escapes or dereferences.
inline bool addressEquality(Argument &argument) {
    if (argument.hasNonNullAttr() || argument.getDereferenceableBytes() ||
        argument.getDereferenceableOrNullBytes() || argument.hasByValAttr() ||
        argument.hasInAllocaAttr() || argument.hasPreallocatedAttr())return false;
    bool compared=false;
    for (User *user:argument.users()) {
      if (isa<DbgVariableIntrinsic>(user))continue;
      auto *compare=dyn_cast<ICmpInst>(user);
      if (!compare || !compare->isEquality())return false;
      compared=true;
    }
    return compared;
}
// LLVM 18 conservatively treats pointer comparisons as capture, including a
// NULL guard. Such comparisons preserve the address without exporting it.
// Follow derived pointers and closed forwarding calls; stores, returns of the
// address and unknown callees keep their normal contracts. A scalar-read
// profile can additionally retain explicit numeric address observations and
// calls whose formal contracts establish read-only access without capture.
inline bool noPointerEscape(Argument &argument, bool scalarLoadsOnly=false,
                            bool *sawLoad=nullptr) {
    SmallVector<Value *,16> pending{&argument};
    SmallPtrSet<Value *,32> seen;
    while (!pending.empty()) {
      Value *value=pending.pop_back_val();
      if (!seen.insert(value).second)continue;
      for (Use &use:value->uses()) {
        auto *user=use.getUser();
        if (isa<DbgVariableIntrinsic>(user) || isa<ICmpInst>(user))continue;
        if (auto *integer=dyn_cast<PtrToIntInst>(user)) {
          if (!scalarLoadsOnly || integer->getPointerOperand()!=value)return false;
          if (!ebpfos::numericAddressUses(*integer)) {
            // A source reader can also report an address difference in its
            // integer result storage. Close the actual numeric observers and
            // destination byte layout; storing a pointer, rebuilding one or
            // escaping the address still excludes this read-only profile.
            for(User *observer:integer->users()) {
              if(isa<DbgVariableIntrinsic>(observer))continue;
              auto *difference=dyn_cast<BinaryOperator>(observer);
              if(!difference || !ebpfos::numericByteAddressDifference(*difference))return false;
            }
          }
          continue;
        }
        if (auto *load=dyn_cast<LoadInst>(user)) {
          if (load->getPointerOperand()!=value)return false;
          if (scalarLoadsOnly && !load->getType()->isIntegerTy())return false;
          if (sawLoad)*sawLoad=true;
          continue;
        }
        if (auto *gep=dyn_cast<GetElementPtrInst>(user)) {
          if (gep->getPointerOperand()!=value)return false;
          pending.push_back(gep);continue;
        }
        if (auto *cast=dyn_cast<BitCastInst>(user)) {
          if (!cast->getType()->isPointerTy())return false;
          pending.push_back(cast);continue;
        }
        if (isa<PHINode>(user) || isa<SelectInst>(user)) {
          pending.push_back(cast<Instruction>(user));continue;
        }
        auto *call=dyn_cast<CallBase>(user);
        if (!call || !call->isArgOperand(&use) || call->hasOperandBundles())return false;
        unsigned index=call->getArgOperandNo(&use);
        if (!scalarLoadsOnly && call->paramHasAttr(index,Attribute::NoCapture))continue;
        if (scalarLoadsOnly && call->paramHasAttr(index,Attribute::NoCapture) &&
            (call->paramHasAttr(index,Attribute::ReadOnly) ||
             call->paramHasAttr(index,Attribute::ReadNone) || call->onlyReadsMemory())) {
          // These are existing LLVM callee promises, including builtin memory
          // comparisons. They do not provide bounds, pointer identity or a
          // replacement body; ordinary stock call checking remains required.
          if (sawLoad && !call->paramHasAttr(index,Attribute::ReadNone) &&
              !call->doesNotAccessMemory())*sawLoad=true;
          continue;
        }
        auto *callee=call->getCalledFunction();
        if (!callee || index>=callee->arg_size())return false;
        if (scalarLoadsOnly && callee->isInterposable())return false;
        if (callee->isDeclaration()) {
          auto profile=callee->getAttributes().getParamAttr(index,"ebpfos.read.graph");
          auto representation=callee->getAttributes().getParamAttr(index,"ebpfos.address.value");
          bool ordinaryRead=profile.isStringAttribute() && profile.getValueAsString()=="read";
          bool readResult=representation.isStringAttribute() &&
              representation.getValueAsString()=="read-result";
          auto &formal=*callee->getArg(index);
          if (!scalarLoadsOnly || !isa<CallInst>(call) || call->isMustTailCall() ||
              call->getFunctionType()!=callee->getFunctionType() ||
              formal.hasByValAttr() || formal.hasStructRetAttr() ||
              formal.hasInAllocaAttr() || formal.hasPreallocatedAttr() ||
              (!ordinaryRead && !readResult))return false;
          if(!ordinaryRead) {
            // A prepared reader can also return the input's address bits.
            // Keep scalar observations numeric and close returned pointer
            // uses in this caller before selecting its untrusted read ABI.
            if(call->getType()->isPointerTy()) {
              if(!addressRepresentationResult(*callee))return false;
              pending.push_back(call);
            } else if(call->getType()->isIntegerTy() &&
                      !(scalarDataResult(*callee) && !integerAddressUse(*call)) &&
                      !numericAddressUses(*call))return false;
          }
          if (sawLoad)*sawLoad=true;
          continue;
        }
        pending.push_back(callee->getArg(index));
      }
    }
    return true;
}
// Volatile loads deliberately prevent LLVM from inferring readonly. Establish
// that profile from all derived-address uses instead, including closed callees.
// Require an integer load or an existing read-only/no-capture call contract;
// comparison-only and unobserved inputs keep their existing rules. Stores,
// atomics that write, pointer loads and escapes fail.
inline bool scalarMemoryReads(Argument &argument) {
    bool read=false;
    return noPointerEscape(argument,true,&read) && read;
}

// Retain the checked read interface while the original forwarding graph is
// still visible. Scalar packing can turn that graph into local address-word
// stores; it must not erase the reader's entry contract. Keep the source
// prototype/registers and reject explicit roles, writes and unknown escapes.
inline bool primitiveReadContract(Argument &argument,bool inferOriginalReads=false) {
    auto profile=argument.getParent()->getAttributes().getParamAttr(argument.getArgNo(),"ebpfos.address.value");
    auto *source=scalarArgumentSource(argument);
    return !argument.hasByValAttr() && !argument.hasStructRetAttr() &&
        !argument.hasInAllocaAttr() && !argument.hasPreallocatedAttr() &&
        (inferOriginalReads || (profile.isStringAttribute() &&
        (profile.getValueAsString()=="read" || profile.getValueAsString()=="read-result"))) &&
        source && primitiveMemoryPointer(*argument.getParent(),argument.getArgNo(),source) &&
        scalarMemoryReads(argument);
}
inline unsigned retainReadContracts(Module &module,
    function_ref<bool(Argument &)> selects) {
    unsigned changed=0;
    for(Function &function:module) {
      auto *scope=function.getSubprogram();
      if(function.isDeclaration() || function.hasLocalLinkage() || !scope || !scope->getType() ||
          scope->getType()->getTypeArray().size()!=function.arg_size()+1)continue;
      SmallPtrSet<Argument *,8> selected;
      for(Argument &argument:function.args()) {
        if(selects(argument))selected.insert(&argument);
      }
      if(selected.empty())continue;
      ebpfos::scope::record(function,"A");
      auto &context=module.getContext();
      auto *annotations=MDTuple::get(context,{MDTuple::get(context,{
          MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:untrusted")})});
      DenseMap<DILocalVariable *,DILocalVariable *> replacements;
      auto replace=[&](DILocalVariable *variable) {
        unsigned index=variable->getArg();
        if(variable->getScope()!=scope || !index || index>function.arg_size() ||
            !selected.contains(function.getArg(index-1)))return variable;
        auto [entry,inserted]=replacements.try_emplace(variable,nullptr);
        if(inserted)entry->second=DILocalVariable::get(context,scope,variable->getName(),
            variable->getFile(),variable->getLine(),variable->getType(),index,
            variable->getFlags(),variable->getAlignInBits(),annotations);
        return entry->second;
      };
      SmallVector<Metadata *,8> retained;
      for(DINode *node:scope->getRetainedNodes())
        retained.push_back(isa<DILocalVariable>(node)?replace(cast<DILocalVariable>(node)):node);
      for(Instruction &instruction:instructions(function)) {
        if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
        for(DPValue &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
      }
      scope->replaceRetainedNodes(MDTuple::get(context,retained));changed+=selected.size();
    }
    return changed;
}

inline unsigned retainPreparedPrimitiveReadContracts(Module &module,
                                                     bool inferOriginalReads=false) {
    return retainReadContracts(module,[&](Argument &argument) {
        return primitiveReadContract(argument,inferOriginalReads);
    });
}

// Unobserved pointees, address equality and read-only scalar field accesses
// need no native record identity. Describe the register as untrusted memory,
// retaining the logical source signature for component linking. Closed scalar
// reads need no native record capability; pointer-valued loads, writes and escapes are excluded
// from the observed profile. No source instructions or addresses change.
inline unsigned memoryPointeeABI(Function &function,
    const std::function<bool(unsigned,DIType *)> &nativeRecord,
    bool retainReads=false) {
    auto *scope=function.getSubprogram();
    if(!scope || !scope->getType() ||
        scope->getType()->getTypeArray().size()!=function.arg_size()+1)return 0;
    auto signature=scope->getType()->getTypeArray();
    SmallVector<unsigned,4> changed;
    auto unqualified=[](DIType *type) {
      while (auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
        unsigned tag=derived->getTag();
        if (tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
            tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
        type=derived->getBaseType();
      }
      return type;
    };
    for (Argument &argument:function.args()) {
      unsigned index=argument.getArgNo()+1;
      if (!argument.getType()->isPointerTy() ||
          argument.getType()->getPointerAddressSpace()!=0)continue;
      // Complete representation readers need their original byte extent in
      // the stock memory prototype; erasing it to void would lose that bound.
      if(ebpfos::recordRepresentationReader(argument))continue;
      auto *source=dyn_cast_or_null<DIType>(signature[index]);
      auto *pointer=dyn_cast_or_null<DIDerivedType>(unqualified(source));
      if (!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type ||
          pointer->getSizeInBits()!=function.getParent()->getDataLayout().getPointerSizeInBits(0) ||
          !ImageTypes::pointerTags(pointer).empty())continue;
      auto *base=unqualified(pointer->getBaseType());
      auto *record=dyn_cast_or_null<DICompositeType>(base);
      auto *indirect=dyn_cast_or_null<DIDerivedType>(base);
      bool memoryShape=ebpfos::readonlySourcePointee(pointer->getBaseType()) &&
          ((indirect && indirect->getTag()==dwarf::DW_TAG_pointer_type) ||
           (record && record->getTag()==dwarf::DW_TAG_array_type));
      if (!isa_and_nonnull<DISubroutineType>(base) &&
          !memoryShape &&
          (!record || (record->getTag()!=dwarf::DW_TAG_structure_type &&
                       record->getTag()!=dwarf::DW_TAG_class_type &&
                       record->getTag()!=dwarf::DW_TAG_union_type)))continue;
      // A compiler-inferred read role is not an explicit source contract.
      // Recheck the complete scalar-read graph before recovering its ordinary
      // memory interface. Stronger or source-written annotations stay intact.
      bool inferredRead=function.getAttributes().hasParamAttr(index-1,"ebpfos.typed.object") &&
          function.getAttributes().hasParamAttr(index-1,"ebpfos.inferred.read.object");
      bool described=false,conflict=false;
      auto inspect=[&](DILocalVariable *variable) {
        if (variable->getScope()!=scope || variable->getArg()!=index)return;
        described=true;
        bool inferred=false;
        if(inferredRead && variable->getAnnotations().size()==1) {
          auto *pair=dyn_cast<MDTuple>(variable->getAnnotations()->getOperand(0));
          auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)):nullptr;
          auto *value=kind ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
          inferred=kind && value && kind->getString()=="btf_decl_tag" && value->getString()=="arg:untrusted";
        }
        conflict|=variable->getType()!=source || (!variable->getAnnotations().empty() && !inferred);
      };
      for (DINode *node:scope->getRetainedNodes())
        if (auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
      for (Instruction &instruction:instructions(function)) {
        if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(value->getVariable());
        for (DPValue &value:instruction.getDbgValueRange())inspect(value.getVariable());
      }
      bool unobserved=!observesArgument(argument);
      bool scalarMemory=(memoryShape || (record && record->getAnnotations().empty())) &&
          scalarMemoryReads(argument);
      bool addressOnly=(!record || record->getAnnotations().empty()) &&
          addressEquality(argument) && !nativeRecord(index-1,source);
      if (described && !conflict && (!inferredRead || scalarMemory) && (retainReads ? scalarMemory :
          unobserved || scalarMemory || addressOnly))changed.push_back(index);
    }
    if (changed.empty())return 0;
    for(unsigned index:changed) {
      function.removeParamAttr(index-1,"ebpfos.typed.object");
      function.removeParamAttr(index-1,"ebpfos.inferred.read.object");
    }
    auto &context=function.getContext();
    if (!function.getMetadata("ebpfos.source.value-abi"))
      function.setMetadata("ebpfos.source.value-abi",MDNode::get(context,{scope->getType()}));
    auto *revised=MDNode::replaceWithDistinct(scope->clone());
    ebpfos::rebaseDebugSubprogram(function,revised);scope=revised;
    DIBuilder debug(*function.getParent(),true);
    auto *pointer=debug.createPointerType(nullptr,
        function.getParent()->getDataLayout().getPointerSizeInBits(0));
    SmallVector<Metadata *,8> types;
    for (unsigned i=0;i<signature.size();++i)
      types.push_back(is_contained(changed,i) ? pointer : signature[i]);
    DenseMap<DILocalVariable *,DILocalVariable *> variables;
    auto remap=[&](DILocalVariable *variable) {
      if (variable->getScope()!=scope || !is_contained(changed,variable->getArg()))return variable;
      auto [found,inserted]=variables.try_emplace(variable,nullptr);
      if (inserted)found->second=DILocalVariable::get(context,scope,variable->getName(),
          variable->getFile(),variable->getLine(),variable->getType(),0,
          variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations());
      return found->second;
    };
    SmallVector<Metadata *,8> retained;
    for (DINode *node:scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
    for (Instruction &instruction:instructions(function)) {
      if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(remap(value->getVariable()));
      for (DPValue &value:instruction.getDbgValueRange())value.setVariable(remap(value.getVariable()));
    }
    SmallVector<Metadata *,1> tags;
    if(retainReads)ebpfos::scope::record(function,"A");
    if(retainReads)tags.push_back(MDTuple::get(context,{
        MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:untrusted")}));
    auto annotations=retainReads ? debug.getOrCreateArray(tags) : DINodeArray();
    for (unsigned index:changed)
      retained.push_back(debug.createParameterVariable(scope,"ebpfos_memory_arg"+std::to_string(index),
          index,scope->getFile(),scope->getLine(),pointer,false,DINode::FlagArtificial,annotations));
    scope->replaceType(DISubroutineType::get(context,scope->getType()->getFlags(),
        scope->getType()->getCC(),debug.getOrCreateTypeArray(types).get()));
    scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    debug.finalize();
    return changed.size();
}

} // namespace ebpfos::readonly_arguments
