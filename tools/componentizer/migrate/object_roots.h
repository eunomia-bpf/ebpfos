// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "field_records.h"
#include "pointer_core.h"
#include "../component_link/unit_types.h"
#include <optional>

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
  if(!value.getExpression()->getElements().empty())return;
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
 if(owner.empty()||member.empty())return result;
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
std::optional<uint64_t> containerOrigin(Value *root,DICompositeType *state) {
 std::optional<uint64_t> result;
 auto inspect=[&](auto &value) {
  if(pointerRecord(value.getVariable()->getType())!=state)return;
  auto expression=value.getExpression()->getElements();
  if(llvm::is_contained(value.location_ops(),root)&&expression.size()==4&&expression[0]==dwarf::DW_OP_constu&&
     expression[2]==dwarf::DW_OP_minus&&expression[3]==dwarf::DW_OP_stack_value)result=expression[1];
  if(expression.empty())for(auto *location:value.location_ops()) {
   int64_t offset=0;
   if(GetPointerBaseWithConstantOffset(location,offset,recordFunction(root)->getParent()->getDataLayout())==root&&offset<0)
    result=uint64_t(-offset);
  }
 };
 for(auto &instruction:instructions(*recordFunction(root))) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))inspect(*value);
  for(auto &value:instruction.getDbgValueRange())inspect(value);
 }
 // Optimized container_of can retain only the incoming member prototype and
 // a byte GEP back to the parent; its parent local may have no debug location.
 // Join the member's Source type with that exact negative parent address.
 if(!result)if(auto *argument=dyn_cast<Argument>(root)) {
  auto *scope=argument->getParent()->getSubprogram();
  if(scope&&scope->getType()) {
   auto signature=scope->getType()->getTypeArray();unsigned index=argument->getArgNo()+1;
   auto *pointer=index<signature.size()?dyn_cast_or_null<DIDerivedType>(plain(signature[index])):nullptr;
   DIType *pointee=pointer&&pointer->getTag()==dwarf::DW_TAG_pointer_type?plain(pointer->getBaseType()):nullptr;
   for(auto *node:state->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
    auto *type=plain(member->getBaseType());
    if(member->getTag()!=dwarf::DW_TAG_member||member->getOffsetInBits()%8||!member->getOffsetInBits()||!pointee||!type)continue;
    if(type!=pointee&&(type->getTag()!=pointee->getTag()||type->getName()!=pointee->getName()||type->getSizeInBits()!=pointee->getSizeInBits()))continue;
    for(auto &instruction:instructions(*argument->getParent()))if(isa<GetElementPtrInst>(instruction)) {
     int64_t offset=0;
     if(GetPointerBaseWithConstantOffset(&instruction,offset,argument->getParent()->getParent()->getDataLayout())==root&&
        offset==-int64_t(member->getOffsetInBits()/8))result=uint64_t(-offset);
    }
   }
  }
 }
 return result;
}
bool actualRecordRoot(Value *root,DICompositeType *state,StructType *shape) {
 if(rootRecord(root,false)==state)return true;
 SmallVector<Value *,8> pending{root};std::set<Value *> seen;
 while(!pending.empty()) {
  auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
  for(auto *user:value->users()) {
   if((isa<PHINode>(user)||isa<SelectInst>(user))&&user->getType()->isPointerTy()) {
    pending.push_back(cast<Value>(user));continue;
   }
   auto *gep=dyn_cast<GEPOperator>(user);if(!gep)continue;
   int64_t offset=0;
   auto *base=GetPointerBaseWithConstantOffset(value,offset,recordFunction(root)->getParent()->getDataLayout());
   if(gep->getPointerOperand()==value&&!offset&&
      (base==root||(seen.count(base)&&(isa<PHINode>(base)||isa<SelectInst>(base))))) {
    if(gep->getSourceElementType()==shape)return true;
    pending.push_back(cast<Value>(user));
   }
  }
 }
 return false;
}
std::vector<Value *> objectRoots(Function &function,StringRef owner,StringRef slot,
 DICompositeType *state,StructType *shape,std::map<Value *,uint64_t> &origins) {
 if(function.isDeclaration())return {};
 auto loads=roots(function,owner,slot);SmallVector<Value *,8> initial;
 for(auto *load:loads) {
  auto *record=rootRecord(load,false,state);
  if(!record||record==state)initial.push_back(load);
 }
 auto *scope=function.getSubprogram();
 for(auto &argument:function.args())if(argument.getType()->isPointerTy()) {
  bool described=actualRecordRoot(&argument,state,shape);
  if(scope&&scope->getType()) {
   auto signature=scope->getType()->getTypeArray();
   if(argument.getArgNo()+1<signature.size())described|=pointerRecord(signature[argument.getArgNo()+1])==state;
  }
  // Argument promotion can replace an owner argument with its loaded record
  // while retaining the old source prototype. Its complete actual GEP still
  // identifies the incoming representation, without renaming the function.
  if(described)initial.push_back(&argument);
  else if(auto offset=containerOrigin(&argument,state))origins[&argument]=*offset;
 }
 std::set<Value *> known(initial.begin(),initial.end());
 for(auto &instruction:instructions(function))if((isa<CallBase>(instruction)||isa<LoadInst>(instruction))&&instruction.getType()->isPointerTy()&&
    actualRecordRoot(&instruction,state,shape)&&known.insert(&instruction).second)initial.push_back(&instruction);
 auto result=mergedRecordRoots(function,initial);
 for(auto &[root,offset]:origins)result.push_back(root);
 return result;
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
Type *sourceFieldType(DIType *description,Module &module,std::map<DIType *,Type *> &types) {
 auto *type=plain(description);if(!type)return nullptr;
 if(auto found=types.find(type);found!=types.end())return found->second;
 auto &context=module.getContext();const auto &layout=module.getDataLayout();
 if(auto *pointer=dyn_cast<DIDerivedType>(type);pointer&&pointer->getTag()==dwarf::DW_TAG_pointer_type)
  return types[type]=PointerType::get(context,pointer->getDWARFAddressSpace().value_or(0));
 if(auto *basic=dyn_cast<DIBasicType>(type)) {
  if(basic->getEncoding()==dwarf::DW_ATE_unsigned||basic->getEncoding()==dwarf::DW_ATE_signed||basic->getEncoding()==dwarf::DW_ATE_boolean)
   return types[type]=IntegerType::get(context,basic->getSizeInBits());
  if(basic->getEncoding()==dwarf::DW_ATE_float) {
   if(basic->getSizeInBits()==32)return types[type]=Type::getFloatTy(context);
   if(basic->getSizeInBits()==64)return types[type]=Type::getDoubleTy(context);
  }
  return nullptr;
 }
 auto *record=dyn_cast<DICompositeType>(type);if(!record)return nullptr;
 if(record->getTag()==dwarf::DW_TAG_array_type) {
  auto *element=sourceFieldType(record->getBaseType(),module,types);if(!element)return nullptr;
  uint64_t stride=layout.getTypeAllocSizeInBits(element).getFixedValue();
  if(!stride)return nullptr;
  return types[type]=ArrayType::get(element,record->getSizeInBits()/stride);
 }
 if(record->getTag()!=dwarf::DW_TAG_structure_type&&record->getTag()!=dwarf::DW_TAG_class_type&&record->getTag()!=dwarf::DW_TAG_union_type)return nullptr;
 auto *result=StructType::create(context,"object.field."+record->getName().str());types[type]=result;
 SmallVector<Type *,16> cells;uint64_t position=0;Type *alternative=nullptr;
 for(auto *node:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
  if(member->getTag()!=dwarf::DW_TAG_member)continue;
  auto *field=sourceFieldType(member->getBaseType(),module,types);if(!field)return nullptr;
  if(record->getTag()==dwarf::DW_TAG_union_type) {
   if(!alternative||layout.getABITypeAlign(field)>layout.getABITypeAlign(alternative))alternative=field;
   continue;
  }
  uint64_t offset=member->getOffsetInBits()/8;
  if(offset>position)cells.push_back(ArrayType::get(Type::getInt8Ty(context),offset-position));
  cells.push_back(field);position=offset+layout.getTypeAllocSize(field).getFixedValue();
 }
 if(alternative){cells.push_back(alternative);position=layout.getTypeAllocSize(alternative).getFixedValue();}
 if(record->getSizeInBits()/8>position)cells.push_back(ArrayType::get(Type::getInt8Ty(context),record->getSizeInBits()/8-position));
 result->setBody(cells);return result;
}
StructType *sourceRecordShape(StructType *original,DICompositeType *before,
 DICompositeType *after,Module &module) {
 // Native ABI projection can erase every full-record GEP while retaining
 // Source member metadata and the original member representations. Build a
 // descriptor for those offsets; it never allocates or replaces an object.
 const auto &layout=module.getDataLayout();auto fields=recordFields(original,before,layout);
 SmallVector<Type *,64> cells;uint64_t position=0;std::map<DIType *,Type *> types;
 for(auto *node:after->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
  if(member->getTag()!=dwarf::DW_TAG_member)continue;
  auto name=layout_metadata::memberName(member);Type *type=nullptr;
  if(auto found=fields.find(name);found!=fields.end())type=found->second.type;
  else type=sourceFieldType(member->getBaseType(),module,types);
  if(!type)return nullptr;
  uint64_t offset=member->getOffsetInBits()/8;
  if(offset>position)cells.push_back(ArrayType::get(Type::getInt8Ty(module.getContext()),offset-position));
  cells.push_back(type);position=offset+layout.getTypeAllocSize(type).getFixedValue();
 }
 if(after->getSizeInBits()/8>position)cells.push_back(ArrayType::get(Type::getInt8Ty(module.getContext()),after->getSizeInBits()/8-position));
 return StructType::create(module.getContext(),cells,"object.fields."+after->getName().str(),true);
}
void debugRoot(Function &function,Value *root,DIType *type,DICompositeType *source=nullptr) {
 DenseMap<DILocalVariable *,DILocalVariable *> replacements;
 auto retain=[&](DILocalVariable *variable) {
  if(source&&pointerRecord(variable->getType())!=source)return;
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
void debugContainer(Value *incoming,Value *parent,uint64_t offset,DICompositeType *state) {
 auto replace=[&](auto &value) {
  if(pointerRecord(value.getVariable()->getType())!=state)return;
  auto expression=value.getExpression()->getElements();
  if(llvm::is_contained(value.location_ops(),incoming)&&expression.size()==4&&expression[0]==dwarf::DW_OP_constu&&expression[1]==offset&&
     expression[2]==dwarf::DW_OP_minus&&expression[3]==dwarf::DW_OP_stack_value) {
   value.replaceVariableLocationOp(incoming,parent);
   value.setExpression(DIExpression::get(parent->getContext(),{}));
  }else if(expression.empty()) {
   Value *matched=nullptr;
   for(auto *location:value.location_ops()) {
    int64_t displacement=0;
    if(GetPointerBaseWithConstantOffset(location,displacement,recordFunction(incoming)->getParent()->getDataLayout())==incoming&&
       displacement==-int64_t(offset))matched=location;
   }
   if(matched)value.replaceVariableLocationOp(matched,parent);
  }
 };
 for(auto &instruction:instructions(*recordFunction(incoming))) {
  if(auto *value=dyn_cast<DbgVariableIntrinsic>(&instruction))replace(*value);
  for(auto &value:instruction.getDbgValueRange())replace(value);
 }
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
 DIBuilder debug(module,true);debugRoot(*recordFunction(root),root,debug.createPointerType(oldState,64),newState);debug.finalize();
 for(auto access:memory) {
  if(!access.field) {
   rebaseFieldAddress(access,root,layout.getABITypeAlign(oldShape));
   report.push_back(json::Object{{"function",access.function()->getName()},{"type",newState->getName()},{"field","$object"},{"side",false}});
   continue;
  }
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
