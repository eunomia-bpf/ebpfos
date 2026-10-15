// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Recover values from private compiler argument packets at a compiled-unit
// join. This is SSA forwarding, never a conversion of scalar address bits back
// into a pointer. Ordinary typed provider contracts and verification remain.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
namespace component_link::compiled_import {
struct PacketImport {
 SmallVector<unsigned,5> registers,indices,widths;
 SmallVector<std::string,5> flags;
};
static bool packetDescription(const Function &old,const Function &provider,PacketImport &plan) {
 auto attr=old.getFnAttribute("ebpfos.scalar-tail");
 if(!attr.isStringAttribute() || provider.hasFnAttribute("ebpfos.scalar-tail") ||
    provider.isVarArg() || old.isVarArg() || provider.arg_size()>5)return false;
 StringRef text=attr.getValueAsString();if(!text.consume_front("r") || !text.contains(';'))return false;
 auto first=text.split(';');text=first.second;
 SmallVector<StringRef,5> registers;first.first.split(registers,',',-1,false);
 SmallVector<bool,5> seen(provider.arg_size(),false);
 for(auto item:registers){
  unsigned index;if(item.getAsInteger(10,index) || index>=seen.size() || seen[index])return false;
  seen[index]=true;plan.registers.push_back(index);
 }
 while(!text.empty()){
  if(!text.contains(';'))return false;
  auto field=text.split(';');text=field.second;auto item=field.first.split(':');
  unsigned index,width;StringRef bits=item.second;
  if(item.first.getAsInteger(10,index) || index>=seen.size() || seen[index] || !bits.consume_front("i"))return false;
  auto digits=bits.take_while([](char c){return c>='0'&&c<='9';});
  if(digits.getAsInteger(10,width) || !width || width>64)return false;
  bits=bits.drop_front(digits.size());StringRef remaining=bits;
  remaining.consume_front("s");remaining.consume_front("z");remaining.consume_front("r");
  if(!remaining.empty() || (bits.contains('s') && bits.contains('z')))return false;
  seen[index]=true;plan.indices.push_back(index);plan.widths.push_back(width);plan.flags.push_back(bits.str());
 }
 if(plan.indices.empty() || old.arg_size()!=plan.registers.size()+1 ||
    llvm::any_of(seen,[](bool value){return !value;}))return false;
 auto special=[](AttributeSet attrs){
  for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
      Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
   if(attrs.hasAttribute(kind))return true;
  return false;
 };
 for(unsigned i=0;i<provider.arg_size();++i)if(special(provider.getAttributes().getParamAttrs(i)))return false;
 for(unsigned i=0;i<old.arg_size();++i)if(special(old.getAttributes().getParamAttrs(i)))return false;
 for(unsigned i=0;i<plan.registers.size();++i){
  unsigned index=plan.registers[i];
  if(old.getFunctionType()->getParamType(i)!=provider.getFunctionType()->getParamType(index))return false;
  for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg})
   if(old.getAttributes().getParamAttr(i,kind)!=provider.getAttributes().getParamAttr(index,kind))return false;
 }
 for(unsigned i=0;i<plan.indices.size();++i){
  unsigned index=plan.indices[i];auto attrs=provider.getAttributes().getParamAttrs(index);
  for(auto pair:{std::make_pair('s',Attribute::SExt),std::make_pair('z',Attribute::ZExt),std::make_pair('r',Attribute::InReg)})
   if((plan.flags[i].find(pair.first)!=std::string::npos)!=attrs.hasAttribute(pair.second))return false;
  Type *type=provider.getFunctionType()->getParamType(index);
  if(type->isPointerTy()){
   if(cast<PointerType>(type)->getAddressSpace()!=0 || plan.widths[i]!=64 || !plan.flags[i].empty())return false;
  }else if(!type->isIntegerTy(plan.widths[i]))return false;
 }
 unsigned packet=plan.registers.size();
 return old.getFunctionType()->getParamType(packet)->isPointerTy() &&
  old.getAttributes().hasParamAttr(packet,Attribute::NoCapture) &&
  old.getAttributes().hasParamAttr(packet,Attribute::ReadOnly);
}
struct PacketCall {CallInst *call;SmallVector<Value *,5> words;};
static bool packetValues(CallInst &call,const Function &old,const PacketImport &plan,PacketCall &proof) {
 if(call.getCallingConv()!=old.getCallingConv() || call.getFunctionType()!=old.getFunctionType() ||
    call.isMustTailCall() || call.hasOperandBundles() ||
    call.getFnAttr("ebpfos.scalar-tail")!=old.getFnAttribute("ebpfos.scalar-tail"))return false;
 for(unsigned index=0;index<=old.arg_size();++index)
  for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg,Attribute::ByVal,Attribute::ByRef,
      Attribute::StructRet,Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,
      Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
   if(call.getAttributes().getAttributeAtIndex(index,kind)!=old.getAttributes().getAttributeAtIndex(index,kind))return false;
 unsigned parameter=plan.registers.size();
 auto *packet=dyn_cast<AllocaInst>(call.getArgOperand(parameter));
 auto *array=packet?dyn_cast<ArrayType>(packet->getAllocatedType()):nullptr;
 if(!packet || !packet->isStaticAlloca() || packet->getAddressSpace()!=0 || !array ||
    !array->getElementType()->isIntegerTy(64) || array->getNumElements()!=plan.indices.size() ||
    !isa<ConstantInt>(packet->getArraySize()) || !cast<ConstantInt>(packet->getArraySize())->isOne())return false;
 SmallVector<Value *,8> pending{packet};SmallPtrSet<Value *,16> seen;
 SmallVector<StoreInst *,5> stores(plan.indices.size(),nullptr);
 while(!pending.empty()){
  Value *address=pending.pop_back_val();if(!seen.insert(address).second)continue;
  for(auto &use:address->uses()){
   auto *user=use.getUser();
   if(auto *gep=dyn_cast<GetElementPtrInst>(user)){
    int64_t offset=0;
    if(GetPointerBaseWithConstantOffset(gep,offset,call.getModule()->getDataLayout())!=packet ||
       offset<0 || uint64_t(offset)>=plan.indices.size()*8 || offset%8)return false;
    pending.push_back(gep);continue;
   }
   if(auto *store=dyn_cast<StoreInst>(user)){
    int64_t offset=0;
    if(use.getOperandNo()!=1 || store->isVolatile() || store->isAtomic() ||
       !store->getValueOperand()->getType()->isIntegerTy(64) ||
       store->getParent()!=call.getParent() || !store->comesBefore(&call) ||
       GetPointerBaseWithConstantOffset(address,offset,call.getModule()->getDataLayout())!=packet ||
       offset<0 || uint64_t(offset)>=stores.size()*8 || offset%8 || stores[offset/8])return false;
    stores[offset/8]=store;continue;
   }
   if(auto *intrinsic=dyn_cast<IntrinsicInst>(user)){
    if(isa<DbgInfoIntrinsic>(intrinsic))continue;
    if((intrinsic->getIntrinsicID()==Intrinsic::lifetime_start || intrinsic->getIntrinsicID()==Intrinsic::lifetime_end) &&
       intrinsic->getParent()==call.getParent() && address==packet &&
       (intrinsic->getIntrinsicID()==Intrinsic::lifetime_start?intrinsic->comesBefore(&call):call.comesBefore(intrinsic)))continue;
   }
   if(user==&call && address==packet && call.isArgOperand(&use) && call.getArgOperandNo(&use)==parameter)continue;
   return false; // Loads, captures, other calls and ambiguous stores are not private packet forwarding.
  }
 }
 proof.call=&call;
 for(auto *store:stores){if(!store)return false;proof.words.push_back(store->getValueOperand());}
 return true;
}
static Function *restorePacketArguments(Function &old,const Function &provider) {
 PacketImport plan;
 if(!packetDescription(old,provider,plan) || old.getReturnType()!=provider.getReturnType() ||
    old.getParent()->getDataLayout().getPointerSizeInBits()!=64 || old.use_empty())return nullptr;
 for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg})
  if(old.getAttributes().getRetAttrs().getAttribute(kind)!=provider.getAttributes().getRetAttrs().getAttribute(kind))return nullptr;
 // Both complete original signatures must be retained. Comparing only opaque
 // physical pointers, or changing the packet attribute, is never sufficient.
 for(const Function *function:{static_cast<const Function *>(&old),&provider}){
  auto *original=function->getMetadata("ebpfos.source.value-abi");
  if(!original || original->getNumOperands()!=1)return nullptr;
  auto *signature=dyn_cast_or_null<DISubroutineType>(original->getOperand(0));
  if(!signature || signature->getTypeArray().size()!=provider.arg_size()+1)return nullptr;
 }
 for(StringRef key:{"ebpfos.cursor.result","ebpfos.integer.result","ebpfos.symbol.results","ebpfos.varargs"})
  if(old.getFnAttribute(key)!=provider.getFnAttribute(key))return nullptr;
 std::set<std::pair<DIType *,DIType *>> types;
 if(!component_link::sameSourceType(logicalSignature(old),logicalSignature(provider),types))return nullptr;
 SmallVector<PacketCall,8> proofs;SmallPtrSet<const User *,16> metadata;
 for(auto &use:old.uses()){
  if(auto *call=dyn_cast<CallInst>(use.getUser())){
   if(!call->isCallee(&use))return nullptr;
   PacketCall proof;
   if(!packetValues(*call,old,plan,proof))return nullptr;
   for(unsigned i=0;i<plan.indices.size();++i){
    Type *type=provider.getFunctionType()->getParamType(plan.indices[i]);
    if(type->isPointerTy()){
     auto *bits=dyn_cast<PtrToIntInst>(proof.words[i]);
     if(!bits || bits->getPointerOperand()->getType()!=type)return nullptr;
     proof.words[i]=bits->getPointerOperand();
    }
   }
   proofs.push_back(std::move(proof));
  }else if(!metadataOnlyConstant(use.getUser(),metadata))return nullptr;
 }
 if(proofs.empty())return nullptr;
 auto *entry=Function::Create(provider.getFunctionType(),old.getLinkage(),old.getAddressSpace(),"",old.getParent());
 entry->takeName(&old);entry->setCallingConv(old.getCallingConv());entry->setVisibility(old.getVisibility());
 entry->setDSOLocal(old.isDSOLocal());entry->setAttributes(provider.getAttributes());
 auto *scope=provider.getSubprogram();
 entry->setSubprogram(DISubprogram::get(old.getContext(),scope->getScope(),scope->getName(),
   scope->getLinkageName(),scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),
   scope->getContainingType(),scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags() & ~DINode::FlagAllCallsDescribed,
   DISubprogram::SPFlagZero,nullptr,scope->getTemplateParams(),scope->getDeclaration(),nullptr,
   scope->getThrownTypes(),scope->getAnnotations(),scope->getTargetFuncName()));
 entry->setMetadata("ebpfos.source.value-abi",provider.getMetadata("ebpfos.source.value-abi"));
 for(auto &proof:proofs){
  auto *call=proof.call;IRBuilder<> builder(call);SmallVector<Value *,5> args(provider.arg_size(),nullptr);
  SmallVector<AttributeSet,5> attrs(provider.arg_size());
  for(unsigned i=0;i<plan.registers.size();++i){
   args[plan.registers[i]]=call->getArgOperand(i);attrs[plan.registers[i]]=call->getAttributes().getParamAttrs(i);
  }
  for(unsigned i=0;i<plan.indices.size();++i){
   unsigned index=plan.indices[i];Type *type=provider.getFunctionType()->getParamType(index);
   args[index]=type->isPointerTy()?proof.words[i]:builder.CreateTruncOrBitCast(proof.words[i],type);
   AttrBuilder abi(old.getContext());
   for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg})
    if(provider.getAttributes().hasParamAttr(index,kind))abi.addAttribute(kind);
   attrs[index]=AttributeSet::get(old.getContext(),abi);
  }
  auto *next=builder.CreateCall(entry,args);next->setCallingConv(call->getCallingConv());
  next->setAttributes(AttributeList::get(old.getContext(),
    call->getAttributes().getFnAttrs().removeAttribute(old.getContext(),"ebpfos.scalar-tail"),
    call->getAttributes().getRetAttrs(),attrs));
  next->copyMetadata(*call);next->setDebugLoc(call->getDebugLoc());next->takeName(call);
  call->replaceAllUsesWith(next);call->eraseFromParent();
 }
 old.replaceAllUsesWith(entry);old.eraseFromParent();
 outs()<<"restored_packet_import "<<entry->getName()<<" calls="<<proofs.size()<<'\n';return entry;
}
} // namespace component_link::compiled_import
