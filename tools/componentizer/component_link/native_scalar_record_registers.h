// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "native_scalar_record_abi.h"
#include "../btf_object_layout.h"
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/IR/InstIterator.h>

namespace component_link {
// Check the original logical records and each existing scalar projection.
// Reordered fragments must not be accepted merely because widths agree.
inline bool nativeScalarRecordRegisters(llvm::Function &function,
                                       ebpfos::ImageTypes &types,unsigned id) {
  using namespace llvm;
  std::vector<ebpfos::component_link::ScalarRecordWord> words;
  if(!ebpfos::component_link::scalarRecordWords(types.image.data,id,words,function.hasFnAttribute("ebpfos.native-result2")) ||
      function.isVarArg() || function.hasFnAttribute("ebpfos.scalar-tail") ||
      function.arg_size()!=words.size())return false;
  auto *fn=types.image.type(id);auto *proto=types.image.type(fn->type);
  auto *scope=function.getSubprogram();auto *saved=function.getMetadata("ebpfos.source.value-abi");
  auto *logical=saved && saved->getNumOperands()==1 ?
      dyn_cast_or_null<DISubroutineType>(saved->getOperand(0)):nullptr;
  if(!scope || !logical || logical->getTypeArray().size()!=btf_vlen(proto)+1)return false;
  for(unsigned i=0;i<=btf_vlen(proto);++i)
    if(!ebpfos::objectParameterLayout(types,i?btf_params(proto)[i-1].type:proto->type,
        dyn_cast_or_null<DIType>(logical->getTypeArray()[i])))return false;
  bool result2=function.hasFnAttribute("ebpfos.native-result2") &&
      ebpfos::component_link::nativeResult2Type(types.image.data,proto->type) && function.getReturnType()->isIntegerTy(64);
  auto *result=ebpfos::component_link::scalarRecordType(types.image.data,proto->type);
  if(!result2 && (!result ? !function.getReturnType()->isVoidTy() :
      !function.getReturnType()->isIntegerTy(result->size*8) &&
       !(btf_is_int(result) && (btf_int_encoding(result)&BTF_INT_BOOL) &&
         function.getReturnType()->isIntegerTy(1))))return false;
  for(auto &arg:function.args()) {
    auto word=words[arg.getArgNo()];
    auto &parameter=btf_params(proto)[word.parameter];
    unsigned bits=word.record?64:ebpfos::component_link::scalarRecordScalarBits(
        ebpfos::component_link::scalarRecordType(types.image.data,parameter.type));
    if(!bits || !arg.getType()->isIntegerTy(bits))return false;
    StringRef name=btf__name_by_offset(types.image.data,parameter.name_off);bool projection=false;
    if(name.empty())return false;
    // Later assignments can reuse a source variable's name. Only its initial
    // argument descriptions, before executable work, establish the mapping.
    for(auto &instruction:function.getEntryBlock()) {
      if(isa<AllocaInst>(instruction))continue;
      if(!isa<DbgInfoIntrinsic>(instruction))break;
      auto *debug=dyn_cast<DbgValueInst>(&instruction);
      if(!debug || debug->getNumVariableLocationOps()!=1 || debug->getValue()!=&arg)continue;
      auto *variable=debug->getVariable();auto *expression=debug->getExpression();
      if(variable->getScope()!=scope || variable->getName()!=name ||
          !ebpfos::objectParameterLayout(types,parameter.type,variable->getType()))continue;
      auto fragment=expression->getFragmentInfo();
      projection|=word.record ? fragment && fragment->OffsetInBits==word.offset &&
          fragment->SizeInBits==64 && expression->getNumElements()==3 : expression->getNumElements()==0;
    }
    if(!projection)return false;
  }
  return true;
}
}
