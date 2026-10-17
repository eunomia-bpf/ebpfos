// SPDX-License-Identifier: GPL-2.0-only
// Discover a source allocation/table/publication association, not its lifetime.
#pragma once
#include <llvm/ADT/DenseMap.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/IntrinsicInst.h>
#include <map>
#include <tuple>
namespace owner_path {
using namespace llvm;
struct Address {Value *base;uint64_t offset;};
static Address address(Value *value,const DataLayout &layout) {
 uint64_t offset=0;
 for(;;){
  value=value->stripPointerCasts();
  auto *gep=dyn_cast<GEPOperator>(value);if(!gep)return {value,offset};
  APInt part(layout.getIndexTypeSizeInBits(gep->getPointerOperandType()),0);
  if(!gep->accumulateConstantOffset(layout,part)||part.isNegative()||part.getActiveBits()>64||
     UINT64_MAX-offset<part.getZExtValue())return {nullptr,0};
  offset+=part.getZExtValue();value=gep->getPointerOperand();
 }
}
static bool inFactory(Instruction &instruction,StringRef factory) {
 auto location=instruction.getDebugLoc();
 return location&&location->getScope()->getSubprogram()->getName()==factory;
}
static DIDerivedType *memberAt(DICompositeType *record,uint64_t offset) {
 DIDerivedType *result=nullptr;
 for(auto *element:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(element))
  if(member->getTag()==dwarf::DW_TAG_member&&member->getOffsetInBits()==offset*8){
   if(result||member->isBitField()||member->getName().empty())return nullptr;result=member;
  }
 return result;
}
static uint64_t allocationBytes(Value *value) {
 auto *call=dyn_cast<CallBase>(value);if(!call||!call->hasRetAttr(Attribute::NoAlias))return 0;
 auto *callee=call->getCalledFunction();if(!callee)return 0;
 auto attr=call->getFnAttr(Attribute::AllocSize);
 if(!attr.isValid())attr=callee->getFnAttribute(Attribute::AllocSize);
 if(!attr.isValid())return 0;
 auto indices=attr.getAllocSizeArgs();
 auto number=[&](unsigned i)->uint64_t{
  auto *n=i<call->arg_size()?dyn_cast<ConstantInt>(call->getArgOperand(i)):nullptr;
  return n&&!n->isNegative()&&n->getValue().getActiveBits()<=64?n->getZExtValue():0;
 };
 uint64_t first=number(indices.first),second=indices.second?number(*indices.second):1;
 if(!first||!second||UINT64_MAX/first<second)return 0;return first*second;
}
struct Choice {std::string path,owner,member;json::Object evidence;};
static bool discover(Module &allocation,Function &constructor,unsigned argument,DICompositeType *root,
                     DICompositeType *table,btf *types,btf *owners,StringRef factory,Choice &choice,std::string &error) {
 auto reject=[&](StringRef reason){error=reason.str();return false;};
 if(allocation.getDataLayout()!=constructor.getParent()->getDataLayout()||
    allocation.getTargetTriple()!=constructor.getParent()->getTargetTriple())return reject("owner source target ABI differs");
 const auto &layout=allocation.getDataLayout();
 // Debug values identify source record pointers; opaque LLVM ptrs do not.
 DenseMap<Value *,SmallVector<DICompositeType *,2>> declarations;
 for(auto &function:allocation)for(auto &instruction:instructions(function))
  if(auto *debug=dyn_cast<DbgValueInst>(&instruction);debug&&!isa<DbgAssignIntrinsic>(debug)&&
      debug->getExpression()->getNumElements()==0&&debug->getNumVariableLocationOps()==1&&debug->getValue()){
   auto *pointer=sourcePointer(debug->getVariable()->getType());auto *type=pointer?record(pointer->getBaseType()):nullptr;
   if(type&&!type->getName().empty()&&debug->getValue()->getType()->isPointerTy()){
    auto &records=declarations[debug->getValue()->stripPointerCasts()];
    if(llvm::none_of(records,[&](DICompositeType *known){return known->getName()==type->getName()&&known->getSizeInBits()==type->getSizeInBits();}))records.push_back(type);
   }
  }
 auto declaration=[&](Value *value)->DICompositeType *{
  auto found=declarations.find(value->stripPointerCasts());
  return found!=declarations.end()&&found->second.size()==1?found->second[0]:nullptr;
 };
 // Follow only actual constructor pointer loads. Do not invent paths by
 // walking all kernel pointer types, whose cycles are not reachability facts.
 struct Prefix {unsigned record;std::string path;};DenseMap<Value *,Prefix> prefixes;
 unsigned rootId=uniqueRecord(types,root->getName());if(!rootId)return reject("constructor root is ambiguous");
 prefixes[constructor.getArg(argument)]={rootId,""};bool changed=true;
 while(changed){changed=false;
  for(auto &instruction:instructions(constructor))if(auto *load=dyn_cast<LoadInst>(&instruction)){
   if(!load->getType()->isPointerTy()||load->isVolatile()||load->isAtomic()||prefixes.count(load))continue;
   auto slot=address(load->getPointerOperand(),layout);auto known=prefixes.find(slot.base);
   if(!slot.base||known==prefixes.end())continue;
   auto *container=btf__type_by_id(types,known->second.record);unsigned matches=0,next=0;std::string name;
   for(unsigned i=0;i<btf_vlen(container);++i)if(!btf_member_bitfield_size(container,i)&&btf_member_bit_offset(container,i)==slot.offset*8){
    unsigned member=resolve(types,btf_members(container)[i].type);auto *pointer=btf__type_by_id(types,member);
    if(!member||!pointer||!btf_is_ptr(pointer))continue;
    next=resolve(types,pointer->type);auto *target=btf__type_by_id(types,next);
    if(!next||!target||!btf_is_struct(target))continue;
    name=btf__name_by_offset(types,btf_members(container)[i].name_off);++matches;
   }
   if(matches==1&&!name.empty()){
    auto path=known->second.path;prefixes[load]={next,path.empty()?name:path+"."+name};changed=true;
   }
  }
 }
 using Key=std::tuple<std::string,std::string,std::string>;std::map<Key,json::Object> candidates;
 for(auto &function:allocation)for(auto &instruction:instructions(function)){
  auto *store=dyn_cast<StoreInst>(&instruction);
  if(!store||!inFactory(*store,factory)||store->isVolatile()||store->isAtomic()||!store->getValueOperand()->getType()->isPointerTy())continue;
  Value *value=store->getValueOperand()->stripPointerCasts();auto *owner=declaration(value);
  uint64_t bytes=allocationBytes(value);if(!owner||!bytes||bytes*8!=owner->getSizeInBits())continue;
  unsigned ownerId=uniqueRecord(owners,owner->getName());if(!ownerId||btf__type_by_id(owners,ownerId)->size!=bytes)continue;
  auto slot=address(store->getPointerOperand(),layout);if(!slot.base)continue;
  auto *container=declaration(slot.base);if(!container)continue;
  auto *published=memberAt(container,slot.offset);if(!published||!sourcePointer(published->getBaseType()))continue;
  for(auto &use:instructions(function)){
   auto *gep=dyn_cast<GetElementPtrInst>(&use);
   if(!gep||!isa<StructType>(gep->getSourceElementType())||!isa<StructType>(gep->getResultElementType())||
      layout.getTypeAllocSize(gep->getSourceElementType())!=bytes||layout.getTypeAllocSize(gep->getResultElementType())*8!=table->getSizeInBits())continue;
   auto target=address(gep,layout);if(target.base!=value)continue;
   auto *member=memberAt(owner,target.offset);auto *operations=member?record(member->getBaseType()):nullptr;
   Field fieldInfo;
   if(!operations||operations->getName()!=table->getName()||operations->getSizeInBits()!=table->getSizeInBits()||
      !field(owners,ownerId,member->getName(),fieldInfo)||fieldInfo.offset!=target.offset)continue;
   for(auto &entry:prefixes){
    auto *reached=btf__type_by_id(types,entry.second.record);Field publication;
    if(container->getName()!=btf__name_by_offset(types,reached->name_off)||
       !field(types,entry.second.record,published->getName(),publication)||publication.offset!=slot.offset)continue;
    auto path=entry.second.path;if(!path.empty())path+='.';path+=published->getName();
    Key key{path,owner->getName().str(),member->getName().str()};
    auto *allocator=cast<CallBase>(value)->getCalledFunction();
    // This report outlives the parsed allocation module. JSON StringRefs
    // would otherwise borrow names from its freed value symbol table.
    candidates.try_emplace(key,json::Object{{"factory",factory.str()},{"allocation_function",allocator->getName().str()},
       {"allocation_bytes",bytes},{"publication_function",function.getName().str()},{"publication_record",container->getName().str()},
       {"publication_member",published->getName().str()},{"publication_byte_offset",slot.offset},
       {"publication_line",store->getDebugLoc().getLine()},{"lifetime_proof",false}});
   }
  }
 }
 if(candidates.size()!=1)return reject(candidates.empty()?"no supported allocation/table/publication path":"ambiguous allocation/table/publication paths");
 choice.path=std::get<0>(candidates.begin()->first);choice.owner=std::get<1>(candidates.begin()->first);
 choice.member=std::get<2>(candidates.begin()->first);choice.evidence=std::move(candidates.begin()->second);return true;
}
}
