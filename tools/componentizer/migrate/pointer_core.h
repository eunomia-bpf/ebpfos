// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../debug_linkage.h"
#include "llvm/Support/JSON.h"

namespace {
DICompositeType *pointerRecord(DIType *type) {
 auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(type));
 if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type||
    pointer->getDWARFAddressSpace().value_or(0))return nullptr;
 auto *record=dyn_cast_or_null<DICompositeType>(plain(pointer->getBaseType()));
 return record&&record->getTag()==dwarf::DW_TAG_structure_type&&!record->isForwardDecl()?
  record:nullptr;
}
bool pointerQualifiers(DIType *a,DIType *b,DICompositeType *oldRecord,DICompositeType *newRecord) {
 if(a==oldRecord&&b==newRecord)return true;
 auto *left=dyn_cast_or_null<DIDerivedType>(a),*right=dyn_cast_or_null<DIDerivedType>(b);
 if(!left||!right||left->getTag()!=right->getTag()||left->getName()!=right->getName()||
    left->getSizeInBits()!=right->getSizeInBits()||left->getAlignInBits()!=right->getAlignInBits()||
    left->getFlags()!=right->getFlags()||left->getDWARFAddressSpace()!=right->getDWARFAddressSpace()||
    left->getAnnotations().get()!=right->getAnnotations().get())return false;
 return pointerQualifiers(left->getBaseType(),right->getBaseType(),oldRecord,newRecord);
}
StructType *argumentShape(Argument &argument,DICompositeType *debug) {
 auto &layout=argument.getParent()->getParent()->getDataLayout();StructType *shape=nullptr;
 SmallVector<Value *,8> pending{&argument};std::set<Value *> seen;
 while(!pending.empty()) {
  auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
  for(auto *user:value->users())if(auto *gep=dyn_cast<GEPOperator>(user)) {
   if(gep->getPointerOperand()!=value)continue;
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),offset,layout);
   auto *type=dyn_cast<StructType>(gep->getSourceElementType());
   if(base==&argument&&!offset&&type&&type->isSized()&&
      layout.getTypeAllocSizeInBits(type)==debug->getSizeInBits()) {
    // Validate the complete source shape, including untouched pointer and
    // aggregate members. A nominal source pointer alone grants no new access.
    recordFields(type,debug,layout);
    if(shape&&shape!=type)throw std::runtime_error("ambiguous record argument shape");
    shape=type;
   }
   pending.push_back(cast<Value>(user));
  }
 }
 if(!shape)throw std::runtime_error("record argument has no complete source IR shape");
 return shape;
}
unsigned memberIndex(DICompositeType *record,const std::string &name) {
 unsigned index=0;
 for(auto *node:record->getElements())if(auto *field=dyn_cast<DIDerivedType>(node)) {
  if(field->getTag()!=dwarf::DW_TAG_member)continue;
  if(field->getName()==name)return index;
  ++index;
 }
 throw std::runtime_error("record argument field has no source index");
}
void pointerSignature(Function &function,const std::map<unsigned,DIType *> &replacements) {
 auto *scope=MDNode::replaceWithDistinct(function.getSubprogram()->clone());
 ebpfos::rebaseDebugSubprogram(function,scope);auto &context=function.getContext();
 SmallVector<Metadata *,8> signature;
 for(auto *type:scope->getType()->getTypeArray())signature.push_back(type);
 for(auto &[index,type]:replacements)signature[index]=type;
 DenseMap<DILocalVariable *,DILocalVariable *> variables;
 auto remap=[&](DILocalVariable *variable) {
  auto found=replacements.find(variable->getArg());
  if(variable->getScope()!=scope||found==replacements.end())return variable;
  auto [slot,inserted]=variables.try_emplace(variable,nullptr);
  if(inserted)slot->second=DILocalVariable::get(context,scope,variable->getName(),
   variable->getFile(),variable->getLine(),found->second,variable->getArg(),variable->getFlags(),
   variable->getAlignInBits(),variable->getAnnotations());
  return slot->second;
 };
 SmallVector<Metadata *,8> retained;
 for(auto *node:scope->getRetainedNodes())retained.push_back(isa<DILocalVariable>(node)?remap(cast<DILocalVariable>(node)):node);
 for(auto &instruction:instructions(function)) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))value->setVariable(remap(value->getVariable()));
  for(auto &value:instruction.getDbgValueRange())value.setVariable(remap(value.getVariable()));
 }
 scope->replaceType(DISubroutineType::get(context,scope->getType()->getFlags(),
  scope->getType()->getCC(),MDTuple::get(context,signature)));
 scope->replaceRetainedNodes(MDTuple::get(context,retained));
}
void relocatePointerFields(Module &before,Module &after,json::Array &rewritten) {
 auto &layout=after.getDataLayout();
 for(auto &function:after) {
  auto *original=before.getFunction(function.getName());auto *scope=function.getSubprogram();
  auto *oldScope=original?original->getSubprogram():nullptr;
  if(function.isDeclaration()||!original||original->isDeclaration()||!scope||!oldScope||
     !scope->getType()||!oldScope->getType())continue;
  auto signature=scope->getType()->getTypeArray(),oldSignature=oldScope->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1||oldSignature.size()!=original->arg_size()+1)continue;
  std::map<unsigned,DIType *> replacements;
  for(auto &argument:function.args()) {
   unsigned index=argument.getArgNo()+1;
   if(index>=oldSignature.size())continue;
   auto *old=pointerRecord(oldSignature[index]),*next=pointerRecord(signature[index]);
   if(!old||!next||old->getName().empty()||old->getName()!=next->getName())continue;
   // Ignore unchanged source layouts. Check the entire pointed-to graph before
   // deciding whether this is an offset-only change.
   std::set<std::pair<DIType *,DIType *>> seen;
   if(component_link::sameSourceType(old,next,seen))continue;
   if(function.getFunctionType()!=original->getFunctionType()||function.getCallingConv()!=original->getCallingConv()||
      !argument.getType()->isPointerTy()||argument.getType()->getPointerAddressSpace()||
      function.getAttributes().getParamAttrs(index-1)!=original->getAttributes().getParamAttrs(index-1)||
      argument.hasByValAttr()||argument.hasStructRetAttr()||argument.hasInAllocaAttr()||
      !pointerQualifiers(oldSignature[index],signature[index],old,next))
    throw std::runtime_error("changed record argument contract requires another layout policy");
   auto *oldShape=argumentShape(*original->getArg(index-1),old),*newShape=argumentShape(argument,next);
   auto previous=recordFields(oldShape,old,before.getDataLayout()),current=recordFields(newShape,next,layout);
   bool moved=false;
   if(previous.size()!=current.size())throw std::runtime_error("added or removed argument fields require another layout policy");
   for(auto &[name,field]:previous) {
    auto found=current.find(name);
    if(found==current.end()||!sameFieldType(field,found->second))
     throw std::runtime_error("changed argument field representation requires migration");
    moved|=field.offset!=found->second.offset;
   }
   if(!moved)throw std::runtime_error("changed record argument is not an offset-only layout");
   for(auto access:accesses(&argument,current,layout)) {
    IRBuilder<> builder(access.instruction);
    auto *pointer=builder.CreatePreserveStructAccessIndex(newShape,&argument,
     access.field->index,memberIndex(next,access.field->name),next);
    if(auto *store=dyn_cast<StoreInst>(access.instruction))store->setOperand(1,pointer);
    else access.instruction->setOperand(0,pointer);
    auto available=commonAlignment(before.getDataLayout().getABITypeAlign(oldShape),previous.at(access.field->name).offset);
    if(auto *load=dyn_cast<LoadInst>(access.instruction)) {
     if(load->isAtomic()&&load->getAlign()>available)throw std::runtime_error("native atomic argument alignment is insufficient");
     load->setAlignment(std::min(load->getAlign(),available));
    } else if(auto *store=dyn_cast<StoreInst>(access.instruction)) {
     if(store->isAtomic()&&store->getAlign()>available)throw std::runtime_error("native atomic argument alignment is insufficient");
     store->setAlignment(std::min(store->getAlign(),available));
    } else if((isa<AtomicRMWInst>(access.instruction)&&cast<AtomicRMWInst>(access.instruction)->getAlign()>available)||
              (isa<AtomicCmpXchgInst>(access.instruction)&&cast<AtomicCmpXchgInst>(access.instruction)->getAlign()>available))
     throw std::runtime_error("native atomic argument alignment is insufficient");
    rewritten.push_back(json::Object{{"function",function.getName()},{"type",next->getName()},{"argument",int64_t(index)},
     {"field",access.field->name},{"source_offset",int64_t(access.field->offset)},
     {"native_offset",int64_t(previous.at(access.field->name).offset)}});
   }
   replacements[index]=oldSignature[index];
  }
  if(!replacements.empty())pointerSignature(function,replacements);
 }
}
}
