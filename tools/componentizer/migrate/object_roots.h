// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "field_records.h"
#include "pointer_core.h"
#include "llvm/IR/DebugInfo.h"

namespace {
bool containsState(DIType *type,DICompositeType *state,std::set<DIType *> &seen) {
 if(!type||!seen.insert(type).second)return false;
 if(type==state)return true;
 if(auto *derived=dyn_cast<DIDerivedType>(type))return containsState(derived->getBaseType(),state,seen);
 if(auto *record=dyn_cast<DICompositeType>(type)) {
  if(containsState(record->getBaseType(),state,seen))return true;
  for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node))
   if(containsState(member->getBaseType(),state,seen))return true;
 }
 return false;
}
DICompositeType *description(Module &module,StringRef name) {
 DebugInfoFinder finder;finder.processModule(module);DICompositeType *result=nullptr;
 for(auto *type:finder.types())if(auto *record=dyn_cast<DICompositeType>(type))
  if(record->getTag()==dwarf::DW_TAG_structure_type&&!record->isForwardDecl()&&record->getName()==name) {
   if(result&&result!=record)throw std::runtime_error("ambiguous source record");
   result=record;
  }
 if(!result)throw std::runtime_error("missing complete source record");
 return result;
}
StructType *rootShape(Value *root,DICompositeType *debug,const DataLayout &layout) {
 StructType *result=nullptr;SmallVector<Value *,8> pending{root};std::set<Value *> seen;
 while(!pending.empty()) {
  auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
  for(auto *user:value->users())if(auto *gep=dyn_cast<GEPOperator>(user)) {
   if(gep->getPointerOperand()!=value)continue;
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),offset,layout);
   auto *type=dyn_cast<StructType>(gep->getSourceElementType());
   if(base==root&&!offset&&type&&type->isSized()&&layout.getTypeAllocSizeInBits(type)==debug->getSizeInBits()) {
    recordFields(type,debug,layout);
    if(result&&result!=type)throw std::runtime_error("ambiguous cached record shape");
    result=type;
   }
   pending.push_back(cast<Value>(user));
  }
 }
 if(!result)throw std::runtime_error("cached record has no complete source IR shape");
 return result;
}
DICompositeType *rootRecord(Value *root,bool required=true) {
 DICompositeType *result=nullptr;
 auto inspect=[&](auto &value) {
  if(!llvm::is_contained(value.location_ops(),root))return;
  auto *record=pointerRecord(value.getVariable()->getType());if(!record)return;
  if(result&&result!=record)throw std::runtime_error("ambiguous cached source pointer type");
  result=record;
 };
 for(auto &instruction:instructions(*cast<Instruction>(root)->getFunction())) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(*value);
  for(auto &value:instruction.getDbgValueRange())inspect(value);
 }
 if(!result&&required)throw std::runtime_error("cached pointer needs its complete source variable type");
 return result;
}
std::map<std::string,Field> opaqueSlots(DICompositeType *record,LLVMContext &context,const DataLayout &layout) {
 std::map<std::string,Field> result;
 for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
  if(member->getTag()!=dwarf::DW_TAG_member||member->isBitField()||member->getName().empty()||
     member->getOffsetInBits()%8||member->getSizeInBits()!=layout.getPointerSizeInBits())continue;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(member->getBaseType()));
  if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type||plain(pointer->getBaseType())||
     member->getOffsetInBits()+member->getSizeInBits()>record->getSizeInBits())continue;
  Field field{member->getName().str(),member->getOffsetInBits()/8,member->getSizeInBits()/8,0,
   member->getBaseType(),PointerType::get(context,0)};
  if(pointerField(field,layout)&&!result.emplace(field.name,field).second)
   throw std::runtime_error("ambiguous opaque owner slot");
 }
 return result;
}
std::vector<LoadInst *> roots(Function &function,StringRef owner,StringRef member) {
 std::vector<LoadInst *> result;auto *scope=function.getSubprogram();
 if(function.isDeclaration()||!scope||!scope->getType())return result;
 auto signature=scope->getType()->getTypeArray();
 if(signature.size()!=function.arg_size()+1)throw std::runtime_error("incomplete source function signature");
 const auto &layout=function.getParent()->getDataLayout();
 for(auto &argument:function.args()) {
  auto *record=pointerRecord(signature[argument.getArgNo()+1]);
  if(!record||record->getName()!=owner)continue;
  auto fields=opaqueSlots(record,function.getContext(),layout);
  auto found=fields.find(member.str());
  if(found==fields.end())throw std::runtime_error("owner data field is absent");
  auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(found->second.debug));
  if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type||plain(pointer->getBaseType())||
     !pointerField(found->second,layout))throw std::runtime_error("owner data slot must be an ordinary void pointer");
  for(auto &instruction:instructions(function))if(auto *load=dyn_cast<LoadInst>(&instruction)) {
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,layout);
   if(base==&argument&&offset>=0&&uint64_t(offset)==found->second.offset) {
    if(load->getType()!=found->second.type)throw std::runtime_error("owner data slot requires a complete pointer load");
    result.push_back(load);
   }
  }
 }
 return result;
}
void debugRoot(Function &function,Value *root,DIType *type) {
 DenseMap<DILocalVariable *,DILocalVariable *> replacements;
 auto retain=[&](DILocalVariable *variable) {
  if(!replacements.count(variable))replacements[variable]=DILocalVariable::get(function.getContext(),
   variable->getScope(),variable->getName(),variable->getFile(),variable->getLine(),type,
   variable->getArg(),variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations());
 };
 for(auto &instruction:instructions(function)) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
   if(llvm::is_contained(value->location_ops(),root))retain(value->getVariable());
  for(auto &value:instruction.getDbgValueRange())
   if(llvm::is_contained(value.location_ops(),root))retain(value.getVariable());
 }
 for(auto &instruction:instructions(function)) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))
   if(auto found=replacements.find(value->getVariable());found!=replacements.end())value->setVariable(found->second);
  for(auto &value:instruction.getDbgValueRange())
   if(auto found=replacements.find(value.getVariable());found!=replacements.end())value.setVariable(found->second);
 }
 auto *scope=function.getSubprogram();SmallVector<Metadata *,8> retained;
 for(auto *node:scope->getRetainedNodes()) {
  auto found=isa<DILocalVariable>(node)?replacements.find(cast<DILocalVariable>(node)):replacements.end();
  retained.push_back(found==replacements.end()?node:found->second);
 }
 scope->replaceRetainedNodes(MDTuple::get(function.getContext(),retained));
}
}
namespace {
void relocateRootFields(Module &module,LoadInst *root,DICompositeType *oldState,
 DICompositeType *newState,StructType *oldShape,StructType *newShape,
 const std::map<std::string,Field> &oldFields,const std::vector<Access> &memory,json::Array &report,
 StringRef owner={},StringRef slot={},unsigned argument=0) {
 const auto &layout=module.getDataLayout();
 for(auto kind:{LLVMContext::MD_dereferenceable,LLVMContext::MD_dereferenceable_or_null,
                LLVMContext::MD_align,LLVMContext::MD_nonnull})root->setMetadata(kind,nullptr);
 DIBuilder debug(module,true);debugRoot(*root->getFunction(),root,debug.createPointerType(oldState,64));debug.finalize();
 for(auto access:memory) {
  IRBuilder<> builder(access.instruction);auto &old=oldFields.at(access.field->name);
  auto *address=relocatedFieldPointer(builder,module,newShape,root,*access.field,old,
   memberIndex(newState,access.field->name),newState);
  Align available=commonAlignment(layout.getABITypeAlign(oldShape),old.offset);
  auto *instruction=access.instruction;
  if(auto *load=dyn_cast<LoadInst>(instruction)) {
   if(load->isAtomic()&&load->getAlign()>available)throw std::runtime_error("retained atomic field alignment is insufficient");
   load->setOperand(0,address);load->setAlignment(std::min(load->getAlign(),available));
  }else if(auto *store=dyn_cast<StoreInst>(instruction)) {
   if(store->isAtomic()&&store->getAlign()>available)throw std::runtime_error("retained atomic field alignment is insufficient");
   store->setOperand(1,address);store->setAlignment(std::min(store->getAlign(),available));
  }else {
   auto alignment=isa<AtomicRMWInst>(instruction)?cast<AtomicRMWInst>(instruction)->getAlign():cast<AtomicCmpXchgInst>(instruction)->getAlign();
   if(alignment>available)throw std::runtime_error("retained atomic field alignment is insufficient");
   instruction->setOperand(0,address);
  }
  clearFieldAliases(*instruction);
  json::Object row{{"function",instruction->getFunction()->getName()},{"type",newState->getName()},
   {"field",access.field->name},{"side",false},{"source_offset",int64_t(access.field->offset)},{"native_offset",int64_t(old.offset)}};
  if(!owner.empty()){row["owner"]=owner;row["data_field"]=slot;row["owner_argument"]=int64_t(argument);}
  report.push_back(std::move(row));
 }
}
FieldViews relocateOwnerFields(Module &before,Module &after,json::Array &report) {
 const auto &layout=after.getDataLayout();
 struct Plan {LoadInst *root;DICompositeType *oldState,*newState,*owner;std::string slot;
  unsigned argument;StructType *oldShape,*newShape;std::map<std::string,Field> oldFields,newFields;std::vector<Access> memory;};
 std::vector<Plan> plans;
 for(auto &function:after) {
  auto *original=before.getFunction(function.getName());auto *scope=function.getSubprogram();
  auto *previous=original?original->getSubprogram():nullptr;
  if(function.isDeclaration()||!original||original->isDeclaration()||!scope||!previous||
     !scope->getType()||!previous->getType())continue;
  auto signature=scope->getType()->getTypeArray(),oldSignature=previous->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1||oldSignature.size()!=original->arg_size()+1)continue;
  for(auto &instruction:instructions(function)) {
   auto *root=dyn_cast<LoadInst>(&instruction);if(!root||!root->getType()->isPointerTy())continue;
   int64_t offset=0;auto *argument=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(root->getPointerOperand(),offset,layout));
   if(!argument||offset<0||argument->getArgNo()+1>=oldSignature.size())continue;
   auto *next=rootRecord(root,false);if(!next||next->getName().empty())continue;
   unsigned index=argument->getArgNo()+1;
   auto *owner=pointerRecord(signature[index]),*oldOwner=pointerRecord(oldSignature[index]);
   if(!owner||!oldOwner||owner->getName().empty()||owner->getName()!=oldOwner->getName())continue;
   auto ownerFields=opaqueSlots(owner,function.getContext(),layout);const Field *slot=nullptr;
   for(auto &[name,field]:ownerFields)if(field.offset==uint64_t(offset)) {
    auto *type=dyn_cast_or_null<DIDerivedType>(plain(field.debug));
    if(type&&type->getTag()==dwarf::DW_TAG_pointer_type&&!plain(type->getBaseType())&&
       pointerField(field,layout)&&root->getType()==field.type)slot=&field;
   }
   if(!slot)continue;
   DICompositeType *old=nullptr;LoadInst *oldRoot=nullptr;
   for(auto *candidate:roots(*original,oldOwner->getName(),slot->name)) {
    int64_t oldOffset=0;
    if(GetPointerBaseWithConstantOffset(candidate->getPointerOperand(),oldOffset,before.getDataLayout())!=original->getArg(index-1))continue;
    auto *record=rootRecord(candidate,false);if(!record||record->getName()!=next->getName())continue;
    if(old&&old!=record)throw std::runtime_error("ambiguous original opaque record");
    old=record;oldRoot=candidate;
   }
   if(!old)continue;
   std::set<std::pair<DIType *,DIType *>> seen;
   if(component_link::sameSourceType(old,next,seen))continue;
   seen.clear();if(!component_link::sameSourceType(oldOwner,owner,seen))throw std::runtime_error("discovered owner layout changed");
   if(function.getFunctionType()!=original->getFunctionType()||function.getCallingConv()!=original->getCallingConv()||
      function.getAttributes().getParamAttrs(index-1)!=original->getAttributes().getParamAttrs(index-1))
    throw std::runtime_error("discovered owner argument contract changed");
   if(layout.getStringRepresentation()!=before.getDataLayout().getStringRepresentation())
    throw std::runtime_error("opaque field relocation needs matching source pointer ABIs");
   auto *oldShape=rootShape(oldRoot,old,before.getDataLayout()),*newShape=rootShape(root,next,layout);
   auto oldFields=recordFields(oldShape,old,before.getDataLayout()),newFields=recordFields(newShape,next,layout);
   if(oldFields.size()!=newFields.size())throw std::runtime_error("opaque additions need a side-field initialization/lifetime policy");
   bool moved=false;
   for(auto &[name,field]:oldFields) {
    auto found=newFields.find(name);
    if(found==newFields.end()||!sameFieldType(field,found->second))
     throw std::runtime_error("opaque field representation requires migration");
    moved|=field.offset!=found->second.offset;
   }
   if(!moved)throw std::runtime_error("opaque source contract is not an offset-only change");
   plans.push_back({root,old,next,owner,slot->name,index,oldShape,newShape,std::move(oldFields),std::move(newFields),{}});
   plans.back().memory=accesses(root,plans.back().newFields,layout);
  }
 }
 // Complete all discovery before changing a local debug description. Equal
 // source shapes and different owner slots never substitute for source types.
 FieldViews views;
 for(auto &plan:plans) {
  views.roots.insert(plan.root);views.shapes.insert(plan.newShape);
  views.oldStates.insert(plan.oldState);views.newStates.insert(plan.newState);
  relocateRootFields(after,plan.root,plan.oldState,plan.newState,plan.oldShape,
   plan.newShape,plan.oldFields,plan.memory,report,plan.owner->getName(),plan.slot,plan.argument);
 }
 return views;
}
void completeFieldViews(Module &module,const FieldViews &views) {
 if(views.newStates.empty())return;
 const auto &layout=module.getDataLayout();
 auto oldRecord=[&](DIType *type) {
  auto *record=dyn_cast_or_null<DICompositeType>(plain(type));if(!record)return false;
  for(auto *old:views.oldStates) {
   std::set<std::pair<DIType *,DIType *>> seen;
   if(record->getName()==old->getName()&&component_link::sameSourceType(record,old,seen))return true;
  }
  return false;
 };
 auto accounted=[&](Value *value) {
  if(isa<UndefValue>(value)||isa<PoisonValue>(value)||isa<ConstantPointerNull>(value))return true;
  if(!value->getType()->isPointerTy())return false;
  int64_t offset=0;value=GetPointerBaseWithConstantOffset(value,offset,layout);
  if(views.roots.count(value))return true;
  // Argument and global passes must already have completed their rebasing.
  // An untouched new signature or allocation cannot borrow another root's
  // successful type relocation.
  if(auto *argument=dyn_cast<Argument>(value)) {
   auto *scope=argument->getParent()->getSubprogram();if(!scope||!scope->getType())return false;
   auto signature=scope->getType()->getTypeArray();unsigned index=argument->getArgNo()+1;
   return index<signature.size()&&oldRecord(pointerRecord(signature[index]));
  }
  if(auto *global=dyn_cast<GlobalVariable>(value)) {
   SmallVector<DIGlobalVariableExpression *,2> variables;global->getDebugInfo(variables);
   return variables.size()==1&&oldRecord(variables.front()->getVariable()->getType());
  }
  return isa<UndefValue>(value)||isa<PoisonValue>(value)||isa<ConstantPointerNull>(value);
 };
 auto changed=[&](DIType *type) {
  for(auto *state:views.newStates){std::set<DIType *> seen;if(containsState(type,state,seen))return true;}
  return false;
 };
 for(auto &function:module)if(!function.isDeclaration()) {
  auto *scope=function.getSubprogram();
  if(scope&&scope->getType()) {
   auto signature=scope->getType()->getTypeArray();
   if(signature.size()&&changed(signature[0]))throw std::runtime_error("opaque state result needs another layout policy");
  }
  auto checkVariable=[&](auto &variable) {
   if(!changed(variable.getVariable()->getType()))return;
   for(auto *value:variable.location_ops())if(!accounted(value))
    throw std::runtime_error("unaccounted opaque state variable needs another layout policy");
  };
  for(auto &instruction:instructions(function)) {
   if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction))
    if(views.shapes.count(dyn_cast<StructType>(gep->getSourceElementType()))&&!accounted(gep->getPointerOperand()))
     throw std::runtime_error("unaccounted opaque state access needs another layout policy");
   if(auto *variable=dyn_cast<DbgVariableIntrinsic>(&instruction))checkVariable(*variable);
   for(auto &variable:instruction.getDbgValueRange())checkVariable(variable);
  }
 }
}
}
