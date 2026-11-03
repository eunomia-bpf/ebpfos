// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include "../btf/btf_debug_types.h"
#include "../debug_linkage.h"
#include "native_array_shapes.h"
#include "native_pointer_transport.h"
#include "opaque_address.h"
#include "../idioms/native_used_fields.h"
#include <llvm/IR/DIBuilder.h>

namespace component_link {
// Lowered memory graphs can erase concrete pointees to void or generated
// writer buffers. Recover only the type already shared by the saved source
// signature and actual native prototype. Preserve every supported argument tag
// and reverify normally; no instruction or writer row is added.
inline unsigned restoreNativePointees(llvm::Function &function,
                                         ebpfos::ImageTypes &types) {
  using namespace llvm;
  auto *scope=function.getSubprogram();
  auto *saved=function.getMetadata("ebpfos.source.value-abi");
  auto *logical=saved && saved->getNumOperands()==1 ?
      dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)):nullptr;
  auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
  if (!scope || !scope->getType() || !logical || ids.size()!=1 || function.isVarArg() ||
      function.getParent()->getDataLayout().getPointerSizeInBits(0)!=64 ||
      scope->getType()->getTypeArray().size()!=function.arg_size()+1 ||
      logical->getTypeArray().size()!=function.arg_size()+1)return 0;
  auto *prototype=types.image.type(types.image.type(ids[0])->type);
  if (!prototype || !btf_is_func_proto(prototype) ||
      btf_vlen(prototype)!=function.arg_size())return 0;
  auto signature=scope->getType()->getTypeArray();
  SmallVector<unsigned,4> selected;
  for (Argument &argument:function.args()) {
    unsigned index=argument.getArgNo()+1;
    auto *current=dyn_cast_or_null<DIDerivedType>(signature[index]);
    auto *source=dyn_cast_or_null<DIType>(logical->getTypeArray()[index]);
    if (!argument.getType()->isPointerTy() || argument.getType()->getPointerAddressSpace() ||
        !current || current->getTag()!=dwarf::DW_TAG_pointer_type ||
        !current->getAnnotations().empty() ||
        (current->getDWARFAddressSpace() && *current->getDWARFAddressSpace()) ||
        current->getSizeInBits()!=64 || argument.hasByValAttr() ||
        argument.hasAttribute(Attribute::ByRef) || argument.hasStructRetAttr() ||
        argument.hasInAllocaAttr() || argument.hasAttribute(Attribute::Preallocated))continue;
    bool erased=!current->getBaseType(),writer=false;
    if (auto *array=dyn_cast_or_null<DICompositeType>(current->getBaseType());
        array && array->getTag()==dwarf::DW_TAG_array_type) {
      auto *byte=dyn_cast_or_null<DIBasicType>(array->getBaseType());
      uint64_t extent=0;
      for (StringRef name:{"ebpfos.enclosing.writer.extent","ebpfos.byte.writer.extent"}) {
        auto marker=function.getAttributes().getParamAttr(argument.getArgNo(),name);uint64_t bytes=0;
        if (marker.isStringAttribute() && !marker.getValueAsString().getAsInteger(10,bytes))
          extent=std::max(extent,bytes);
      }
      if (byte && byte->getSizeInBits()==8 &&
          (byte->getEncoding()==dwarf::DW_ATE_unsigned_char ||
           byte->getEncoding()==dwarf::DW_ATE_unsigned) &&
          extent && extent<=UINT64_MAX/8 && array->getSizeInBits()==extent*8 &&
          array->getElements().size()==1) {
        auto *range=dyn_cast<DISubrange>(array->getElements()[0]);
        auto *count=range ? range->getCount().dyn_cast<ConstantInt *>():nullptr;
        auto *lower=range ? range->getLowerBound().dyn_cast<ConstantInt *>():nullptr;
        writer=count && lower && lower->isZero() && count->getValue()==extent;
      }
    }
    unsigned nativeId=btf_params(prototype)[index-1].type;
    // The native and LLVM BTF producers can serialize equal fixed arrays as
    // flattened or nested dimensions. Retain the logical source prototype;
    // normalize only a fully matching physical object description.
    bool arrays=!erased && !writer &&
        ebpfos::objectParameterLayout(types,nativeId,current) &&
        nativeArrayShapeMismatch(types,nativeId,current);
    // A source forward declaration embeds no field offsets when the complete
    // use graph only copies its address word. Describe that existing native
    // interface with its actual image type; retain all roles and source ABI.
    bool forwarded=!erased && !writer && !arrays &&
        ebpfos::component_link::opaqueAddressLayout(types,nativeId,current) &&
        ebpfos::component_link::opaqueAddressLayout(types,nativeId,source) &&
        ebpfos::component_link::nativePointerTransportLayout(types,nativeId,source,argument);
    // The source and image may differ in unused tail storage. Match every
    // actual scalar access against both field layouts before importing the
    // image's physical pointer type. This does not infer an object capability:
    // instructions, source ABI, parameter roles and writer rows stay intact.
    bool fields=!erased && !writer && !arrays && !forwarded &&
        ebpfos::objectParameterLayout(types,nativeId,current,true) &&
        !ebpfos::objectParameterLayout(types,nativeId,current) &&
        ebpfos::nativeUsedFieldLayout(types,nativeId,source,argument,true,true);
    if (!erased && !writer && !arrays && !forwarded && !fields)continue;
    auto *pointer=types.image.type(types.image.strip(nativeId));
    auto *record=pointer && btf_is_ptr(pointer) ?
        types.image.type(types.image.strip(pointer->type)):nullptr;
    bool concrete=record && (btf_is_struct(record) || btf_is_int(record) ||
        btf_is_enum(record) || btf_is_enum64(record));
    if (!concrete || !record->size ||
        (!forwarded && !fields && !ebpfos::objectParameterLayout(types,nativeId,source)))continue;
    // A probe-only erased address needs no named kernel type. Reconstructing
    // an anonymous record forces stock candidate lookup with no name. Keep
    // its original zero-extent untrusted input; the cold binder checks it.
    if(erased && btf_is_struct(record) && types.image.name(types.image.strip(pointer->type)).empty())continue;
    bool described=false,conflict=false;
    auto inspect=[&](DILocalVariable *variable) {
      if (variable->getScope()!=scope || variable->getArg()!=index)return;
      described=true;
      bool untrusted=false,nonnull=false,nullable=false;
      conflict|=variable->getType()!=current;
      auto *annotations=variable->getAnnotations().get();
      if (annotations)for (const MDOperand &annotation:annotations->operands()) {
        auto *tuple=dyn_cast_or_null<MDTuple>(annotation.get());
        auto *kind=tuple && tuple->getNumOperands()==2 ?
            dyn_cast_or_null<MDString>(tuple->getOperand(0)):nullptr;
        auto *value=tuple && tuple->getNumOperands()==2 ?
            dyn_cast_or_null<MDString>(tuple->getOperand(1)):nullptr;
        bool reader=kind && value && kind->getString()=="btf_decl_tag" &&
            value->getString()=="arg:untrusted";
        bool retained=kind && value && kind->getString()=="btf_decl_tag" &&
            (value->getString()=="arg:nonnull" || value->getString()=="arg:nullable" ||
             value->getString()=="arg:readonly");
        untrusted|=reader;conflict|=!(reader || retained);
        nonnull|=retained && value->getString()=="arg:nonnull";
        nullable|=retained && value->getString()=="arg:nullable";
      }
      // These tags survive verbatim. Recovering a layout does not discharge
      // them: ordinary loading and the cold native contract still check them.
      conflict|=(erased && !untrusted) || (nonnull && nullable);
    };
    for (DINode *node:scope->getRetainedNodes())
      if (auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
    for (Instruction &instruction:instructions(function)) {
      if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(value->getVariable());
      for (DPValue &value:instruction.getDbgValueRange())inspect(value.getVariable());
    }
    if (described && !conflict)selected.push_back(index);
  }
  if (selected.empty())return 0;
  // The saved source ABI supplies nominal identity, not current-image field
  // offsets. Import the actual native layout, including qualifiers. Nested
  // pointer targets remain nominal; unrelated object graphs add no contract.
  DIBuilder debug(*function.getParent(),true);
  ebpfos::DebugTypes native(types,debug,scope->getFile(),true);
  SmallVector<Metadata *,8> parameters;
  for (unsigned index=0;index<signature.size();++index)
    parameters.push_back(is_contained(selected,index) ?
        native.get(btf_params(prototype)[index-1].type):signature[index]);
  if (!native.supported) {debug.finalize();return 0;}
  auto &context=function.getContext();
  auto *revised=MDNode::replaceWithDistinct(scope->clone());
  ebpfos::rebaseDebugSubprogram(function,revised);scope=revised;
  DenseMap<DILocalVariable *,DILocalVariable *> variables;
  auto remap=[&](DILocalVariable *variable) {
    if (variable->getScope()!=scope || !is_contained(selected,variable->getArg()))return variable;
    auto [found,inserted]=variables.try_emplace(variable,nullptr);
    if (inserted)found->second=DILocalVariable::get(context,scope,variable->getName(),
        variable->getFile(),variable->getLine(),cast<DIType>(parameters[variable->getArg()]),
        variable->getArg(),variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations());
    return found->second;
  };
  SmallVector<Metadata *,8> retained;
  for (DINode *node:scope->getRetainedNodes())
    retained.push_back(isa<DILocalVariable>(node) ? remap(cast<DILocalVariable>(node)):node);
  for (Instruction &instruction:instructions(function)) {
    if (auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(remap(value->getVariable()));
    for (DPValue &value:instruction.getDbgValueRange())value.setVariable(remap(value.getVariable()));
  }
  scope->replaceType(DISubroutineType::get(context,scope->getType()->getFlags(),
      scope->getType()->getCC(),MDTuple::get(context,parameters)));
  scope->replaceRetainedNodes(MDTuple::get(context,retained));
  debug.finalize();
  return selected.size();
}
}
