// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "import_abi.h"
#include <algorithm>
#include <vector>

namespace component_link::compiled_import {
// IPO can remove an unused pointer to an incomplete C record. That missing
// source formal grants no object access to a surviving register. Recover a
// unique, ordered projection from the full original signature to the
// retained argument transport. Every surviving source type still needs its
// ordinary layout, and every physical pointer keeps its original description.
inline bool projectedRecordArguments(const Function &function,
                                     SmallVectorImpl<unsigned> &indices) {
 auto *logical=logicalSignature(function);
 auto *transport=component_link::argumentTransport(function);
 auto *scope=function.getSubprogram();
 if(!logical || !transport || !scope || !scope->getType() || function.isVarArg() ||
    function.getAddressSpace() || function.getSection()==".ksyms" ||
    function.hasFnAttribute("ebpfos.scalar-tail") ||
    logical->getTypeArray().size()<=function.arg_size()+1 ||
    transport->getTypeArray().size()!=function.arg_size()+1 ||
    scope->getType()->getTypeArray().size()!=function.arg_size()+1)return false;
 auto source=logical->getTypeArray(),physical=transport->getTypeArray();
 for(const Argument &argument:function.args()) {
  unsigned i=argument.getArgNo();
  auto *type=dyn_cast_or_null<DIType>(physical[i+1]);
  if(!completeArgumentRecord(type) ||
     !component_link::parameterTypeMatches(type,argument.getType(),function.getParent()->getDataLayout()) ||
     (argument.getType()->isPointerTy() && !component_link::unchangedPointerTransport(function,i)))return false;
 }
 auto matches=[&](unsigned i,unsigned j) {
  auto *type=dyn_cast_or_null<DIType>(source[i+1]);
  if(!completeArgumentRecord(type))return false;
  std::set<std::pair<DIType *,DIType *>> seen;
  return component_link::sameSourceType(type,dyn_cast_or_null<DIType>(physical[j+1]),seen);
 };
 auto skipped=[&](unsigned i) {
  auto *type=dyn_cast_or_null<DIType>(source[i+1]);
  if(completeArgumentRecord(type))return true;
  // An incomplete by-value record has no established source register ABI.
  // Only a vanished, uncontracted pointer may lack its object layout.
  while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)) {
   if(!alias->getAnnotations().empty())return false;
   unsigned tag=alias->getTag();
   if(tag==dwarf::DW_TAG_pointer_type) {
    if(alias->getSizeInBits()!=64 || alias->getDWARFAddressSpace())return false;
    type=alias->getBaseType();
    while(auto *qualifier=dyn_cast_or_null<DIDerivedType>(type)) {
     unsigned q=qualifier->getTag();
     if(!qualifier->getAnnotations().empty() || (q!=dwarf::DW_TAG_typedef &&
        q!=dwarf::DW_TAG_const_type && q!=dwarf::DW_TAG_volatile_type && q!=dwarf::DW_TAG_restrict_type))return false;
     type=qualifier->getBaseType();
    }
    auto *record=dyn_cast_or_null<DICompositeType>(type);
    return record && record->isForwardDecl() && record->getAnnotations().empty();
   }
   if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
      tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return false;
   type=alias->getBaseType();
  }
  return false;
 };
 unsigned m=source.size()-1,n=physical.size()-1;
 std::vector<std::vector<unsigned>> ways(m+1,std::vector<unsigned>(n+1));
 ways[0][0]=1;
 auto add=[](unsigned &target,unsigned value){target=std::min(2u,target+value);};
 for(unsigned i=0;i<m;++i)
  for(unsigned j=0;j<=n;++j) {
   if(skipped(i))add(ways[i+1][j],ways[i][j]);
   if(j<n && matches(i,j))add(ways[i+1][j+1],ways[i][j]);
  }
 if(ways[m][n]!=1)return false;
 indices.resize(n);
 for(unsigned i=m,j=n;j;--i) {
  if(!i)return false;
  if(ways[i-1][j-1] && matches(i-1,j-1))indices[--j]=i-1;
 }
 return true;
}
inline bool completeProjectedArgumentRecords(const Function &caller,
                                            const Function &provider) {
 if(provider.isDeclaration() || caller.getFunctionType()!=provider.getFunctionType() ||
    caller.getCallingConv()!=provider.getCallingConv())return false;
 SmallVector<unsigned,8> left,right;
 return projectedRecordArguments(caller,left) && projectedRecordArguments(provider,right) && left==right;
}
} // namespace component_link::compiled_import
