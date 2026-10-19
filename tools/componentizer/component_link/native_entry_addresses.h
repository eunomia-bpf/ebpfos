// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../idioms/address_value_arguments.h"
#include "../btf_object_layout.h"
#include "native_untrusted_address.h"

namespace component_link {
// A void/primitive input tagged solely untrusted has zero memory extent in
// ordinary global verification. Reuse scalar address words at a native entry
// with no compiled callers; retain all instructions and reverify every use.
// Typed objects and stronger argument contracts keep their original interface.
inline unsigned lowerNativeProbeAddresses(llvm::Function &function,
                                         ebpfos::ImageTypes &types) {
  using namespace llvm;
  auto &module=*function.getParent();auto &layout=module.getDataLayout();
  auto *scope=function.getSubprogram();
  auto *saved=function.getMetadata("ebpfos.source.value-abi");
  auto *logical=saved && saved->getNumOperands()==1 ?
      dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)):nullptr;
  auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
  if(function.isDeclaration() || !function.use_empty() || function.isVarArg() ||
      function.hasFnAttribute("ebpfos.scalar-tail") ||
      layout.getPointerSizeInBits(0)!=64 || layout.isNonIntegralAddressSpace(0) ||
      !scope || !scope->getType() || !logical || ids.size()!=1 ||
      scope->getType()->getTypeArray().size()!=function.arg_size()+1 ||
      logical->getTypeArray().size()!=function.arg_size()+1)return 0;
  auto *prototype=types.image.type(types.image.type(ids[0])->type);
  if(!prototype || !btf_is_func_proto(prototype) ||
      btf_vlen(prototype)!=function.arg_size())return 0;
  SmallVector<unsigned,4> selected;
  for(Argument &argument:function.args()) {
    unsigned index=argument.getArgNo();
    auto *current=dyn_cast_or_null<DIDerivedType>(scope->getType()->getTypeArray()[index+1]);
    auto *native=ebpfos::component_link::entryAddressType(types.image.data,btf_params(prototype)[index].type);
    auto *target=native && btf_is_ptr(native) && native->type ?
        ebpfos::component_link::entryAddressType(types.image.data,native->type):nullptr;
    if(!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
        !current || current->getTag()!=dwarf::DW_TAG_pointer_type ||
        current->getSizeInBits()!=64 || !current->getAnnotations().empty() ||
        (current->getDWARFAddressSpace() && *current->getDWARFAddressSpace()) ||
        !native || !btf_is_ptr(native) ||
        (native->type && (!target || btf_is_type_tag(target))) ||
        !ebpfos::objectParameterLayout(types,btf_params(prototype)[index].type,
          dyn_cast_or_null<DIType>(logical->getTypeArray()[index+1])))continue;
    auto *base=current->getBaseType();SmallPtrSet<DIType *,8> seen;
    bool qualified=false;
    while(auto *alias=dyn_cast_or_null<DIDerivedType>(base)) {
      if(!seen.insert(alias).second || !alias->getAnnotations().empty()) {qualified=true;break;}
      unsigned tag=alias->getTag();
      if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
          tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
      base=alias->getBaseType();
    }
    if(qualified || (base && !isa<DIBasicType>(base)))continue;
    bool described=false,conflict=false;
    auto inspect=[&](DILocalVariable *variable) {
      if(variable->getScope()!=scope || variable->getArg()!=index+1)return;
      described=true;conflict|=variable->getType()!=current;
      auto *annotations=variable->getAnnotations().get();
      if(!annotations || annotations->getNumOperands()!=1) {conflict=true;return;}
      auto *tuple=dyn_cast_or_null<MDTuple>(annotations->getOperand(0));
      auto *kind=tuple && tuple->getNumOperands()==2 ? dyn_cast_or_null<MDString>(tuple->getOperand(0)):nullptr;
      auto *value=kind ? dyn_cast_or_null<MDString>(tuple->getOperand(1)):nullptr;
      conflict|=!kind || !value || kind->getString()!="btf_decl_tag" ||
          value->getString()!="arg:untrusted";
    };
    for(DINode *node:scope->getRetainedNodes())
      if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
    for(Instruction &instruction:instructions(function)) {
      if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(value->getVariable());
      for(DPValue &value:instruction.getDbgValueRange())inspect(value.getVariable());
    }
    if(!described || conflict)continue;
    auto original=function.getAttributes().getParamAttr(index,"ebpfos.address.value");
    // Existing representation profiles keep their independently selected ABI.
    if(original.isValid())continue;
    selected.push_back(index);
  }
  if(selected.empty())return 0;
  for(unsigned index:selected)
    function.addParamAttr(index,Attribute::get(module.getContext(),"ebpfos.address.value","read"));
  std::string name=function.getName().str();
  unsigned changed=ebpfos::lowerAddressValueArguments(module,false,&function,selected);
  // Declined ordinary lowering must not leave a proposed profile behind.
  auto *current=module.getFunction(name);
  for(unsigned index:selected)
    if(current->getArg(index)->getType()->isPointerTy())
      current->removeParamAttr(index,"ebpfos.address.value");
  return changed;
}
} // namespace component_link
