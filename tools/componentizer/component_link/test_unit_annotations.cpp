// SPDX-License-Identifier: GPL-2.0-only
// Empty producer annotation tuples carry no contract. Actual tags still do.
#include "unit_types.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Module.h"
#include <cassert>
#include <iostream>
using namespace llvm;
int main() {
 LLVMContext context;Module module("source-annotations",context);DIBuilder debug(module);
 auto *word=debug.createBasicType("unsigned long",64,dwarf::DW_ATE_unsigned);
 auto none=DINodeArray();auto empty=DINodeArray(MDTuple::get(context,{}));
 auto tag=[&](StringRef name){return DINodeArray(MDTuple::get(context,{MDTuple::get(context,{
  MDString::get(context,"btf_type_tag"),MDString::get(context,name)})}));};
 auto trusted=tag("trusted"),untrusted=tag("untrusted");
 auto pointer=[&](DINodeArray a){return DIDerivedType::get(context,dwarf::DW_TAG_pointer_type,
  "",nullptr,0,nullptr,word,64,0,0,std::nullopt,DINode::FlagZero,nullptr,a);};
 unsigned controls=0;
 for(auto [a,b,expected]:{std::tuple{none,empty,true},std::tuple{empty,none,true},
   std::tuple{empty,empty,true},std::tuple{trusted,trusted,true},
   std::tuple{none,trusted,false},std::tuple{empty,trusted,false},
   std::tuple{trusted,untrusted,false}}) {
  std::set<std::pair<DIType*,DIType*>> seen;
  assert(component_link::sameSourceType(pointer(a),pointer(b),seen)==expected);++controls;
 }
 debug.finalize();std::cout<<controls<<" source-annotation controls pass (host only)\n";
}
