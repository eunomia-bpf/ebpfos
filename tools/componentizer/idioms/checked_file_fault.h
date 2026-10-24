// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_debug_types.h"
#include "llvm/IR/IntrinsicInst.h"

namespace ebpfos {
// The source body is effect-free before instrumentation. Its file argument
// comes from the real native file operation; an iterator supplies the same
// live object contract for independent stock admission. No buffer substitutes
// for a kernel file. The source-effects comparison still uses original IR.
inline llvm::Function *checkedFileFaultExit(llvm::Function &root,ImageTypes &types) {
  using namespace llvm;
  auto &module=*root.getParent();auto &context=module.getContext();
  auto *scope=root.getSubprogram();
  if(!scope || !scope->getType() || scope->getType()->getTypeArray().size()!=root.arg_size()+1 || root.arg_empty())return nullptr;
  auto *source=dyn_cast_or_null<DIType>(scope->getType()->getTypeArray()[1]);
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(source)) {
    if(derived->getTag()==dwarf::DW_TAG_pointer_type) {source=derived->getBaseType();break;}
    source=derived->getBaseType();
  }
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(source))source=derived->getBaseType();
  auto *record=dyn_cast_or_null<DICompositeType>(source);
  if(!record || record->getTag()!=dwarf::DW_TAG_structure_type || record->getName()!="file")return nullptr;
  constexpr const char *name="bpf_ebpfos_file_view_revoke";
  auto ids=types.image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return nullptr;
  auto *native=types.image.type(ids.front()),*proto=types.image.type(native->type);
  if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=1)return nullptr;
  auto *result=types.image.type(types.image.strip(proto->type));
  auto *pointer=types.image.type(types.image.strip(btf_params(proto)[0].type));
  auto *pointee=pointer && btf_is_ptr(pointer) ? types.image.type(types.image.strip(pointer->type)) : nullptr;
  if(!result || !btf_is_int(result) || result->size!=4 || btf_int_bits(result)!=32 ||
     btf_int_encoding(result)!=BTF_INT_SIGNED || !pointee || !btf_is_struct(pointee) || StringRef(btf__name_by_offset(types.image.data,pointee->name_off))!="file")return nullptr;
  auto *physical=FunctionType::get(Type::getInt32Ty(context),{PointerType::get(context,0)},false);
  auto *entry=module.getFunction(name);
  if(entry && (!entry->isDeclaration() || entry->getFunctionType()!=physical || entry->getCallingConv()!=CallingConv::C ||
      entry->getAddressSpace() || entry->isWeakForLinker() || entry->hasAvailableExternallyLinkage()))return nullptr;
  DIBuilder debug(module,true);auto *file=debug.createFile("checked-file-fault",".");DebugTypes imported(types,debug,file,true);
  auto *signature=dyn_cast_or_null<DISubroutineType>(imported.get(native->type));
  if(!signature || !imported.supported){debug.finalize();return nullptr;}
  // The only new source use of argument zero is the typed failure operation.
  // Describe the actual native file layout, never a diagnostic allocation.
  auto *filePointer=cast<DIType>(signature->getTypeArray()[1]);
  SmallVector<Metadata *,8> parameters;
  for(unsigned i=0;i<scope->getType()->getTypeArray().size();++i)
    parameters.push_back(i==1 ? filePointer : scope->getType()->getTypeArray()[i]);
  scope->replaceType(debug.createSubroutineType(debug.getOrCreateTypeArray(parameters)));
  auto *tags=MDTuple::get(context,{MDTuple::get(context,{MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:trusted")})});
  auto *variable=DILocalVariable::get(context,scope,"file",scope->getFile(),scope->getLine(),filePointer,1,DINode::FlagArtificial,0,tags);
  auto replace=[&](DILocalVariable *old) {return old->getScope()==scope && old->getArg()==1 ? variable : old;};
  SmallVector<Metadata *,8> retained;bool found=false;
  for(auto *node:scope->getRetainedNodes()) {
    if(auto *old=dyn_cast<DILocalVariable>(node)){auto *next=replace(old);retained.push_back(next);found|=next==variable;}
    else retained.push_back(node);
  }
  if(!found)retained.push_back(variable);scope->replaceRetainedNodes(MDTuple::get(context,retained));
  for(auto &instruction:instructions(root)) {
    if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
    for(auto &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
  }
  for(auto attribute:{Attribute::ReadNone,Attribute::ReadOnly,Attribute::WriteOnly,Attribute::NoCapture})root.removeParamAttr(0,attribute);
  if(!entry)entry=Function::Create(physical,GlobalValue::ExternalLinkage,name,module);
  entry->setSection(".ksyms");entry->setDSOLocal(false);entry->setMemoryEffects(MemoryEffects::unknown());
  entry->setSubprogram(debug.createFunction(file,name,name,file,0,signature,0,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  debug.finalize();return entry;
}
}
