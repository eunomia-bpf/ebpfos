// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf/btf_object_layout.h"
#include "../native_set/forwarded_trusted_arguments.h"

namespace component_link {
using ebpfos::ImageTypes;
using ebpfos::objectParameterLayout;
// Compile against an explicitly selected native entry's existing interface.
// This narrows the global BPF precondition; it does not bless its callers.
// Source offsets and types stay intact. The ordinary verifier checks the
// body and every BPF caller; the native linker checks these requirements too.
inline bool describeNativeEntryArguments(llvm::Function &function, ImageTypes &types) {
 using namespace llvm;
 auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
 auto *scope=function.getSubprogram();
 if(ids.size()!=1 || function.isDeclaration() || function.isVarArg() ||
     function.getCallingConv()!=CallingConv::C || function.getAddressSpace() ||
     !scope || !scope->getType())return false;
 auto *native=types.image.type(ids.front()),*proto=types.image.type(native->type);
 auto signature=scope->getType()->getTypeArray();
 if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=function.arg_size() ||
     signature.size()!=function.arg_size()+1 ||
     !objectParameterLayout(types,proto->type,dyn_cast_or_null<DIType>(signature[0])))return false;
 SmallVector<unsigned,4> selected;
 for(Argument &argument:function.args()) {
  unsigned index=argument.getArgNo();auto *source=dyn_cast_or_null<DIType>(signature[index+1]);
  unsigned id=btf_params(proto)[index].type;
  if(!objectParameterLayout(types,id,source))return false;
  if(!argument.getType()->isPointerTy())continue;
  // Qualified, sized, nullable and scoped native pointers need their own
  // explicit composition. A record's name or size alone is insufficient.
  auto *pointer=types.image.type(types.image.strip(id));
  auto *record=pointer && btf_is_ptr(pointer) ? types.image.type(pointer->type):nullptr;
  if(argument.getType()->getPointerAddressSpace() || argument.hasByValAttr() ||
      argument.hasStructRetAttr() || argument.hasInAllocaAttr() || argument.hasPreallocatedAttr() ||
      !record || !btf_is_struct(record) || !record->size ||
      ebpfos::native_set::nativeParameterHasContracts(types,ids.front(),native->type,index))return false;
  StringRef name=btf__name_by_offset(types.image.data,btf_params(proto)[index].name_off);
  if(name.ends_with("__nullable") || name.ends_with("__opt") ||
      (index+1<function.arg_size() && StringRef(btf__name_by_offset(types.image.data,
          btf_params(proto)[index+1].name_off)).ends_with("__sz")))return false;
  // Never erase or replace an explicit source contract.
  bool conflict=false;
  auto inspect=[&](DILocalVariable *variable) {
   if(variable->getScope()==scope && variable->getArg()==index+1)
    conflict|=variable->getType()!=source || !variable->getAnnotations().empty();
  };
  for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))inspect(variable);
  for(Instruction &instruction:instructions(function)) {
   if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(value->getVariable());
   for(DPValue &value:instruction.getDbgValueRange())inspect(value.getVariable());
  }
  if(conflict)return false;
  selected.push_back(index+1);
 }
 if(selected.empty())return false;
 auto &context=function.getContext();
 auto *tags=MDTuple::get(context,{MDTuple::get(context,{
     MDString::get(context,"btf_decl_tag"),MDString::get(context,"arg:trusted")})});
 DenseMap<DILocalVariable *,DILocalVariable *> replacements;
 auto replace=[&](DILocalVariable *variable) {
  if(variable->getScope()!=scope || !is_contained(selected,variable->getArg()))return variable;
  auto [entry,inserted]=replacements.try_emplace(variable,nullptr);
  if(inserted)entry->second=DILocalVariable::get(context,scope,variable->getName(),
      variable->getFile(),variable->getLine(),variable->getType(),variable->getArg(),
      variable->getFlags(),variable->getAlignInBits(),tags);
  return entry->second;
 };
 SmallVector<Metadata *,8> retained;SmallVector<unsigned,4> described;
 for(DINode *node:scope->getRetainedNodes()) {
  if(auto *variable=dyn_cast<DILocalVariable>(node)) {
   auto *next=replace(variable);retained.push_back(next);
   if(next!=variable)described.push_back(next->getArg());
  } else retained.push_back(node);
 }
 // Optimized debug locations may omit an otherwise live formal entirely.
 // Its source signature still supplies the complete, compared declaration.
 for(unsigned index:selected)if(!is_contained(described,index))
  retained.push_back(DILocalVariable::get(context,scope,function.getArg(index-1)->getName(),
      scope->getFile(),scope->getLine(),cast<DIType>(signature[index]),index,
      DINode::FlagArtificial,0,tags));
 scope->replaceRetainedNodes(MDTuple::get(context,retained));
 for(Instruction &instruction:instructions(function)) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(replace(value->getVariable()));
  for(DPValue &value:instruction.getDbgValueRange())value.setVariable(replace(value.getVariable()));
 }
 return true;
}
}
