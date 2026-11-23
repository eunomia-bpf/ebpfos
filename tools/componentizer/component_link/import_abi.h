// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "unit_types.h"
#include "../idioms/finite_symbol_results.h"
#include "transport_abi.h"
#include "../debug_linkage.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Module.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Support/raw_ostream.h"
#include "llvm/TargetParser/Triple.h"
namespace component_link::compiled_import {
using namespace llvm;
static bool compiledInputExtensionABI(const Function &old,const Function &provider,Type *type,
                           Attribute::AttrKind kind,bool promised,bool required) {
 if(promised==required)return true;
 auto *integer=dyn_cast<IntegerType>(type);
 return promised && !required && (kind==Attribute::SExt || kind==Attribute::ZExt) &&
   integer && integer->getBitWidth()<64 && !provider.hasLocalLinkage() &&
   old.getSection()!=".ksyms" && provider.getSection()!=".ksyms" &&
   Triple(old.getParent()->getTargetTriple()).isBPF() &&
   Triple(provider.getParent()->getTargetTriple()).isBPF();
}

static DISubroutineType *logicalSignature(const Function &function)
{
 if(auto *original=function.getMetadata("ebpfos.source.value-abi"))
  if(original->getNumOperands()==1)return dyn_cast_or_null<DISubroutineType>(original->getOperand(0));
 auto *scope=function.getSubprogram();return scope?scope->getType():nullptr;
}
static bool completeArgumentRecord(DIType *type,bool opaquePointers=false) {
 auto unqualified=[](DIType *type){
  while(auto *derived=dyn_cast_or_null<DIDerivedType>(type)){
   auto tag=derived->getTag();
   if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type && tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)break;
   type=derived->getBaseType();
  }return type;
 };
 type=unqualified(type);
 bool pointerArgument=false;
 if(auto *pointer=dyn_cast_or_null<DIDerivedType>(type))
  if(pointer->getTag()==dwarf::DW_TAG_pointer_type){
   pointerArgument=true;type=unqualified(pointer->getBaseType());
  }
 if(auto *record=dyn_cast_or_null<DICompositeType>(type))
  if(record->isForwardDecl() && !(opaquePointers && pointerArgument))return false;
 return true;
}
static bool completeArgumentRecords(const Function &function,bool opaquePointers=false)
{
 auto *signature=logicalSignature(function);if(!signature)return false;
 for(unsigned i=1;i<signature->getTypeArray().size();++i)
  if(!completeArgumentRecord(dyn_cast_or_null<DIType>(signature->getTypeArray()[i]),opaquePointers))return false;
 return true;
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
static bool unusedPointerDifferences(const Function &caller,const Function &provider,bool restored=false)
{
 auto *a=caller.getFunctionType(),*b=provider.getFunctionType();
 if(a->isVarArg() || b->isVarArg() || a->getReturnType()!=b->getReturnType() ||
    a->getNumParams()!=b->getNumParams() || caller.use_empty())return false;
 bool changed=false;
 for(unsigned i=0;i<a->getNumParams();++i){
  auto *from=a->getParamType(i),*to=b->getParamType(i);
  if(from==to)continue;
  auto *pointer=dyn_cast<PointerType>(restored?to:from);
  auto *word=restored?from:to;
  if(!pointer || pointer->getAddressSpace()!=0 || !word->isIntegerTy(64) ||
     caller.getParent()->getDataLayout().getPointerSizeInBits()!=64)return false;
  // Inspect the actual provider body, not readnone/nocapture, a declaration,
  // or a source type alone. Even comparison, encoding or forwarding observes
  // the value. No kernel address crosses into a scalar register: pass zero.
  for(auto *user:provider.getArg(i)->users())if(!isa<DbgInfoIntrinsic>(user))return false;
  changed=true;
 }
 return changed;
}
static bool unusedPointerArguments(const Function &caller,const Function &provider)
{
 return unusedPointerDifferences(caller,provider) && unusedPointerUses(caller);
}
static DIDerivedType *logicalPointer(DIType *type)
{
 SmallPtrSet<DIType *,8> seen;
 while(auto *alias=dyn_cast_or_null<DIDerivedType>(type)){
  if(!seen.insert(type).second)return nullptr;
  auto tag=alias->getTag();
  if(tag==dwarf::DW_TAG_pointer_type)return alias->getSizeInBits()==64?alias:nullptr;
  if(tag!=dwarf::DW_TAG_typedef && tag!=dwarf::DW_TAG_const_type &&
     tag!=dwarf::DW_TAG_volatile_type && tag!=dwarf::DW_TAG_restrict_type)return nullptr;
  type=alias->getBaseType();
 }
 return nullptr;
}
// Map original register slots back to retained source argument types.
static bool unusedPointerRegisterTypes(const Function &function,
                                      SmallVectorImpl<DIType *> &types)
{
 auto *source=logicalSignature(function);
 if(!source || source->getTypeArray().size()!=function.arg_size()+1)return false;
 auto arguments=source->getTypeArray();
 types.resize(function.arg_size(),nullptr);
 for(unsigned i=0;i<function.arg_size();++i)
  types[i]=dyn_cast_or_null<DIType>(arguments[i+1]);
 return true;
}
// Function values keep their source callback ABI. Do not encode an incoming
// pointer merely to match an erased, unused register. Instead restore that
// unused formal at the independently compiled definition. Its executable body
// cannot observe the value; unchanged formals/results and complete source
// graphs retain their contracts. No adapter or native implementation is added.
static bool restoreUnusedPointerDefinition(const Function &declaration,Function &provider)
{
 if(!Triple(declaration.getParent()->getTargetTriple()).isBPF() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    declaration.getSection()==".ksyms" || provider.getSection()==".ksyms" ||
    !unusedPointerDifferences(declaration,provider) || unusedPointerUses(declaration) ||
    !sameRegisterABI(declaration,provider) ||
    !component_link::sameUnitSourceTypes(declaration,provider))return false;
 SmallVector<DIType *,8> types;
 if(!unusedPointerRegisterTypes(provider,types))return false;
 auto *scope=provider.getSubprogram();auto physical=scope->getType()->getTypeArray();
 if(physical.size()!=provider.arg_size()+1)return false;
 SmallVector<unsigned,4> restored;
 for(unsigned i=0;i<provider.arg_size();++i){
  if(declaration.getFunctionType()->getParamType(i)==provider.getFunctionType()->getParamType(i))continue;
  auto *pointer=logicalPointer(types[i]);
  auto *erased=dyn_cast_or_null<DIBasicType>(physical[i+1]);
  if(!pointer || pointer->getTag()!=dwarf::DW_TAG_pointer_type || pointer->getSizeInBits()!=64 ||
     !erased || erased->getName()!="__ebpfos_unused_argument" || erased->getSizeInBits()!=64 ||
     erased->getEncoding()!=dwarf::DW_ATE_unsigned)return false;
  restored.push_back(i);
 }
 // Existing bound scalar callers may precede the callback-address unit.
 // Rewrite only direct, ordinary calls; keep their argument producers. An
 // incoming integer is never reinterpreted as a pointer: pass null to the
 // restored, actually unobserved formal. Unknown executable uses still refuse.
 SmallPtrSet<const User *,16> seen;SmallVector<CallInst *,8> calls;
 for(auto *user:provider.users()){
  if(auto *call=dyn_cast<CallInst>(user)){
   if(call->getCalledFunction()!=&provider || call->getFunctionType()!=provider.getFunctionType() ||
      call->isMustTailCall() || call->hasOperandBundles())return false;
   for(auto &use:call->operands())if(use.get()==&provider && !call->isCallee(&use))return false;
   calls.push_back(call);
  }else if(!metadataOnlyConstant(user,seen))return false;
 }
 auto &context=provider.getContext();
 auto *entry=Function::Create(declaration.getFunctionType(),provider.getLinkage(),
                            provider.getAddressSpace(),"",provider.getParent());
 entry->copyAttributesFrom(&provider);entry->copyMetadata(&provider,0);entry->takeName(&provider);
 SmallVector<AttributeSet,8> attributes;
 for(unsigned i=0;i<provider.arg_size();++i)attributes.push_back(
   llvm::is_contained(restored,i)?AttributeSet():provider.getAttributes().getParamAttrs(i));
 entry->setAttributes(AttributeList::get(context,provider.getAttributes().getFnAttrs(),
                                        provider.getAttributes().getRetAttrs(),attributes));
 entry->splice(entry->end(),&provider);
 for(auto *call:calls){
  SmallVector<Value *,8> arguments;SmallVector<AttributeSet,8> parameterAttributes;
  for(unsigned i=0;i<entry->arg_size();++i){
   bool changed=llvm::is_contained(restored,i);
   arguments.push_back(changed?Constant::getNullValue(entry->getFunctionType()->getParamType(i)):call->getArgOperand(i));
   parameterAttributes.push_back(changed?AttributeSet():call->getAttributes().getParamAttrs(i));
  }
  auto *replacement=CallInst::Create(entry->getFunctionType(),entry,arguments,"",call);
  replacement->setCallingConv(call->getCallingConv());replacement->setTailCallKind(call->getTailCallKind());
  replacement->setAttributes(AttributeList::get(context,call->getAttributes().getFnAttrs(),
    call->getAttributes().getRetAttrs(),parameterAttributes));
  replacement->copyMetadata(*call);replacement->setDebugLoc(call->getDebugLoc());replacement->takeName(call);
  call->replaceAllUsesWith(replacement);call->eraseFromParent();
 }
 for(unsigned i=0;i<provider.arg_size();++i){
  auto *old=provider.getArg(i);auto *replacement=entry->getArg(i);replacement->takeName(old);
  if(llvm::is_contained(restored,i))old->replaceAllUsesWith(PoisonValue::get(old->getType()));
  else old->replaceAllUsesWith(replacement);
 }
 auto *revised=MDNode::replaceWithDistinct(scope->clone());
 ebpfos::rebaseDebugSubprogram(*entry,revised);
 SmallVector<Metadata *,8> signature(physical.begin(),physical.end());
 for(auto index:restored)signature[index+1]=types[index];
 revised->replaceType(DISubroutineType::get(context,scope->getType()->getFlags(),
   scope->getType()->getCC(),MDTuple::get(context,signature)));
 // Formal debug variables must describe the restored pointer too. No trust,
 // nonnull, extent or alignment precondition is copied from the import;
 // existing provider annotations and alignment remain intact.
 SmallVector<Metadata *,8> retained;
 for(auto *node:revised->getRetainedNodes()){
  auto *variable=dyn_cast<DILocalVariable>(node);
  if(variable && variable->getScope()==revised && variable->getArg() &&
     llvm::is_contained(restored,variable->getArg()-1)){
   auto *replacement=DILocalVariable::get(context,revised,variable->getName(),variable->getFile(),
      variable->getLine(),types[variable->getArg()-1],variable->getArg(),
      variable->getFlags(),variable->getAlignInBits(),variable->getAnnotations());
   for(auto &instruction:instructions(*entry))if(auto *debug=dyn_cast<DbgVariableIntrinsic>(&instruction))
    if(debug->getVariable()==variable)debug->setVariable(replacement);
   variable=replacement;node=variable;
  }
  retained.push_back(node);
 }
 revised->replaceRetainedNodes(MDTuple::get(context,retained));
 provider.replaceAllUsesWith(entry);provider.eraseFromParent();
 outs()<<"restored_callback_import "<<entry->getName()<<" arguments="<<restored.size()<<'\n';
 return true;
}
// After a callback restores a shared provider, later scalar import units must
// reach the same interface. Require the compiler's retained erased-input
// description, an actually unused provider formal and no pointer preconditions.
static bool restoredPointerArguments(const Function &declaration,const Function &provider)
{
 if(!unusedPointerDifferences(declaration,provider,true) || !unusedPointerUses(declaration) ||
    !Triple(declaration.getParent()->getTargetTriple()).isBPF() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    declaration.getSection()==".ksyms" || provider.getSection()==".ksyms")return false;
 SmallVector<DIType *,8> types;
 if(!unusedPointerRegisterTypes(declaration,types))return false;
 auto physical=declaration.getSubprogram()->getType()->getTypeArray();
 if(physical.size()!=declaration.arg_size()+1)return false;
 for(unsigned i=0;i<declaration.arg_size();++i){
  if(declaration.getFunctionType()->getParamType(i)==provider.getFunctionType()->getParamType(i))continue;
  auto *erased=dyn_cast_or_null<DIBasicType>(physical[i+1]);
  if(!logicalPointer(types[i]) ||
     !erased || erased->getName()!="__ebpfos_unused_argument" || erased->getSizeInBits()!=64 ||
     erased->getEncoding()!=dwarf::DW_ATE_unsigned ||
     provider.getAttributes().getParamAttrs(i).hasAttributes())return false;
 }
 return true;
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
 entry->setAttributes(attributes(old.getAttributes()));
 auto *scope=provider.getSubprogram();
 entry->setSubprogram(DISubprogram::get(context,scope->getScope(),entry->getName(),entry->getName(),
   scope->getFile(),scope->getLine(),scope->getType(),scope->getScopeLine(),scope->getContainingType(),
   scope->getVirtualIndex(),scope->getThisAdjustment(),scope->getFlags()&~DINode::FlagAllCallsDescribed,
   scope->getSPFlags()&~DISubprogram::SPFlagDefinition&~DISubprogram::SPFlagLocalToUnit,
   nullptr,scope->getTemplateParams(),scope->getDeclaration()));
 SmallVector<CallInst *,8> calls;
 for(auto *user:old.users())if(auto *call=dyn_cast<CallInst>(user))calls.push_back(call);
 for(auto *call:calls){
  SmallVector<Value *,8> arguments;
  for(unsigned i=0;i<old.arg_size();++i)arguments.push_back(
   old.getFunctionType()->getParamType(i)==provider.getFunctionType()->getParamType(i)?
   call->getArgOperand(i):Constant::getNullValue(provider.getFunctionType()->getParamType(i)));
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
#include "symbol_result_import.h"
namespace component_link::compiled_import {
// Independently checked BPF globals accept unconstrained scalar registers.
// finalizeSubprograms removes native caller-extension preconditions from their
// definitions, so codegen emits the required source-width normalization. An
// import may drop only that now-unnecessary input promise. Keep actual call
// attributes/operands, every result promise and every other ABI distinction.
// An explicit native replacement may use this only after resolving the
// declaration to a real compiled definition; ordinary native imports exclude it.
static bool normalizeArgumentExtensions(Function &declaration,const Function &provider,
                                       bool replaceNative=false,bool unusedPointers=false) {
 // A separately erased, unobserved pointer can coexist with an unchanged
 // narrow scalar input. Compose these proofs only for compiled definitions;
 // the pointer proof and full callback/source checks still run at the join.
 if((declaration.getFunctionType()!=provider.getFunctionType() &&
     (!unusedPointers || replaceNative || provider.getSection()==".ksyms" ||
      (!unusedPointerDifferences(declaration,provider) &&
       !unusedPointerDifferences(declaration,provider,true)))) ||
    declaration.isVarArg() || provider.hasLocalLinkage() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    !Triple(declaration.getParent()->getTargetTriple()).isBPF() ||
    (!replaceNative && declaration.getSection()==".ksyms") ||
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
// An address-bearing import retains the source callback ABI. Reverse a
// single-choice result codec at its real provider, then reuse the independent
// unused-input restoration. Prove the composition on a module copy first:
// neither a failed match nor an executable adapter may alter the provider.
static bool restoreCallbackSymbolResult(const Function &declaration,Function &provider) {
 if(!Triple(declaration.getParent()->getTargetTriple()).isBPF() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF() ||
    !declaration.getReturnType()->isPointerTy() || !provider.getReturnType()->isIntegerTy(32) ||
    declaration.hasFnAttribute("ebpfos.symbol.results") || unusedPointerUses(declaration) ||
    declaration.getSection()==".ksyms" || provider.getSection()==".ksyms" ||
    declaration.getMetadata("ebpfos.native.entry") || provider.getMetadata("ebpfos.native.entry") ||
    !completeArgumentRecords(declaration) || !completeArgumentRecords(provider))return false;
 for(StringRef key:{"ebpfos.cursor.result","ebpfos.integer.result"})
  if(declaration.getFnAttribute(key)!=provider.getFnAttribute(key))return false;
 auto *left=logicalSignature(declaration),*right=logicalSignature(provider);
 if(!left || !right)return false;
 std::set<std::pair<DIType *,DIType *>> compared;
 if(!component_link::sameSourceType(left,right,compared)) {
  if(!component_link::zeroBasedSourceArrays(declaration) || !component_link::zeroBasedSourceArrays(provider))return false;
  compared.clear();if(!component_link::sameSourceType(left,right,compared,true))return false;
 }
 auto restore=[&](Function &original)->Function * {
  auto *restored=ebpfos::restoreSingleSymbolResult(original,true);if(!restored)return nullptr;
  if(restored->getFunctionType()!=declaration.getFunctionType()) {
   auto name=restored->getName().str();auto *module=restored->getParent();
   if(!restoreUnusedPointerDefinition(declaration,*restored))return nullptr;
   restored=module->getFunction(name);
  }
  if(restored->getFunctionType()!=declaration.getFunctionType() ||
     restored->getCallingConv()!=declaration.getCallingConv() ||
     !sameRegisterABI(declaration,*restored) ||
     !component_link::sameUnitSourceTypes(declaration,*restored))return nullptr;
  return restored;
 };
 auto probe=CloneModule(*provider.getParent());
 if(!restore(*probe->getFunction(provider.getName())))return false;
 auto *restored=restore(provider);
 assert(restored && "proved callback restoration must reproduce on its provider");
 restored->addFnAttr("ebpfos.source.callable-registers");
 outs()<<"restored_callback_symbol_result "<<restored->getName()<<'\n';return true;
}
// Used only with a real compiled definition and a declaration in another unit.
// Full logical source types and register contracts still match. Only proved
// unused words or private packet values can change their physical transport.
inline Function *adapt(Function &declaration,Function &provider) {
 if(!declaration.isDeclaration() || provider.isDeclaration() ||
    declaration.getCallingConv()!=provider.getCallingConv() ||
    declaration.getAddressSpace()!=provider.getAddressSpace())return nullptr;
 // Narrow integer extension is a physical register-transport adaptation.
 // Apply the existing exact-signature proof independently of whether one
 // retained debug scope was omitted; it changes no pointer transport.
 if(normalizeArgumentExtensions(declaration,provider))return &declaration;
 if(!declaration.getSubprogram() || !provider.getSubprogram())return nullptr;
 bool complete=completeArgumentRecords(declaration) && completeArgumentRecords(provider);
 // Private SSA packet forwarding neither dereferences an opaque argument nor
 // changes its pointer identity. Its full source/transport comparison requires
 // identical retained forward declarations, not equal names or guessed layouts.
 // Keep incomplete interfaces excluded from native boundaries and from the
 // unused-word and result adaptations below.
 if(!complete && (!completeArgumentRecords(declaration,true) || !completeArgumentRecords(provider,true) ||
    declaration.getSection()==".ksyms" || provider.getSection()==".ksyms" ||
    !Triple(declaration.getParent()->getTargetTriple()).isBPF() ||
    !Triple(provider.getParent()->getTargetTriple()).isBPF()))return nullptr;
 // No pointee layout is needed to restore an erased callback input when
 // the actual definition observes none of its arguments. Require identical
 // retained source graphs (including any opaque declarations), and let the
 // existing restoration check the physical erasure markers and register ABI.
 // This gives no memory contract to an observed or native input.
 if(!complete){
  // Normalizing a narrow scalar input changes no pointer transport or
  // pointee contract. The physical signature must stay exact, and opaque
  // source declarations must be the identical retained nodes.
  std::set<std::pair<DIType *,DIType *>> extensions;
  if(declaration.getFunctionType()==provider.getFunctionType() &&
     component_link::sameSourceType(logicalSignature(declaration),
       logicalSignature(provider),extensions,false,true) &&
     normalizeArgumentExtensions(declaration,provider))
   return &declaration;
  bool unobserved=true;
  for(auto &argument:provider.args())for(auto *user:argument.users())
   if(!isa<DbgInfoIntrinsic>(user))unobserved=false;
  std::set<std::pair<DIType *,DIType *>> opaque;
  if(unobserved && component_link::sameSourceType(logicalSignature(declaration),
      logicalSignature(provider),opaque,false,true)){
   normalizeArgumentExtensions(declaration,provider,false,true);
   if(restoreUnusedPointerDefinition(declaration,provider))return &declaration;
  }
 }
 if(!complete)return nullptr;
 if(restoreCallbackSymbolResult(declaration,provider))return &declaration;
 if(auto *result=bindArgumentResult(declaration,provider))return result;
 bool normalized=normalizeArgumentExtensions(declaration,provider,false,true);
 if(declaration.getFunctionType()==provider.getFunctionType())return normalized?&declaration:nullptr;
 if(!component_link::sameUnitSourceTypes(declaration,provider))return nullptr;
 if(restoreUnusedPointerDefinition(declaration,provider))return &declaration;
 if((!unusedPointerArguments(declaration,provider) && !restoredPointerArguments(declaration,provider)) ||
    !sameRegisterABI(declaration,provider))return nullptr;
 Function *result=bindUnusedPointerArguments(declaration,provider);
 if(auto *original=provider.getMetadata("ebpfos.source.value-abi"))result->setMetadata("ebpfos.source.value-abi",original);
 return result;
}
} // namespace component_link::compiled_import
