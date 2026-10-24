// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Recover values from private compiler argument packets at a compiled-unit
// join. This is SSA forwarding, never a conversion of scalar address bits back
// into a pointer. Ordinary typed provider contracts and verification remain.
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Dominators.h"
#include "llvm/IR/LegacyPassManager.h"
#include "llvm/IR/Operator.h"
#include "llvm/Pass.h"
#include "llvm/Transforms/Scalar.h"
#include "transport_abi.h"
#include "packet_layout.h"
namespace component_link::compiled_import {
// Index packets with the complete argument transport, not a C record's
// pre-promotion parameter count. Neither source signature may disappear.
// Legacy units retain the existing proof when no paired transport exists.
static DISubroutineType *packetInputSignature(const Function &old,const Function &provider) {
 DISubroutineType *logical[2];unsigned index=0;
 for(auto *function:{&old,&provider}) {
  auto *record=function->getMetadata("ebpfos.source.value-abi");
  auto *signature=record && record->getNumOperands()==1 ?
    dyn_cast_or_null<DISubroutineType>(record->getOperand(0)):nullptr;
  if(!signature || !signature->getTypeArray().size())return nullptr;
  logical[index++]=signature;
 }
 auto *a=component_link::argumentTransport(old),*b=component_link::argumentTransport(provider);
 if(a && b) {
  std::set<std::pair<DIType *,DIType *>> compared;
  if(!a->getTypeArray().size() || !component_link::sameSourceType(a,b,compared,false,true))return nullptr;
  return b;
 }
 return logical[0]->getTypeArray().size()==logical[1]->getTypeArray().size() ? logical[1]:nullptr;
}
// LLVM may select fastcc for a private source call while its independently
// compiled BPF provider exports C registers. Reconstruct the private packet
// before changing that transport; an equal opaque-pointer list is insufficient.
// Both retained source signatures must describe ordinary C. Native interfaces,
// non-C source conventions and the reverse transition keep their exact ABI.
static bool packetCallingConvention(const Function &old,const Function &provider) {
 if(old.getCallingConv()==provider.getCallingConv())return true;
 if(old.getCallingConv()!=CallingConv::Fast || provider.getCallingConv()!=CallingConv::C ||
    old.isVarArg() || provider.isVarArg() || old.getAddressSpace() || provider.getAddressSpace() ||
    old.getSection()==".ksyms" || provider.getSection()==".ksyms" ||
    !Triple(old.getParent()->getTargetTriple()).isBPF() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    (!old.hasFnAttribute("ebpfos.scalar-tail") && !provider.hasFnAttribute("ebpfos.scalar-tail")) ||
    old.hasFnAttribute("ebpfos.varargs") || provider.hasFnAttribute("ebpfos.varargs"))return false;
 for(auto *function:{&old,&provider}) {
  auto *signature=logicalSignature(*function);
  if(!signature || signature->getCC()!=0)return false;
 }
 return true;
}
// A compiled BPF global normalizes its own narrow inputs. A caller's old
// extension promise may therefore be stronger than that real provider needs,
// including after packet selection changed argument positions. Keep InReg,
// opposite/new extension requirements, full-width words and native ABIs exact.
// Complete source graphs and private SSA packet values are still proved below.
static bool packetInputABI(const Function &old,const Function &provider,Type *type,
                           Attribute::AttrKind kind,bool promised,bool required) {
 if(promised==required)return true;
 auto *integer=dyn_cast<IntegerType>(type);
 return promised && !required && (kind==Attribute::SExt || kind==Attribute::ZExt) &&
   integer && integer->getBitWidth()<64 && !provider.hasLocalLinkage() &&
   old.getSection()!=".ksyms" && provider.getSection()!=".ksyms" &&
   Triple(old.getParent()->getTargetTriple()).isBPF() &&
   Triple(provider.getParent()->getTargetTriple()).isBPF();
}
static bool packetDescription(const Function &old,const Function &provider,PacketImport &plan) {
 if(!old.hasFnAttribute("ebpfos.scalar-tail") || provider.hasFnAttribute("ebpfos.scalar-tail") ||
    provider.isVarArg() || provider.arg_size()>5 || !packetLayout(old,provider.arg_size(),plan))return false;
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
   if(!packetInputABI(old,provider,provider.getFunctionType()->getParamType(index),kind,
       old.getAttributes().hasParamAttr(i,kind),provider.getAttributes().hasParamAttr(index,kind)))return false;
 }
 for(unsigned i=0;i<plan.indices.size();++i){
  unsigned index=plan.indices[i];auto attrs=provider.getAttributes().getParamAttrs(index);
  for(auto pair:{std::make_pair('s',Attribute::SExt),std::make_pair('z',Attribute::ZExt),std::make_pair('r',Attribute::InReg)})
   if(!packetInputABI(old,provider,provider.getFunctionType()->getParamType(index),pair.second,
       plan.flags[i].find(pair.first)!=std::string::npos,attrs.hasAttribute(pair.second)))return false;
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
 DominatorTree dominance(*call.getFunction());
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
       !dominance.dominates(store,&call) ||
       GetPointerBaseWithConstantOffset(address,offset,call.getModule()->getDataLayout())!=packet ||
       offset<0 || uint64_t(offset)>=stores.size()*8 || offset%8 || stores[offset/8])return false;
    stores[offset/8]=store;continue;
   }
   if(auto *intrinsic=dyn_cast<IntrinsicInst>(user)){
    if(isa<DbgInfoIntrinsic>(intrinsic))continue;
    if((intrinsic->getIntrinsicID()==Intrinsic::lifetime_start || intrinsic->getIntrinsicID()==Intrinsic::lifetime_end) &&
       address==packet &&
       (intrinsic->getIntrinsicID()==Intrinsic::lifetime_start?
        dominance.dominates(intrinsic,&call):dominance.dominates(&call,intrinsic)))continue;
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
 // Both original signatures must be retained. Opaque declarations must be
 // identical; physical pointers or a changed packet marker are insufficient.
 auto *signature=packetInputSignature(old,provider);
 if(!signature || signature->getTypeArray().size()!=provider.arg_size()+1)return nullptr;
 for(StringRef key:{"ebpfos.cursor.result","ebpfos.integer.result","ebpfos.symbol.results","ebpfos.varargs"})
  if(old.getFnAttribute(key)!=provider.getFnAttribute(key))return nullptr;
 std::set<std::pair<DIType *,DIType *>> types;
 if(!component_link::sameSourceType(logicalSignature(old),logicalSignature(provider),types,false,true))return nullptr;
 SmallVector<PacketCall,8> proofs;SmallPtrSet<const User *,16> metadata;
 for(auto &use:old.uses()){
  if(auto *call=dyn_cast<CallInst>(use.getUser())){
   if(!call->isCallee(&use))return nullptr;
   PacketCall proof;
   if(!packetValues(*call,old,plan,proof))return nullptr;
   for(unsigned i=0;i<plan.indices.size();++i){
    Type *type=provider.getFunctionType()->getParamType(plan.indices[i]);
    if(type->isPointerTy()){
     // LLVM folds ptrtoint(null) to the literal zero packet word. On BPF's
     // integral AS0 pointers that denotes NULL, without recovering an address
     // or granting any pointee/lifetime permission. All nonzero/dynamic words
     // still require the original, exactly typed SSA pointer below.
     if(auto *zero=dyn_cast<ConstantInt>(proof.words[i]);zero && zero->isZero() &&
        Triple(old.getParent()->getTargetTriple()).isBPF() &&
        Triple(provider.getParent()->getTargetTriple()).isBPF() &&
        !old.getParent()->getDataLayout().isNonIntegralPointerType(type)) {
      proof.words[i]=ConstantPointerNull::get(cast<PointerType>(type));
     }else{
      auto *bits=dyn_cast<PtrToIntOperator>(proof.words[i]);
      if(!bits || bits->getPointerOperand()->getType()!=type)return nullptr;
      proof.words[i]=bits->getPointerOperand();
     }
    }
   }
   proofs.push_back(std::move(proof));
  }else if(!metadataOnlyConstant(use.getUser(),metadata))return nullptr;
 }
 if(proofs.empty())return nullptr;
 auto *entry=Function::Create(provider.getFunctionType(),old.getLinkage(),old.getAddressSpace(),"",old.getParent());
 entry->takeName(&old);entry->setCallingConv(provider.getCallingConv());entry->setVisibility(old.getVisibility());
 entry->setDSOLocal(old.isDSOLocal());entry->setAttributes(provider.getAttributes());
 auto *scope=provider.getSubprogram();
 entry->setSubprogram(DISubprogram::get(old.getContext(),scope->getScope(),scope->getName(),
   scope->getLinkageName(),scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),
   scope->getContainingType(),scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags() & ~DINode::FlagAllCallsDescribed,
   DISubprogram::SPFlagZero,nullptr,scope->getTemplateParams(),scope->getDeclaration(),nullptr,
   scope->getThrownTypes(),scope->getAnnotations(),scope->getTargetFuncName()));
 entry->setMetadata("ebpfos.source.value-abi",provider.getMetadata("ebpfos.source.value-abi"));
 entry->setMetadata("ebpfos.source.transport-abi",provider.getMetadata("ebpfos.source.transport-abi"));
 SmallPtrSet<Function *,8> callers;
 for(auto &proof:proofs){
  auto *call=proof.call;IRBuilder<> builder(call);SmallVector<Value *,5> args(provider.arg_size(),nullptr);
  callers.insert(call->getFunction());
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
  auto *next=builder.CreateCall(entry,args);next->setCallingConv(entry->getCallingConv());
  next->setAttributes(AttributeList::get(old.getContext(),
    call->getAttributes().getFnAttrs().removeAttribute(old.getContext(),"ebpfos.scalar-tail"),
    call->getAttributes().getRetAttrs(),attrs));
  next->copyMetadata(*call);next->setDebugLoc(call->getDebugLoc());next->takeName(call);
  call->replaceAllUsesWith(next);call->eraseFromParent();
 }
 old.replaceAllUsesWith(entry);old.eraseFromParent();
 // Forwarding removed the sole reader of each proved private packet. Run
 // ordinary LLVM scalar replacement and dead-code cleanup on the affected
 // callers now, before final field analysis and ELF emission. Otherwise the
 // obsolete alloca/stores survive into BPF and its native stack frame.
 legacy::FunctionPassManager cleanup(entry->getParent());
 cleanup.add(createSROAPass(/*PreserveCFG=*/true));
 cleanup.add(createDeadCodeEliminationPass());
 cleanup.doInitialization();
 for(auto *caller:callers)cleanup.run(*caller);
 cleanup.doFinalization();
 outs()<<"restored_packet_import "<<entry->getName()<<" calls="<<proofs.size()<<'\n';return entry;
}
// Reconcile two independently selected physical layouts of the same source
// inputs. Slots retain their original source positions, and any pointer needed
// in a register must still exist as an SSA pointer, never reconstructed bits.
struct PacketSlot {unsigned width=0;Type *type=nullptr;std::string flags;};
static bool packetSlots(const Function &function,const PacketImport &plan,SmallVectorImpl<PacketSlot> &slots) {
 for(unsigned i=0;i<plan.registers.size();++i){
  Type *type=function.getFunctionType()->getParamType(i);unsigned width=0;
  if(type->isPointerTy() && !type->getPointerAddressSpace())width=64;
  else if(type->isIntegerTy())width=type->getIntegerBitWidth();
  if(!width || width>64)return false;
  auto &slot=slots[plan.registers[i]];slot.width=width;slot.type=type;
  for(auto pair:{std::make_pair('s',Attribute::SExt),std::make_pair('z',Attribute::ZExt),std::make_pair('r',Attribute::InReg)})
   if(function.getAttributes().hasParamAttr(i,pair.second))slot.flags+=pair.first;
 }
 for(unsigned i=0;i<plan.indices.size();++i){
  auto &slot=slots[plan.indices[i]];slot.width=plan.widths[i];slot.flags=plan.flags[i];
  slot.type=IntegerType::get(function.getContext(),slot.width);
 }
 for(unsigned i=0;i<function.arg_size();++i)
  for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InAlloca,
      Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
   if(function.getAttributes().hasParamAttr(i,kind))return false;
 if(!plan.indices.empty()){
  unsigned packet=plan.registers.size();
  if(!function.getFunctionType()->getParamType(packet)->isPointerTy() ||
     !function.getAttributes().hasParamAttr(packet,Attribute::ReadOnly) ||
     !function.getAttributes().hasParamAttr(packet,Attribute::NoCapture))return false;
 }
 return true;
}
// Address words and promoted scalar fields can have the same width. The
// compiler's retained packet member types distinguish their representations;
// a logical pointer must not silently become a numeric field/register.
static bool packetAddressSlots(const Function &provider,const PacketImport &layout,ArrayRef<bool> pointers) {
 DICompositeType *packet=nullptr;
 for(auto *node:provider.getSubprogram()->getRetainedNodes()){
  auto *variable=dyn_cast<DILocalVariable>(node);if(!variable || variable->getScope()!=provider.getSubprogram())continue;
  auto *type=dyn_cast_or_null<DIDerivedType>(variable->getType());
  auto *record=type && type->getTag()==dwarf::DW_TAG_pointer_type?dyn_cast_or_null<DICompositeType>(type->getBaseType()):nullptr;
  if(!record || !record->getName().starts_with("__ebpfos_scalar_tail_"))continue;
  if(packet && packet!=record)return false;packet=record;
 }
 for(unsigned i=0;i<layout.indices.size();++i){
  if(!pointers[layout.indices[i]])continue;
  if(!packet || packet->getSizeInBits()!=layout.indices.size()*64 || packet->getElements().size()!=layout.indices.size())return false;
  auto *member=dyn_cast<DIDerivedType>(packet->getElements()[i]);
  auto *bits=member?dyn_cast_or_null<DIBasicType>(member->getBaseType()):nullptr;
  if(!member || member->getTag()!=dwarf::DW_TAG_member || member->getOffsetInBits()!=i*64 ||
     member->getSizeInBits()!=64 || !bits || bits->getName()!="__ebpfos_address_bits" ||
     bits->getSizeInBits()!=64 || bits->getEncoding()!=dwarf::DW_ATE_unsigned)return false;
 }
 return true;
}
static Function *repackPacketArguments(Function &old,const Function &provider) {
 if(!provider.hasFnAttribute("ebpfos.scalar-tail") ||
    (old.getFnAttribute("ebpfos.scalar-tail")==provider.getFnAttribute("ebpfos.scalar-tail") &&
     old.getCallingConv()==provider.getCallingConv()) ||
    old.getReturnType()!=provider.getReturnType() || provider.arg_size()>5 ||
    old.getParent()->getDataLayout().getPointerSizeInBits()!=64 ||
    old.getSection()==".ksyms" || old.hasFnAttribute(Attribute::AllocSize))return nullptr;
 auto *signature=packetInputSignature(old,provider);if(!signature)return nullptr;
 unsigned count=signature->getTypeArray().size()-1;
 for(StringRef key:{"ebpfos.cursor.result","ebpfos.integer.result","ebpfos.symbol.results","ebpfos.varargs"})
  if(old.getFnAttribute(key)!=provider.getFnAttribute(key))return nullptr;
 for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg})
  if(old.getAttributes().getRetAttrs().getAttribute(kind)!=provider.getAttributes().getRetAttrs().getAttribute(kind))return nullptr;
 std::set<std::pair<DIType *,DIType *>> seenTypes;
 if(!component_link::sameSourceType(logicalSignature(old),logicalSignature(provider),seenTypes,false,true))return nullptr;
 PacketImport from,to;
 if(!packetLayout(old,count,from) || !packetLayout(provider,count,to) || to.indices.empty())return nullptr;
 SmallVector<bool,8> pointers(count,false);
 auto sourceTypes=signature->getTypeArray();
 for(unsigned i=0;i<count;++i){
  DIType *type=dyn_cast_or_null<DIType>(sourceTypes[i+1]);
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)){
   auto tag=derived->getTag();
   if(tag==dwarf::DW_TAG_pointer_type){pointers[i]=true;break;}
   if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type && tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
   type=derived->getBaseType();
  }
 }
 if(!packetAddressSlots(provider,to,pointers))return nullptr;
 // Independently compiling a definition may erase a genuinely unobserved
 // pointer input to a scalar word. Preserve every source/transport proof, and
 // pass zero in that register instead of encoding the caller's pointer. The
 // actual body and the compiler's physical debug type must both witness the
 // erasure; declaration attributes alone do not show an unused argument.
 SmallVector<bool,8> unused(count,false);
 auto physical=provider.getSubprogram()->getType()->getTypeArray();
 for(unsigned i=0;i<to.registers.size();++i){
  auto *type=provider.getFunctionType()->getParamType(i);
  unsigned index=to.registers[i];
  if(type->isPointerTy()==pointers[index])continue;
  if(!pointers[index] || !type->isIntegerTy(64) || provider.isDeclaration() ||
     provider.getSection()==".ksyms" ||
     !Triple(old.getParent()->getTargetTriple()).isBPF() ||
     !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
     physical.size()!=provider.arg_size()+1)return nullptr;
  auto *erased=dyn_cast_or_null<DIBasicType>(physical[i+1]);
  if(!erased || erased->getName()!="__ebpfos_unused_argument" ||
     erased->getSizeInBits()!=64 || erased->getEncoding()!=dwarf::DW_ATE_unsigned)return nullptr;
  for(auto *user:provider.getArg(i)->users())if(!isa<DbgInfoIntrinsic>(user))return nullptr;
  unused[index]=true;
 }
 SmallVector<PacketSlot,8> before(count),after(count);
 if(!packetSlots(old,from,before) || !packetSlots(provider,to,after))return nullptr;
 for(unsigned i=0;i<count;++i)
  if(before[i].width!=after[i].width || before[i].flags!=after[i].flags)return nullptr;
 SmallVector<PacketCall,8> proofs;SmallPtrSet<const User *,16> metadata;
 for(auto &use:old.uses()){
  auto *call=dyn_cast<CallInst>(use.getUser());
  if(!call){if(!metadataOnlyConstant(use.getUser(),metadata))return nullptr;continue;}
  if(!call->isCallee(&use) || call->getFunctionType()!=old.getFunctionType() ||
     call->getCallingConv()!=old.getCallingConv() || call->isMustTailCall() ||
     call->hasOperandBundles() || call->hasFnAttr(Attribute::AllocSize) ||
     call->getFnAttr("ebpfos.scalar-tail")!=old.getFnAttribute("ebpfos.scalar-tail"))return nullptr;
  for(unsigned index=0;index<=old.arg_size();++index)
   for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg,Attribute::ByVal,Attribute::ByRef,
       Attribute::StructRet,Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,
       Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
    if(call->getAttributes().getAttributeAtIndex(index,kind)!=old.getAttributes().getAttributeAtIndex(index,kind))return nullptr;
  PacketCall proof;proof.call=call;proof.words.resize(count,nullptr);
  for(unsigned i=0;i<from.registers.size();++i)proof.words[from.registers[i]]=call->getArgOperand(i);
  if(!from.indices.empty()){
   PacketCall packet;if(!packetValues(*call,old,from,packet))return nullptr;
   for(unsigned i=0;i<from.indices.size();++i)proof.words[from.indices[i]]=packet.words[i];
  }
  for(unsigned i=0;i<count;++i){
   auto *value=proof.words[i];if(!value)return nullptr;
   if(pointers[i] && !unused[i] && !value->getType()->isPointerTy()){
    auto *bits=dyn_cast<PtrToIntOperator>(value);
    if(!bits || bits->getPointerOperand()->getType()->getPointerAddressSpace())return nullptr;
    proof.words[i]=bits->getPointerOperand();
   }
  }
  proofs.push_back(std::move(proof));
 }
 if(proofs.empty())return nullptr;
 auto *entry=Function::Create(provider.getFunctionType(),old.getLinkage(),old.getAddressSpace(),"",old.getParent());
 entry->takeName(&old);entry->setCallingConv(provider.getCallingConv());entry->setVisibility(old.getVisibility());
 entry->setDSOLocal(old.isDSOLocal());entry->setAttributes(provider.getAttributes());
 auto *scope=provider.getSubprogram();
 entry->setSubprogram(DISubprogram::get(old.getContext(),scope->getScope(),scope->getName(),
   scope->getLinkageName(),scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),
   scope->getContainingType(),scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags() & ~DINode::FlagAllCallsDescribed,
   DISubprogram::SPFlagZero,nullptr,scope->getTemplateParams(),scope->getDeclaration(),nullptr,
   scope->getThrownTypes(),scope->getAnnotations(),scope->getTargetFuncName()));
 entry->setMetadata("ebpfos.source.value-abi",provider.getMetadata("ebpfos.source.value-abi"));
 entry->setMetadata("ebpfos.source.transport-abi",provider.getMetadata("ebpfos.source.transport-abi"));
 for(auto &proof:proofs){
  auto *call=proof.call;IRBuilder<> builder(call);
  auto scalar=[&](unsigned index,Type *type)->Value *{
   if(unused[index])return ConstantInt::get(type,0);
   Value *value=proof.words[index];
   if(value->getType()->isPointerTy())value=builder.CreatePtrToInt(value,builder.getInt64Ty());
   // First recover the old source slot's low bits, then initialize the whole
   // new word. This preserves narrow source widths and packet padding.
   value=builder.CreateTruncOrBitCast(value,IntegerType::get(old.getContext(),before[index].width));
   return builder.CreateZExtOrTrunc(value,type);
  };
  SmallVector<Value *,5> args;SmallVector<AttributeSet,5> attrs;
  for(unsigned i=0;i<to.registers.size();++i){
   unsigned index=to.registers[i];Type *type=provider.getFunctionType()->getParamType(i);
   args.push_back(type->isPointerTy()?proof.words[index]:scalar(index,type));
   AttrBuilder abi(old.getContext());
   for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::InReg})
    if(provider.getAttributes().hasParamAttr(i,kind))abi.addAttribute(kind);
   attrs.push_back(AttributeSet::get(old.getContext(),abi));
  }
  auto *storage=ArrayType::get(builder.getInt64Ty(),to.indices.size());
  IRBuilder<> allocation(&*call->getFunction()->getEntryBlock().getFirstInsertionPt());
  auto *packet=allocation.CreateAlloca(storage,nullptr,"import.scalar.tail");packet->setAlignment(Align(8));
  auto *bytes=builder.getInt64(to.indices.size()*8);builder.CreateLifetimeStart(packet,bytes);
  for(unsigned i=0;i<to.indices.size();++i)
   builder.CreateAlignedStore(scalar(to.indices[i],builder.getInt64Ty()),
      builder.CreateConstInBoundsGEP2_32(storage,packet,0,i),Align(8));
  args.push_back(packet);AttrBuilder packetAttrs(old.getContext());
  packetAttrs.addAttribute(Attribute::ReadOnly);packetAttrs.addAttribute(Attribute::NoCapture);
  attrs.push_back(AttributeSet::get(old.getContext(),packetAttrs));
  auto *next=builder.CreateCall(entry,args);next->setCallingConv(entry->getCallingConv());
  next->setAttributes(AttributeList::get(old.getContext(),call->getAttributes().getFnAttrs(),call->getAttributes().getRetAttrs(),attrs));
  next->removeFnAttr("ebpfos.scalar-tail");next->addFnAttr(provider.getFnAttribute("ebpfos.scalar-tail"));
  next->removeFnAttr(Attribute::Speculatable);next->removeFnAttr(Attribute::NoReturn);
  next->setMemoryEffects(call->getMemoryEffects() | MemoryEffects::argMemOnly(ModRefInfo::Ref));
  next->copyMetadata(*call);next->setDebugLoc(call->getDebugLoc());next->takeName(call);
  builder.CreateLifetimeEnd(packet,bytes);call->replaceAllUsesWith(next);call->eraseFromParent();
 }
 old.replaceAllUsesWith(entry);old.eraseFromParent();
 outs()<<"repacked_packet_import "<<entry->getName()<<" calls="<<proofs.size()<<'\n';return entry;
}
} // namespace component_link::compiled_import
