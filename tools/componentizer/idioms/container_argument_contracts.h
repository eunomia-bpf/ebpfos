// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "writable_source_record_arguments.h"
#include "checked_pointer_reads.h"
#include "address_value_arguments.h"
#include "../btf/btf_object_layout.h"
#include "../debug_linkage.h"
#include "llvm/IR/DIBuilder.h"

namespace ebpfos {
inline bool hasContainerArgumentContracts(const BTF &image) {
  auto ids=image.find(BTF_KIND_STRUCT,"bpf_subprog_arg_info");
  if(ids.empty())return false;
  auto supported=[&](unsigned id) {
    return image.hasMember(id,"has_btf_offset") && image.hasMember(id,"btf_offset");
  };
  bool all=true,any=false;
  for(unsigned id:ids) {all &= supported(id);any |= supported(id);}
  if(all || !any)return all;
  // Retained BTF can also contain an older, unrelated record with this name.
  // In a mixed image, use the argument state reached by the actual verifier
  // entry's prototype, rather than selecting a record by name or size. Every
  // retained entry must reach a supported state; a new but unused record is
  // insufficient to enable declaration vocabulary on an older verifier.
  auto entries=image.find(BTF_KIND_FUNC,"btf_prepare_func_args");
  if(entries.empty())return false;
  auto member=[&](unsigned id,llvm::StringRef name)->unsigned {
    auto *record=image.type(image.strip(id));unsigned result=0;
    if(!record || !btf_is_struct(record))return 0;
    for(unsigned i=0;i<btf_vlen(record);++i) {
      auto field=btf_members(record)[i];
      if(llvm::StringRef(btf__name_by_offset(image.data,field.name_off))!=name)continue;
      if(result)return 0;
      result=image.strip(field.type);
    }
    return result;
  };
  auto arrayElement=[&](unsigned id)->unsigned {
    auto *type=image.type(image.strip(id));
    return type && btf_is_array(type) && btf_array(type)->nelems ?
        image.strip(btf_array(type)->type):0;
  };
  for(unsigned entry:entries) {
    auto *function=image.type(entry);
    auto *prototype=image.type(image.strip(function->type));
    if(!prototype || !btf_is_func_proto(prototype) || !btf_vlen(prototype))return false;
    auto *pointer=image.type(image.strip(btf_params(prototype)[0].type));
    if(!pointer || !btf_is_ptr(pointer))return false;
    unsigned env=image.strip(pointer->type);
    if(image.name(env)!="bpf_verifier_env")return false;
    unsigned subprogram=arrayElement(member(env,"subprog_info"));
    if(!subprogram || image.name(subprogram)!="bpf_subprog_info")return false;
    unsigned argument=arrayElement(member(subprogram,"args"));
    if(!argument || !llvm::is_contained(ids,argument) || !supported(argument))return false;
  }
  return true;
}
inline llvm::DIType *containerArgumentSource(llvm::Argument &argument);
// A source view describes an argument's required enclosing object. It supplies
// no allocation or trust: the emitted global contract checks both at every call.
inline unsigned markContainerArguments(llvm::Module &module) {
  using namespace llvm;
  DIBuilder debug(module,true);unsigned count=0;
  for(Function &function:module) {
    if(function.isDeclaration() || function.isInterposable() || function.isVarArg() ||
        function.getMetadata("ebpfos.container.arguments"))continue;
    SmallVector<Metadata *,4> entries;bool required=false;
    for(Argument &argument:function.args()) {
      auto *source=scalarArgumentSource(argument);
      // A prior compiler role can hide the original member declaration.
      // Recover that saved source only for inferred roles; explicit source
      // protocols must never become a stronger enclosing-object contract.
      auto attributes=function.getAttributes();unsigned index=argument.getArgNo();
      if(!source && (attributes.hasParamAttr(index,"ebpfos.inferred.memory.contract") ||
          attributes.hasParamAttr(index,"ebpfos.inferred.read.object")))
        source=containerArgumentSource(argument);
      auto view=sourceEnclosingWriterView(argument,source,true);
      if(!view || view->memberOffset>INT32_MAX || view->record->getSizeInBits()/8>INT32_MAX)continue;
      // A closed ordinary reader checks each load without claiming the
      // enclosing allocation's native identity. Keep that existing ABI;
      // writes, escaping addresses and unresolved calls still need the
      // enclosing-object contract. Decide independently for each argument.
      SmallVector<LoadInst *,8> reads;
      if(readGraphSourceArgument(argument) &&
          chainReads(argument,function,reads,true,true))continue;
      // Returned input views use the existing caller-owned address words.
      // Close that representation graph before a nominal contract blocks
      // its later ABI lowering. Every load remains checked; returning bits
      // gives the caller no pointer capability. Bare escaping views stay put.
      SmallPtrSet<LoadInst *,32> returnedReads;bool returned=false;
      if(readGraphSourceArgument(argument) &&
          readAddressArgument(argument,returnedReads,nullptr,nullptr,&returned) &&
          returned && !returnedReads.empty())continue;
      auto *pointer=debug.createPointerType(view->record,module.getDataLayout().getPointerSizeInBits(0));
      auto number=[&](uint64_t n) {return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(module.getContext()),n));};
      entries.push_back(MDNode::get(module.getContext(),{number(argument.getArgNo()),pointer,number(view->memberOffset)}));
      required|=!writableEnclosingRecordExtent(argument,source);
    }
    // A complete already-checked region needs no stronger type precondition.
    // Preserve admitted memory ABIs when every member view is covered by it.
    if(required && !entries.empty()) {
      count+=entries.size();
      function.setMetadata("ebpfos.container.arguments",MDNode::get(module.getContext(),entries));
    }
  }
  debug.finalize();return count;
}
struct ContainerArgument {
  llvm::DIDerivedType *pointer;
  llvm::DICompositeType *record;
  uint64_t offset;
};
// Contract lowering changes the physical debug signature, while the saved
// source signature still describes the embedded member. This recovers only
// that description; callers must recheck the source view, image layout and
// member offset. It supplies no pointer capability or field permission.
inline llvm::DIType *containerArgumentSource(llvm::Argument &argument) {
  if(auto *source=scalarArgumentSource(argument))return source;
  auto *function=argument.getParent();
  auto *saved=function->getMetadata("ebpfos.source.value-abi");
  auto *signature=saved && saved->getNumOperands()==1 ?
      llvm::dyn_cast_or_null<llvm::DISubroutineType>(saved->getOperand(0)) : nullptr;
  if(!signature || signature->getTypeArray().size()!=function->arg_size()+1 ||
      !argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace())return nullptr;
  return llvm::dyn_cast_or_null<llvm::DIType>(signature->getTypeArray()[argument.getArgNo()+1]);
}
inline std::optional<ContainerArgument> containerArgument(llvm::Argument &argument) {
  using namespace llvm;
  auto *node=argument.getParent()->getMetadata("ebpfos.container.arguments");
  if(!node)return std::nullopt;
  std::optional<ContainerArgument> result;
  for(const MDOperand &operand:node->operands()) {
    auto *entry=dyn_cast_or_null<MDNode>(operand.get());
    if(!entry || entry->getNumOperands()!=3)return std::nullopt;
    auto *index=mdconst::dyn_extract<ConstantInt>(entry->getOperand(0));
    auto *pointer=dyn_cast<DIDerivedType>(entry->getOperand(1));
    auto *offset=mdconst::dyn_extract<ConstantInt>(entry->getOperand(2));
    if(!index || index->getValue().getActiveBits()>32 || !pointer ||
        pointer->getTag()!=dwarf::DW_TAG_pointer_type || !offset ||
        offset->getValue().getActiveBits()>31)return std::nullopt;
    if(index->getZExtValue()!=argument.getArgNo())continue;
    auto *record=dyn_cast_or_null<DICompositeType>(pointer->getBaseType());
    if(result || !record || record->isForwardDecl() ||
        record->getTag()!=dwarf::DW_TAG_structure_type ||
        !record->getSizeInBits() || record->getSizeInBits()%8 ||
        offset->getZExtValue()>=record->getSizeInBits()/8)return std::nullopt;
    result=ContainerArgument{pointer,record,offset->getZExtValue()};
  }
  return result;
}
inline unsigned containerObject(ImageTypes &types,ContainerArgument view) {
  unsigned id=types.one(BTF_KIND_STRUCT,view.record->getName(),view.record->getSizeInBits());
  if(!id || types.declarationTags.count(id) || !objectParameterLayout(types,id,view.record))return 0;
  unsigned native=types.abiAlignment(id),source=ImageTypes::sourceAlignment(view.record);
  return native!=~0u && source!=~0u && (!native || !source || native==source) ? id : 0;
}
// Keep the physical address equal to the original member pointer. The enclosing
// pointee plus arg:offset describes its verifier state; no cast or rebasing code
// is emitted, and caller checking rejects an unrelated member-only allocation.
inline unsigned describeContainerArguments(llvm::Module &module,ImageTypes &types) {
  using namespace llvm;
  // Earlier images reject this declaration vocabulary. Keep their existing
  // contracts rather than turning already admitted bodies into tag failures.
  if(!hasContainerArgumentContracts(types.image))return 0;
  auto &context=module.getContext();unsigned changed=0;
  DIBuilder debug(module,true);
  for(Function &function:module) {
    auto *scope=function.getSubprogram();
    if(!scope || !scope->getType() || function.hasLocalLinkage())continue;
    auto signature=scope->getType()->getTypeArray();
    if(signature.size()!=function.arg_size()+1)continue;
    DenseMap<unsigned,ContainerArgument> views;
    for(Argument &argument:function.args()) {
      auto view=containerArgument(argument);
      // Preparation can precede instruction lowering. A decoded operation
      // may now close the existing bounded writer proof; keep its checked
      // memory ABI instead of adding a stronger nominal precondition. A
      // declaration still carries its prepared contract, never a new proof.
      if(view && !function.isDeclaration() &&
          writableEnclosingRecordExtent(argument,scalarArgumentSource(argument)))continue;
      if(view && argument.getType()->isPointerTy() &&
          !argument.getType()->getPointerAddressSpace() && containerObject(types,*view))
        views.insert({argument.getArgNo()+1,*view});
    }
    if(views.empty())continue;
    if(!function.getMetadata("ebpfos.source.value-abi"))
      function.setMetadata("ebpfos.source.value-abi",MDNode::get(context,{scope->getType()}));
    if(!function.isDeclaration()) {
      auto *revised=MDNode::replaceWithDistinct(scope->clone());
      rebaseDebugSubprogram(function,revised);scope=revised;
    }
    SmallVector<Metadata *,8> physical;
    for(unsigned i=0;i<signature.size();++i)
      physical.push_back(views.count(i) ? views.find(i)->second.pointer : signature[i]);
    auto *type=debug.createSubroutineType(debug.getOrCreateTypeArray(physical));
    if(function.isDeclaration()) {
      scope=DISubprogram::get(context,scope->getScope(),scope->getName(),scope->getLinkageName(),
          scope->getFile(),scope->getLine(),type,scope->getScopeLine(),scope->getContainingType(),
          scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags(),scope->getSPFlags(),
          scope->getUnit(),scope->getTemplateParams(),scope->getDeclaration(),nullptr,
          scope->getThrownTypes(),scope->getAnnotations(),scope->getTargetFuncName());
      function.setSubprogram(scope);
    } else scope->replaceType(type);
    DenseMap<DILocalVariable *,DILocalVariable *> replacements;
    auto remap=[&](DILocalVariable *variable) {
      auto found=views.find(variable->getArg());
      if(variable->getScope()!=scope || found==views.end())return variable;
      auto [where,fresh]=replacements.try_emplace(variable,nullptr);
      if(fresh) {
        auto tag=[&](StringRef value) {return MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,value)});};
        where->second=DILocalVariable::get(context,scope,variable->getName(),variable->getFile(),
            variable->getLine(),found->second.pointer,variable->getArg(),variable->getFlags(),
            variable->getAlignInBits(),MDTuple::get(context,{tag("arg:trusted"),
                tag("arg:offset:"+std::to_string(found->second.offset))}));
      }
      return where->second;
    };
    SmallVector<Metadata *,8> retained;
    for(DINode *node:scope->getRetainedNodes())
      retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)) : node);
    for(auto &entry:views) {
      unsigned index=entry.first;auto &view=entry.second;
      bool described=llvm::any_of(retained,[&](Metadata *node) {
        auto *v=dyn_cast_or_null<DILocalVariable>(node);return v && v->getArg()==index;
      });
      if(!described) {
        auto *variable=debug.createParameterVariable(scope,"container_arg"+std::to_string(index),
            index,scope->getFile(),scope->getLine(),view.pointer,false,DINode::FlagArtificial);
        retained.push_back(remap(variable));
      }
      function.getArg(index-1)->addAttr(Attribute::get(context,"ebpfos.container.contract",
          std::to_string(view.offset)));++changed;
    }
    scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
    for(Instruction &instruction:instructions(function)) {
      if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(remap(value->getVariable()));
      for(DPValue &value:instruction.getDbgValueRange())value.setVariable(remap(value.getVariable()));
    }
  }
  debug.finalize();return changed;
}
}
