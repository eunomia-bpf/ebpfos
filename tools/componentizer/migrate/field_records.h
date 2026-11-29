// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/Analysis/ValueTracking.h"
#include "../component_link/unit_types.h"
#include "layout_metadata.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Operator.h"
#include "llvm/Support/Alignment.h"
#include <map>
#include <set>
#include <vector>
#include <stdexcept>
#include <functional>
using namespace llvm;
namespace {
void nativeStorageBinding(GlobalVariable &output,const GlobalVariable &source) {
 // Kernel Native objects cannot use ELF interposition/GOT data references.
 // Preserve their source binding; BPF imports keep their existing convention.
 if(!Triple(output.getParent()->getTargetTriple()).isBPF()) {
  output.setVisibility(source.getVisibility());
  output.setDSOLocal(source.isDSOLocal());
 }
}
DIType *plain(DIType *type) {
 while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)) {
  auto tag=derived->getTag();
  if(tag!=dwarf::DW_TAG_const_type&&tag!=dwarf::DW_TAG_volatile_type&&
     tag!=dwarf::DW_TAG_restrict_type&&tag!=dwarf::DW_TAG_typedef)break;
  type=derived->getBaseType();
 }
 return type;
}
std::set<std::string> names(GlobalVariable &global) {
 SmallVector<DIGlobalVariableExpression *,2> info;global.getDebugInfo(info);
 std::set<std::string> result;if(info.empty())return result;
 auto *type=dyn_cast_or_null<DICompositeType>(plain(info[0]->getVariable()->getType()));
 if(type)for(auto *node:type->getElements())if(auto *field=dyn_cast<DIDerivedType>(node))
  if(field->getTag()==dwarf::DW_TAG_member)result.insert(layout_metadata::memberName(field));
 return result;
}
std::map<std::string,uint64_t> offsets(GlobalVariable &global) {
 SmallVector<DIGlobalVariableExpression *,2> info;global.getDebugInfo(info);
 std::map<std::string,uint64_t> result;if(info.empty())return result;
 auto *type=dyn_cast_or_null<DICompositeType>(plain(info[0]->getVariable()->getType()));
 if(type)for(auto *node:type->getElements())if(auto *field=dyn_cast<DIDerivedType>(node))
  if(field->getTag()==dwarf::DW_TAG_member)result[layout_metadata::memberName(field)]=field->getOffsetInBits();
 return result;
}
struct Field {std::string name;uint64_t offset,size;unsigned index;DIType *debug;Type *type;StructType *owner=nullptr;};
bool scalarInteger(const Field &field) {
 auto *scalar=dyn_cast_or_null<DIBasicType>(plain(field.debug));
 return scalar && (field.size==1||field.size==2||field.size==4||field.size==8) &&
  scalar->getSizeInBits()==field.size*8 && field.type->isIntegerTy(field.size*8) &&
  (scalar->getEncoding()==dwarf::DW_ATE_unsigned||scalar->getEncoding()==dwarf::DW_ATE_signed);
}
bool pointerField(const Field &field,const DataLayout &layout) {
 auto *pointer=dyn_cast_or_null<DIDerivedType>(plain(field.debug));
 return pointer && pointer->getTag()==dwarf::DW_TAG_pointer_type &&
  !pointer->getDWARFAddressSpace().value_or(0) && field.type->isPointerTy() &&
  !field.type->getPointerAddressSpace() && pointer->getSizeInBits()==field.size*8 &&
  layout.getTypeSizeInBits(field.type)==field.size*8;
}
bool sameFieldType(const Field &a,const Field &b) {
 std::set<std::pair<DIType *,DIType *>> seen;
 std::set<std::pair<Type *,Type *>> irSeen;
 return a.size==b.size && component_link::sameUnitType(a.type,b.type,irSeen) &&
  component_link::sameSourceType(a.debug,b.debug,seen);
}
struct Record {GlobalVariable *global;DIGlobalVariableExpression *debug;std::map<std::string,Field> fields;};
std::map<std::string,Field> recordFields(StructType *type,DICompositeType *debug,const DataLayout &layout) {
 if(!type||!type->isSized()||!debug||debug->getTag()!=dwarf::DW_TAG_structure_type||debug->isForwardDecl()||
    debug->getSizeInBits()!=layout.getTypeAllocSizeInBits(type))throw std::runtime_error("incomplete source record");
 std::map<std::string,Field> result;auto *positions=layout.getStructLayout(type);
 for(auto *node:debug->getElements())if(auto *member=dyn_cast<DIDerivedType>(node)) {
  if(member->getTag()!=dwarf::DW_TAG_member)continue;
  auto bits=member->getSizeInBits();
  if(!member->getBaseType()||member->isBitField()||
     member->getOffsetInBits()%8||bits%8)
   throw std::runtime_error("field relocation needs complete byte-aligned members");
  unsigned index=type->getNumElements();
  for(unsigned i=0;i<type->getNumElements();++i)
   if(positions->getElementOffsetInBits(i)==member->getOffsetInBits()&&type->getElementType(i)->isSized()&&
      !layout.getTypeAllocSizeInBits(type->getElementType(i)).isScalable()&&
      layout.getTypeAllocSizeInBits(type->getElementType(i))==bits)index=i;
  if(index==type->getNumElements())throw std::runtime_error("source field has no exact IR cell");
  Field field{layout_metadata::memberName(member),member->getOffsetInBits()/8,bits/8,index,member->getBaseType(),type->getElementType(index)};
  field.owner=type;
  result.emplace(field.name,field);
 }
 return result;
}
Record record(GlobalVariable &global,const DataLayout &layout) {
 SmallVector<DIGlobalVariableExpression *,2> info;global.getDebugInfo(info);
 auto *debug=dyn_cast_or_null<DICompositeType>(plain(info[0]->getVariable()->getType()));
 return {&global,info[0],recordFields(dyn_cast<StructType>(global.getValueType()),debug,layout)};
}
bool retention(User *value,std::set<User *> seen={}) {
 if(!seen.insert(value).second)return false;
 if(auto *global=dyn_cast<GlobalVariable>(value))return global->getName()=="llvm.used"||global->getName()=="llvm.compiler.used";
 if(!isa<Constant>(value)||value->use_empty())return false;
 for(auto *user:value->users())if(!retention(user,seen))return false;
 return true;
}
struct Access {
 Instruction *instruction;Field *field;uint64_t within=0;
 // FieldBase changes only a dynamic GEP's base. FusedField carries the
 // original byte-index terms after removing the logical record displacement.
 enum Address {Memory,FieldBase,FusedField,PointerOperand} address=Memory;
 SmallVector<std::pair<Value *,APInt>,4> terms;
 Function *origin=nullptr;
 unsigned operand=0;
 Function *function()const{return origin?origin:instruction->getFunction();}
 Instruction *insertion()const {
  if(address==PointerOperand)if(auto *phi=dyn_cast<PHINode>(instruction))
   return phi->getIncomingBlock(operand)->getTerminator();
  return instruction;
 }
};
Value *fieldSlicePointer(IRBuilder<> &builder,Value *field,const Access &access) {
 Value *offset=builder.getInt64(access.within);
 for(auto &[index,stride]:access.terms)
  offset=builder.CreateAdd(offset,builder.CreateMul(builder.CreateSExtOrTrunc(index,builder.getInt64Ty()),ConstantInt::get(builder.getContext(),stride)));
 return access.within||!access.terms.empty()?builder.CreateGEP(builder.getInt8Ty(),field,offset):field;
}
Align fieldSliceAlignment(Align available,const Access &access) {
 available=commonAlignment(available,access.within);
 for(auto &[index,stride]:access.terms)available=commonAlignment(available,stride.getZExtValue());
 return available;
}
void clearFieldMemoryAliases(Instruction &instruction) {
 for(auto kind:{LLVMContext::MD_tbaa,LLVMContext::MD_tbaa_struct,
               LLVMContext::MD_alias_scope,LLVMContext::MD_noalias})instruction.setMetadata(kind,nullptr);
}
void relocatedAddressUsers(Value *address,Align available,const DataLayout &layout) {
 SmallVector<Value *,16> pending{address};std::set<Value *> seen;
 while(!pending.empty()) {
  auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
  layout_metadata::RecordAddress location(value,layout);
  auto alignment=commonAlignment(available,location.constant.getZExtValue());
  for(auto &[index,stride]:location.variables)alignment=commonAlignment(alignment,stride.getZExtValue());
  for(auto *user:value->users()) {
   if(isa<GEPOperator>(user)||isa<PHINode>(user)||isa<SelectInst>(user)||isa<CastInst>(user)) {
    if(cast<Value>(user)->getType()->isPointerTy())pending.push_back(cast<Value>(user));
    continue;
   }
   Instruction *memory=nullptr;
   if(auto *load=dyn_cast<LoadInst>(user);load&&load->getPointerOperand()==value) {
    load->setAlignment(std::min(load->getAlign(),alignment));memory=load;
   }else if(auto *store=dyn_cast<StoreInst>(user);store&&store->getPointerOperand()==value) {
    store->setAlignment(std::min(store->getAlign(),alignment));memory=store;
   }else if(auto *atomic=dyn_cast<AtomicRMWInst>(user);atomic&&atomic->getPointerOperand()==value) {
    atomic->setAlignment(std::min(atomic->getAlign(),alignment));memory=atomic;
   }else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(user);atomic&&atomic->getPointerOperand()==value) {
    atomic->setAlignment(std::min(atomic->getAlign(),alignment));memory=atomic;
   }else if(auto *call=dyn_cast<CallBase>(user)) {
    for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==value)
     if(auto original=call->getParamAlign(i))call->addParamAttr(i,Attribute::getWithAlignment(call->getContext(),std::min(*original,alignment)));
    memory=call;
   }
   if(memory)clearFieldMemoryAliases(*memory);
  }
 }
}
bool rebaseFieldAddress(const Access &access,Value *pointer,Align available) {
 if(access.address==Access::Memory)return false;
 if(access.address==Access::PointerOperand) {
  auto *instruction=access.instruction;
  instruction->setOperand(access.operand,pointer);
  if(auto *call=dyn_cast<CallBase>(instruction)) {
   unsigned argument=call->getArgOperandNo(&call->getOperandUse(access.operand));
   if(auto original=call->getParamAlign(argument))
    call->addParamAttr(argument,Attribute::getWithAlignment(call->getContext(),std::min(*original,available)));
  }
  if(instruction->getType()->isPointerTy())
   relocatedAddressUsers(instruction,available,instruction->getModule()->getDataLayout());
  clearFieldMemoryAliases(*instruction);
  return true;
 }
 auto *gep=cast<GetElementPtrInst>(access.instruction);
 if(access.address==Access::FieldBase)gep->setOperand(0,pointer);
 relocatedAddressUsers(gep,available,gep->getModule()->getDataLayout());
 if(access.address==Access::FusedField){gep->replaceAllUsesWith(pointer);gep->eraseFromParent();}
 return true;
}
Field *sourceGepField(const GEPOperator &gep,std::map<std::string,Field> &fields) {
 if(gep.getNumIndices()<2)return nullptr;
 auto first=gep.idx_begin();auto *element=dyn_cast<ConstantInt>(first->get());
 auto *member=dyn_cast<ConstantInt>((first+1)->get());
 if(!element||!element->isZero()||!member)return nullptr;
 for(auto &[name,field]:fields)
  if(gep.getSourceElementType()==field.owner&&member->getZExtValue()==field.index)return &field;
 return nullptr;
}
std::vector<Access> accesses(Value *root,std::map<std::string,Field> &fields,const DataLayout &layout,
 const std::set<User *> *boundCalls=nullptr,uint64_t origin=0) {
 std::vector<Access> result;std::set<Value *> seen;
 std::set<std::pair<Instruction *,unsigned>> operands;
 SmallVector<Value *,16> pending{root};
 while(!pending.empty()) {
  auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
  for(auto *user:value->users()) {
   if(retention(user))continue;
   if(boundCalls&&boundCalls->count(user)&&value==root)continue;
   if(auto *intrinsic=dyn_cast<IntrinsicInst>(user);
      intrinsic&&intrinsic->getIntrinsicID()==Intrinsic::threadlocal_address&&
      intrinsic->getArgOperand(0)==value) {
    pending.push_back(intrinsic);continue;
   }
   // Preserve an original pointer NULL test; it neither escapes the object
   // nor depends on its member layout.
   if(auto *compare=dyn_cast<ICmpInst>(user);value==root&&compare&&compare->isEquality()&&
      ((compare->getOperand(0)==value&&isa<ConstantPointerNull>(compare->getOperand(1)))||
       (compare->getOperand(1)==value&&isa<ConstantPointerNull>(compare->getOperand(0)))))continue;
   if(auto *gep=dyn_cast<GEPOperator>(user)) {
    if(gep->getPointerOperand()!=value)throw std::runtime_error("dynamic object reference needs another side-storage policy");
    if(!gep->hasAllConstantIndices()) {
     layout_metadata::RecordAddress location(cast<Value>(user),layout);
     auto *field=sourceGepField(*gep,fields);
     auto *addressBase=location.base;
     if(auto *intrinsic=dyn_cast<IntrinsicInst>(addressBase);intrinsic&&intrinsic->getIntrinsicID()==Intrinsic::threadlocal_address)addressBase=intrinsic->getArgOperand(0);
     if(addressBase==root&&field&&isa<GetElementPtrInst>(user)) {
      Access access{cast<Instruction>(user),field,location.constant.getZExtValue()+origin-field->offset,Access::FusedField};
      for(auto &[index,stride]:location.variables)access.terms.push_back({index,stride});
      access.origin=access.instruction->getFunction();result.push_back(std::move(access));continue;
     }
     int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(value,offset,layout);
     offset+=origin;
     if(auto *intrinsic=dyn_cast<IntrinsicInst>(base);intrinsic&&intrinsic->getIntrinsicID()==Intrinsic::threadlocal_address)base=intrinsic->getArgOperand(0);
     for(Value *anchor=value;auto *parent=dyn_cast<GEPOperator>(anchor);anchor=parent->getPointerOperand())
      if((field=sourceGepField(*parent,fields)))break;
     if(!field)for(auto &[name,candidate]:fields)
      if(offset>=0&&uint64_t(offset)>=candidate.offset&&uint64_t(offset)-candidate.offset<candidate.size&&gep->getSourceElementType()!=candidate.owner)field=&candidate;
     if(base==root&&field&&gep->getSourceElementType()!=field->owner&&isa<GetElementPtrInst>(user)) {
      Access access{cast<Instruction>(user),field,uint64_t(offset)-field->offset,Access::FieldBase};
      access.origin=access.instruction->getFunction();result.push_back(std::move(access));continue;
     }
     errs()<<"field reference: "<<*user<<'\n';
     throw std::runtime_error("dynamic object reference needs another side-storage policy");
    }
    pending.push_back(cast<Value>(user));continue;
   }
   auto *endpoint=dyn_cast<Instruction>(user);
   auto *call=dyn_cast_or_null<CallBase>(endpoint);
   bool addressUse=(call&&!isa<DbgInfoIntrinsic>(call))||isa_and_nonnull<SelectInst>(endpoint)||
    isa_and_nonnull<PHINode>(endpoint)||isa_and_nonnull<ReturnInst>(endpoint)||
    isa_and_nonnull<PtrToIntInst>(endpoint)||isa_and_nonnull<ICmpInst>(endpoint)||
    (isa_and_nonnull<StoreInst>(endpoint)&&cast<StoreInst>(endpoint)->getValueOperand()==value);
   if(addressUse) {
    // A field address passed to the original callee retains that field's
    // representation. Rebase this operand, leaving other uses and arguments
    // of the same call independent, including multiple fields of one record.
    int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(value,offset,layout);
    offset+=origin;
    if(auto *intrinsic=dyn_cast<IntrinsicInst>(base);intrinsic&&intrinsic->getIntrinsicID()==Intrinsic::threadlocal_address)base=intrinsic->getArgOperand(0);
    Field *field=nullptr;
    for(Value *anchor=value;auto *parent=dyn_cast<GEPOperator>(anchor);anchor=parent->getPointerOperand())
     if((field=sourceGepField(*parent,fields)))break;
    if(!field&&isa<GEPOperator>(value))for(auto &[name,candidate]:fields)
     if(offset>=0&&uint64_t(offset)>=candidate.offset&&uint64_t(offset)-candidate.offset<candidate.size)field=&candidate;
    bool projected=false;
    if(origin&&base==root&&!offset)
     for(auto &use:endpoint->operands())if(use.get()==value&&(!call||call->isArgOperand(&use))) {
      if(operands.insert({endpoint,use.getOperandNo()}).second) {
       Access access{endpoint,nullptr,0,Access::PointerOperand};access.operand=use.getOperandNo();
       result.push_back(std::move(access));
      }
      projected=true;
     }
    if(base==root&&field&&offset>=0&&uint64_t(offset)>=field->offset&&uint64_t(offset)-field->offset<field->size)
     for(auto &use:endpoint->operands())if(use.get()==value&&(!call||call->isArgOperand(&use))) {
      if(operands.insert({endpoint,use.getOperandNo()}).second) {
       Access access{endpoint,field,uint64_t(offset)-field->offset,Access::PointerOperand};
       access.operand=use.getOperandNo();result.push_back(std::move(access));
      }
      projected=true;
     }
    if(projected)continue;
   }
   Instruction *memory=dyn_cast<Instruction>(user);Value *pointer=nullptr;Type *type=nullptr;
   if(auto *load=dyn_cast_or_null<LoadInst>(memory)){pointer=load->getPointerOperand();type=load->getType();}
   else if(auto *store=dyn_cast_or_null<StoreInst>(memory)){pointer=store->getPointerOperand();type=store->getValueOperand()->getType();}
   else if(auto *atomic=dyn_cast_or_null<AtomicRMWInst>(memory)){pointer=atomic->getPointerOperand();type=atomic->getValOperand()->getType();}
   else if(auto *atomic=dyn_cast_or_null<AtomicCmpXchgInst>(memory)){pointer=atomic->getPointerOperand();type=atomic->getNewValOperand()->getType();}
   else if(isa<DbgInfoIntrinsic>(user))continue;
   if(pointer!=value||!type) {
    errs()<<"field reference from "<<root->getName()<<": "<<*user<<'\n';
    throw std::runtime_error("escaping, pointer-store or aggregate object reference needs another policy");
   }
   int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(pointer,offset,layout);
   offset+=origin;
   if(auto *intrinsic=dyn_cast<IntrinsicInst>(base);
      intrinsic&&intrinsic->getIntrinsicID()==Intrinsic::threadlocal_address)
    base=intrinsic->getArgOperand(0);
   Field *field=nullptr;
   auto width=layout.getTypeStoreSize(type).getFixedValue();
   for(auto &[name,candidate]:fields)if(offset>=0&&uint64_t(offset)>=candidate.offset&&
      uint64_t(offset)-candidate.offset+width<=candidate.size)field=&candidate;
   if(base!=root||!field) {
    errs()<<"field access in "<<memory->getFunction()->getName()<<" offset="<<offset<<
     " bytes="<<width<<" base_matches="<<(base==root)<<": "<<*memory<<'\n';
    throw std::runtime_error("access crosses a source field boundary");
   }
   result.push_back({memory,field,uint64_t(offset)-field->offset});
  }
 }
 return result;
}
std::vector<Access> accesses(Record &record,const DataLayout &layout) {
 return accesses(record.global,record.fields,layout);
}
void unit(Module &module,DIGlobalVariableExpression *variable) {
 DIScope *scope=variable->getVariable()->getScope();DICompileUnit *cu=nullptr;
 while(scope) {
  if((cu=dyn_cast<DICompileUnit>(scope)))break;
  if(auto *function=dyn_cast<DISubprogram>(scope)){cu=function->getUnit();break;}
  scope=scope->getScope();
 }
 if(cu) {
  auto *units=module.getOrInsertNamedMetadata("llvm.dbg.cu");
  for(auto *existing:units->operands())if(existing==cu)return;
  units->addOperand(cu);
 }
}
void originalWrites(Record &before,const DataLayout &layout,GlobalVariable *native,Module &next,
 const std::set<User *> *boundCalls=nullptr,const std::set<Argument *> *arguments=nullptr) {
 auto &context=next.getContext();
 auto memory=accesses(before.global,before.fields,layout,boundCalls);
 if(arguments)for(auto *argument:*arguments) {
  auto indirect=accesses(argument,before.fields,layout,boundCalls);
  memory.insert(memory.end(),indirect.begin(),indirect.end());
 }
 for(auto access:memory) {
  if(isa<LoadInst>(access.instruction))continue;
  if(access.address==Access::PointerOperand) {
   if(auto *call=dyn_cast<CallBase>(access.instruction)) {
    unsigned argument=call->getArgOperandNo(&call->getOperandUse(access.operand));
    if(call->onlyReadsMemory()||call->paramHasAttr(argument,Attribute::ReadOnly)||call->paramHasAttr(argument,Attribute::ReadNone))continue;
   }else if(!access.instruction->getType()->isPointerTy())continue;
  }
  if(access.address==Access::FieldBase||access.address==Access::FusedField||
     (access.address==Access::PointerOperand&&access.instruction->getType()->isPointerTy()&&
      !isa<CallBase>(access.instruction))) {
   bool writes=false;SmallVector<Value *,16> pending{access.instruction};std::set<Value *> seen;
   while(!pending.empty()&&!writes) {
    auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
    for(auto *user:value->users()) {
     if(isa<GEPOperator>(user)||isa<PHINode>(user)||isa<SelectInst>(user)||isa<CastInst>(user)) {
      if(cast<Value>(user)->getType()->isPointerTy())pending.push_back(cast<Value>(user));
     }else if(auto *store=dyn_cast<StoreInst>(user))writes|=store->getPointerOperand()==value;
     else if(auto *atomic=dyn_cast<AtomicRMWInst>(user))writes|=atomic->getPointerOperand()==value;
     else if(auto *atomic=dyn_cast<AtomicCmpXchgInst>(user))writes|=atomic->getPointerOperand()==value;
     else if(auto *call=dyn_cast<CallBase>(user);call&&!call->onlyReadsMemory())
      for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==value)
       writes|=!call->paramHasAttr(i,Attribute::ReadOnly)&&!call->paramHasAttr(i,Attribute::ReadNone);
    }
   }
   if(!writes)continue;
  }
  auto *function=next.getFunction(access.function()->getName());
  if(!function||function->isDeclaration())continue;
  SmallVector<Metadata *,8> writes;
  if(auto *existing=function->getMetadata("ebpfos.side.writes"))
   for(auto &entry:existing->operands())writes.push_back(entry.get());
  writes.push_back(MDNode::get(context,{ValueAsMetadata::get(native),MDString::get(context,access.field->name)}));
  function->setMetadata("ebpfos.side.writes",MDNode::get(context,writes));
 }
}

}
