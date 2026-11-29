// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "field_records.h"
#include "pointer_core.h"
#include "../component_link/unit_types.h"

namespace {
Function *recordFunction(Value *root) {
 if(auto *argument=dyn_cast<Argument>(root))return argument->getParent();
 return cast<Instruction>(root)->getFunction();
}
DICompositeType *description(Module &module,StringRef name) {
 DICompositeType *result=nullptr;
 for(auto *record:component_link::sourceRecords(module))
  if(record->getTag()==dwarf::DW_TAG_structure_type&&record->getName()==name) {
   result=record;
  }
 if(!result)throw std::runtime_error("missing complete source record");
 return result;
}
StructType *rootShape(Value *root,DICompositeType *debug,const DataLayout &layout,bool required=true) {
 StructType *result=nullptr;SmallVector<Value *,8> pending{root};std::set<Value *> seen;
 while(!pending.empty()) {
  auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
  for(auto *user:value->users())if(auto *gep=dyn_cast<GEPOperator>(user)) {
   if(gep->getPointerOperand()!=value)continue;
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(gep->getPointerOperand(),offset,layout);
   auto *type=dyn_cast<StructType>(gep->getSourceElementType());
   if(base==root&&!offset&&type&&type->isSized()&&layout.getTypeAllocSizeInBits(type)==debug->getSizeInBits()) {
    recordFields(type,debug,layout);
    result=type;
   }
   pending.push_back(cast<Value>(user));
  }
 }
 if(!result&&required)throw std::runtime_error("cached record has no complete source IR shape");
 return result;
}
DICompositeType *rootRecord(Value *root,bool required=true,DICompositeType *expected=nullptr) {
 DICompositeType *result=nullptr;
 auto inspect=[&](auto &value) {
  if(!llvm::is_contained(value.location_ops(),root))return;
  auto *record=pointerRecord(value.getVariable()->getType());if(!record)return;
  result=record;
 };
 for(auto &instruction:instructions(*recordFunction(root))) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(*value);
  for(auto &value:instruction.getDbgValueRange())inspect(value);
 }
 // Optimized expressions need not retain a named local for the loaded slot.
 // The supplied owner descriptor already identifies the intended Source
 // record; its full GEP shape can retain that same representation directly.
 if(!result&&expected&&rootShape(root,expected,recordFunction(root)->getParent()->getDataLayout(),false))
  result=expected;
 if(!result&&required)throw std::runtime_error("cached pointer needs its complete source variable type in "+
  recordFunction(root)->getName().str());
 return result;
}
std::map<std::string,Field> opaqueSlots(DICompositeType *record,LLVMContext &context,const DataLayout &layout) {
 std::map<std::string,Field> result;
 for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
  if(member->getTag()!=dwarf::DW_TAG_member||member->isBitField()||member->getName().empty()||
     member->getOffsetInBits()%8||member->getSizeInBits()!=layout.getPointerSizeInBits())continue;
  auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(member->getBaseType()));
  if(!pointer||pointer->getTag()!=dwarf::DW_TAG_pointer_type||
     member->getOffsetInBits()+member->getSizeInBits()>record->getSizeInBits())continue;
  Field field{member->getName().str(),member->getOffsetInBits()/8,member->getSizeInBits()/8,0,
   member->getBaseType(),PointerType::get(context,0)};
  if(pointerField(field,layout))result.emplace(field.name,field);
 }
 return result;
}
std::vector<LoadInst *> roots(Function &function,StringRef owner,StringRef member) {
 std::vector<LoadInst *> result;auto *scope=function.getSubprogram();
 if(function.isDeclaration()||!scope||!scope->getType())return result;
 auto signature=scope->getType()->getTypeArray();
 const auto &layout=function.getParent()->getDataLayout();
 for(auto &argument:function.args()) {
  if(argument.getArgNo()+1>=signature.size())continue;
  auto *record=pointerRecord(signature[argument.getArgNo()+1]);
  if(!record||record->getName()!=owner)continue;
  auto fields=opaqueSlots(record,function.getContext(),layout);
  auto found=fields.find(member.str());
  if(found==fields.end())throw std::runtime_error("owner data field is absent");
  for(auto &instruction:instructions(function))if(auto *load=dyn_cast<LoadInst>(&instruction)) {
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),offset,layout);
   if(base==&argument&&offset>=0&&uint64_t(offset)==found->second.offset) {
    result.push_back(load);
   }
  }
 }
 return result;
}
std::vector<Value *> mergedRecordRoots(Function &function,ArrayRef<Value *> initial) {
 std::set<Value *> origins(initial.begin(),initial.end());std::set<Instruction *> merges;
 SmallVector<Value *,16> pending(initial.begin(),initial.end());
 while(!pending.empty()) {
  auto *value=pending.pop_back_val();
  for(auto *user:value->users())if(isa<PHINode>(user)||isa<SelectInst>(user)) {
   auto *merge=cast<Instruction>(user);
   if(merge->getType()->isPointerTy()&&merges.insert(merge).second)pending.push_back(merge);
  }
 }
 // A merge retains the configured whole-record representation when all its
 // pointer inputs have that representation. Discover loops before resolving
 // their inputs, so a loop-carried owner pointer remains the same SSA value.
 bool changed=true;
 while(changed) {
  changed=false;
  for(auto it=merges.begin();it!=merges.end();) {
   auto *merge=*it;bool same=true;
   for(auto &operand:merge->operands())if(operand->getType()->isPointerTy()) {
    auto *input=dyn_cast<Instruction>(operand.get());
    if(!origins.count(operand.get())&&!(input&&merges.count(input))&&
       !isa<ConstantPointerNull>(operand.get())&&!isa<UndefValue>(operand.get()))same=false;
   }
   if(!same){it=merges.erase(it);changed=true;}else ++it;
  }
 }
 std::vector<Value *> result(initial.begin(),initial.end());
 for(auto &instruction:instructions(function))if(merges.count(&instruction))result.push_back(&instruction);
 return result;
}
std::vector<Instruction *> ownerRoots(Function &function,StringRef owner,StringRef slot) {
 auto loads=roots(function,owner,slot);SmallVector<Value *,8> initial(loads.begin(),loads.end());
 std::vector<Instruction *> result;
 for(auto *value:mergedRecordRoots(function,initial))result.push_back(cast<Instruction>(value));
 return result;
}
std::vector<Value *> objectRoots(Function &function,StringRef owner,StringRef slot,
 DICompositeType *state,StructType *shape) {
 if(function.isDeclaration())return {};
 auto loads=roots(function,owner,slot);SmallVector<Value *,8> initial;
 for(auto *load:loads) {
  auto *record=rootRecord(load,false,state);
  if(!record||record==state)initial.push_back(load);
 }
 auto *scope=function.getSubprogram();
 for(auto &argument:function.args())if(argument.getType()->isPointerTy()) {
  bool described=rootRecord(&argument,false)==state;
  if(scope&&scope->getType()) {
   auto signature=scope->getType()->getTypeArray();
   if(argument.getArgNo()+1<signature.size())described|=pointerRecord(signature[argument.getArgNo()+1])==state;
  }
  // Argument promotion can replace an owner argument with its loaded record
  // while retaining the old source prototype. Its complete actual GEP still
  // identifies the incoming representation, without renaming the function.
  SmallVector<Value *,8> pending{&argument};std::set<Value *> seen;
  while(!pending.empty()&&!described) {
   auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
   for(auto *user:value->users())if(auto *gep=dyn_cast<GEPOperator>(user)) {
    int64_t offset=0;
    if(gep->getPointerOperand()==value&&
       GetPointerBaseWithConstantOffset(value,offset,function.getParent()->getDataLayout())==&argument&&!offset) {
     described|=gep->getSourceElementType()==shape;
     pending.push_back(cast<Value>(user));
    }
   }
  }
  if(described)initial.push_back(&argument);
 }
 return mergedRecordRoots(function,initial);
}
StructType *ownerShape(Module &module,StringRef owner,StringRef slot,DICompositeType *state) {
 // One configured owner slot denotes the same Source record throughout its
 // module. Offset-zero readers can contain only a load, with no named local
 // or typed GEP; recover their representation from another complete user.
 for(auto &function:module) {
  for(auto &argument:function.args())if(argument.getType()->isPointerTy()&&rootRecord(&argument,false)==state)
   if(auto *shape=rootShape(&argument,state,module.getDataLayout(),false))return shape;
  for(auto *root:ownerRoots(function,owner,slot))
   if(rootRecord(root,false,state)==state)
    if(auto *shape=rootShape(root,state,module.getDataLayout(),false))return shape;
  // Unoptimized reference modules retain out-of-line accessors, whose Source
  // return type and complete caller GEP describe that same owner record.
  for(auto &instruction:instructions(function))if(auto *call=dyn_cast<CallBase>(&instruction)) {
   auto *callee=call->getCalledFunction();auto *scope=callee?callee->getSubprogram():nullptr;
   if(!scope||!scope->getType())continue;
   auto signature=scope->getType()->getTypeArray();
   if(signature.size()&&pointerRecord(signature[0])==state)
    if(auto *shape=rootShape(call,state,module.getDataLayout(),false))return shape;
  }
 }
 return nullptr;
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
void relocateRootFields(Module &module,Value *root,DICompositeType *oldState,
 DICompositeType *newState,StructType *oldShape,StructType *newShape,
 const std::map<std::string,Field> &oldFields,const std::vector<Access> &memory,json::Array &report,
 StringRef owner={},StringRef slot={},unsigned argument=0) {
 const auto &layout=module.getDataLayout();
 if(auto *instruction=dyn_cast<Instruction>(root))
  for(auto kind:{LLVMContext::MD_dereferenceable,LLVMContext::MD_dereferenceable_or_null,
                LLVMContext::MD_align,LLVMContext::MD_nonnull})instruction->setMetadata(kind,nullptr);
 DIBuilder debug(module,true);debugRoot(*recordFunction(root),root,debug.createPointerType(oldState,64));debug.finalize();
 for(auto access:memory) {
  IRBuilder<> builder(access.insertion());auto &old=oldFields.at(access.field->name);
  auto *address=relocatedFieldPointer(builder,module,newShape,root,*access.field,old,
   memberIndex(newState,access.field->name),newState);
  address=fieldSlicePointer(builder,address,access);
  Align available=fieldSliceAlignment(commonAlignment(layout.getABITypeAlign(oldShape),old.offset),access);
  bool projected=rebaseFieldAddress(access,address,available);
  if(!projected) {
  auto *instruction=access.instruction;
  if(auto *load=dyn_cast<LoadInst>(instruction)) {
   load->setOperand(0,address);load->setAlignment(std::min(load->getAlign(),available));
  }else if(auto *store=dyn_cast<StoreInst>(instruction)) {
   store->setOperand(1,address);store->setAlignment(std::min(store->getAlign(),available));
  }else {
   if(auto *atomic=dyn_cast<AtomicRMWInst>(instruction))atomic->setAlignment(std::min(atomic->getAlign(),available));
   else {auto *compare=cast<AtomicCmpXchgInst>(instruction);compare->setAlignment(std::min(compare->getAlign(),available));}
   instruction->setOperand(0,address);
  }
  clearFieldAliases(*instruction);
  }
  json::Object row{{"function",access.function()->getName()},{"type",newState->getName()},
   {"field",access.field->name},{"side",false},{"source_offset",int64_t(access.field->offset+access.within)},{"native_offset",int64_t(old.offset+access.within)}};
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
    old=record;oldRoot=candidate;
   }
   if(!old)continue;
   std::set<std::pair<DIType *,DIType *>> seen;
   if(component_link::sameSourceType(old,next,seen))continue;
   seen.clear();
   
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
}
