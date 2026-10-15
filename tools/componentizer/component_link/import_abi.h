// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "unit_types.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/TargetParser/Triple.h"
namespace component_link::compiled_import {
using namespace llvm;
static DISubroutineType *logicalSignature(const Function &function)
{
 if(auto *original=function.getMetadata("ebpfos.source.value-abi"))
  if(original->getNumOperands()==1)return dyn_cast_or_null<DISubroutineType>(original->getOperand(0));
 auto *scope=function.getSubprogram();return scope?scope->getType():nullptr;
}
static bool completeArgumentRecords(const Function &function)
{
 auto *signature=logicalSignature(function);if(!signature)return false;
 auto types=signature->getTypeArray();
 auto unqualified=[](DIType *type){
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)){
   auto tag=derived->getTag();
   if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type && tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
   type=derived->getBaseType();
  }return type;
 };
 for(unsigned i=1;i<types.size();++i){
  auto *type=unqualified(dyn_cast_or_null<DIType>(types[i]));
  if(auto *pointer=dyn_cast_or_null<DIDerivedType>(type))
   if(pointer->getTag()==dwarf::DW_TAG_pointer_type)type=unqualified(pointer->getBaseType());
  if(auto *record=dyn_cast_or_null<DICompositeType>(type))if(record->isForwardDecl())return false;
 }return true;
}
static bool sameRegisterABI(const Function &left,const Function &right,bool erasedResult=false)
{
 // These attributes affect the physical argument/result convention. Source
 // layout matching cannot repair an incompatible call instruction.
 for(unsigned index=erasedResult?1:0;index<=left.arg_size();++index){
  auto a=index?left.getAttributes().getParamAttrs(index-1):left.getAttributes().getRetAttrs();
  auto b=index?right.getAttributes().getParamAttrs(index-1):right.getAttributes().getRetAttrs();
  for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,Attribute::InReg,
                Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync})
   if(a.getAttribute(kind)!=b.getAttribute(kind))return false;
 }return true;
}
static bool discardedResult(const Function &caller,const Function &provider)
{
 auto *a=caller.getFunctionType(),*b=provider.getFunctionType();
 if(!a->getReturnType()->isIntegerTy() || !b->getReturnType()->isVoidTy() ||
    a->isVarArg() || b->isVarArg() || a->params()!=b->params() || caller.use_empty())return false;
 for(auto *user:caller.users()) {
  auto *call=dyn_cast<CallInst>(user);
  if(!call || call->getCalledFunction()!=&caller || call->getFunctionType()!=a ||
     !call->use_empty() || call->isMustTailCall())return false;
 }
 return true;
}
// Constant source witnesses are not runtime address uses. Walk every user:
// global storage (even unreferenced/external), instructions and aliases escape.
// Keep the complete constant/metadata graph and retarget only its symbol leaf.
static bool metadataOnlyConstant(const User *value,SmallPtrSetImpl<const User *> &seen)
{
 if(!isa<Constant>(value) || isa<GlobalValue>(value))return false;
 if(!seen.insert(value).second)return true;
 for(auto *user:value->users())if(!metadataOnlyConstant(user,seen))return false;
 return value->isUsedByMetadata() || !value->use_empty();
}
static bool unusedPointerUses(const Function &function)
{
 SmallPtrSet<const User *,16> seen;
 for(auto &use:function.uses()){
  if(auto *call=dyn_cast<CallInst>(use.getUser())){
   if(!call->isCallee(&use) || call->getCalledFunction()!=&function ||
      call->getFunctionType()!=function.getFunctionType() || call->isMustTailCall() ||
      call->hasOperandBundles())return false;
  }else if(!metadataOnlyConstant(use.getUser(),seen))return false;
 }
 return true;
}
static bool unusedPointerArguments(const Function &caller,const Function &provider)
{
 auto *a=caller.getFunctionType(),*b=provider.getFunctionType();
 if(a->isVarArg() || b->isVarArg() || a->getReturnType()!=b->getReturnType() ||
    a->getNumParams()!=b->getNumParams() || caller.use_empty())return false;
 bool changed=false;
 for(unsigned i=0;i<a->getNumParams();++i){
  auto *from=a->getParamType(i),*to=b->getParamType(i);
  if(from==to)continue;
  auto *pointer=dyn_cast<PointerType>(from);
  if(!pointer || pointer->getAddressSpace()!=0 || !to->isIntegerTy(64) ||
     caller.getParent()->getDataLayout().getPointerSizeInBits()!=64)return false;
  // Inspect the actual provider body, not readnone/nocapture, a declaration,
  // or a source type alone. Even comparison, encoding or forwarding observes
  // the value. No kernel address crosses into a scalar register: pass zero.
  for(auto *user:provider.getArg(i)->users())if(!isa<DbgInfoIntrinsic>(user))return false;
  changed=true;
 }
 return changed && unusedPointerUses(caller);
}
static Function *bindUnusedPointerArguments(Function &old,const Function &provider)
{
 auto &context=old.getContext();
 auto *entry=Function::Create(provider.getFunctionType(),old.getLinkage(),old.getAddressSpace(),"",old.getParent());
 entry->takeName(&old);entry->setCallingConv(old.getCallingConv());
 entry->setVisibility(old.getVisibility());entry->setDSOLocal(old.isDSOLocal());
 auto attributes=[&](AttributeList original){
  SmallVector<AttributeSet,8> parameters;
  for(unsigned i=0;i<old.arg_size();++i)parameters.push_back(
   old.getFunctionType()->getParamType(i)==provider.getFunctionType()->getParamType(i)?
   original.getParamAttrs(i):provider.getAttributes().getParamAttrs(i));
  return AttributeList::get(context,original.getFnAttrs(),original.getRetAttrs(),parameters);
 };
 entry->setAttributes(attributes(old.getAttributes()));entry->setSubprogram(old.getSubprogram());
 SmallVector<CallInst *,8> calls;
 for(auto *user:old.users())if(auto *call=dyn_cast<CallInst>(user))calls.push_back(call);
 for(auto *call:calls){
  SmallVector<Value *,8> arguments;
  for(unsigned i=0;i<old.arg_size();++i)arguments.push_back(
   old.getFunctionType()->getParamType(i)==provider.getFunctionType()->getParamType(i)?
   call->getArgOperand(i):ConstantInt::get(provider.getFunctionType()->getParamType(i),0));
  auto *replacement=CallInst::Create(entry->getFunctionType(),entry,arguments,"",call);
  replacement->setCallingConv(call->getCallingConv());replacement->setTailCallKind(call->getTailCallKind());
  replacement->setAttributes(attributes(call->getAttributes()));replacement->copyMetadata(*call);
  replacement->setDebugLoc(call->getDebugLoc());replacement->takeName(call);
  call->replaceAllUsesWith(replacement);call->eraseFromParent();
 }
 // Every remaining ordinary use was proved metadata-only above. LLVM opaque
 // code pointers keep the witness's original shape and retained source types;
 // no callable adapter, pointer bits or runtime evaluation is invented.
 old.replaceAllUsesWith(entry);
 outs()<<"unused_pointer_import "<<entry->getName()<<" calls="<<calls.size()<<'\n';
 old.eraseFromParent();return entry;
}
static AttributeList withoutResult(LLVMContext &context,AttributeList attributes)
{
 return attributes.removeAttributesAtIndex(context,AttributeList::ReturnIndex);
}
static Function *bindDiscardedResult(Function &old,const Function &provider)
{
 auto &context=old.getContext();
 auto *entry=Function::Create(provider.getFunctionType(),old.getLinkage(),old.getAddressSpace(),"",old.getParent());
 entry->takeName(&old);entry->setCallingConv(old.getCallingConv());
 entry->setVisibility(old.getVisibility());entry->setDSOLocal(old.isDSOLocal());
 entry->setAttributes(withoutResult(context,old.getAttributes()));entry->setSubprogram(old.getSubprogram());
 SmallVector<CallInst *,8> calls;
 for(auto *user:old.users())calls.push_back(cast<CallInst>(user));
 for(auto *call:calls) {
  SmallVector<Value *,8> arguments(call->args());SmallVector<OperandBundleDef,2> bundles;
  call->getOperandBundlesAsDefs(bundles);
  auto *replacement=CallInst::Create(entry->getFunctionType(),entry,arguments,bundles,"",call);
  replacement->setCallingConv(call->getCallingConv());replacement->setTailCallKind(call->getTailCallKind());
  replacement->setAttributes(withoutResult(context,call->getAttributes()));replacement->copyMetadata(*call);
  replacement->setMetadata(LLVMContext::MD_range,nullptr);replacement->setDebugLoc(call->getDebugLoc());
  call->eraseFromParent();
 }
 outs()<<"discarded_result_import "<<entry->getName()<<" calls="<<calls.size()<<'\n';
 old.eraseFromParent();return entry;
}
} // namespace component_link::compiled_import
#include "packet_import.h"
namespace component_link::compiled_import {
// Independently checked BPF globals accept unconstrained scalar registers.
// finalizeSubprograms removes native caller-extension preconditions from their
// definitions, so codegen emits the required source-width normalization. An
// import may drop only that now-unnecessary input promise. Keep actual call
// attributes/operands, every result promise and every other ABI distinction.
static bool normalizeArgumentExtensions(Function &declaration,const Function &provider) {
 if(declaration.getFunctionType()!=provider.getFunctionType() ||
    declaration.isVarArg() || provider.hasLocalLinkage() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    !Triple(declaration.getParent()->getTargetTriple()).isBPF() ||
    declaration.getSection()==".ksyms" ||
    !component_link::sameUnitSourceTypes(declaration,provider))return false;
 SmallVector<std::pair<unsigned,Attribute::AttrKind>,8> removed;
 for(unsigned index=0;index<=declaration.arg_size();++index){
  auto left=declaration.getAttributes().getAttributes(index);
  auto right=provider.getAttributes().getAttributes(index);
  for(auto kind:{Attribute::SExt,Attribute::ZExt,Attribute::ByVal,Attribute::ByRef,Attribute::StructRet,
                Attribute::InReg,Attribute::InAlloca,Attribute::Preallocated,Attribute::Nest,
                Attribute::SwiftSelf,Attribute::SwiftError,Attribute::SwiftAsync}){
   if(left.getAttribute(kind)==right.getAttribute(kind))continue;
   if(!index || (kind!=Attribute::SExt && kind!=Attribute::ZExt) ||
      !left.hasAttribute(kind) || right.hasAttribute(Attribute::SExt) || right.hasAttribute(Attribute::ZExt))return false;
   auto *type=dyn_cast<IntegerType>(declaration.getFunctionType()->getParamType(index-1));
   if(!type || type->getBitWidth()>=64)return false;
   removed.push_back({index-1,kind});
  }
 }
 if(removed.empty())return false;
 for(auto [index,kind]:removed)declaration.removeParamAttr(index,kind);
 outs()<<"compiled_argument_extensions "<<declaration.getName()<<" attributes="<<removed.size()<<'\n';
 return true;
}
// Used only with a real compiled definition and a declaration in another unit.
// Full logical source types and register contracts still match. Only proved
// unused words or private packet values can change their physical transport.
inline Function *adapt(Function &declaration,const Function &provider) {
 if(!declaration.isDeclaration() || provider.isDeclaration() ||
    declaration.getCallingConv()!=provider.getCallingConv() ||
    declaration.getAddressSpace()!=provider.getAddressSpace() ||
    !declaration.getSubprogram() || !provider.getSubprogram() ||
    !completeArgumentRecords(declaration) || !completeArgumentRecords(provider))return nullptr;
 if(declaration.hasFnAttribute("ebpfos.scalar-tail") && !provider.hasFnAttribute("ebpfos.scalar-tail"))
  return restorePacketArguments(declaration,provider);
 if(provider.hasFnAttribute("ebpfos.scalar-tail") &&
    declaration.getFnAttribute("ebpfos.scalar-tail")!=provider.getFnAttribute("ebpfos.scalar-tail"))
  return repackPacketArguments(declaration,provider);
 if(normalizeArgumentExtensions(declaration,provider))return &declaration;
 if(declaration.getFunctionType()==provider.getFunctionType() ||
    !component_link::sameUnitSourceTypes(declaration,provider))return nullptr;
 if(!unusedPointerArguments(declaration,provider) || !sameRegisterABI(declaration,provider))return nullptr;
 Function *result=bindUnusedPointerArguments(declaration,provider);
 if(auto *original=provider.getMetadata("ebpfos.source.value-abi"))result->setMetadata("ebpfos.source.value-abi",original);
 return result;
}
} // namespace component_link::compiled_import
