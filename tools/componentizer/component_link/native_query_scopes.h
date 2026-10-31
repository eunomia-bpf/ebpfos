// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_barrier.h"
#include "../btf_image.h"
#include "../plan/koperation_binding.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Analysis/InlineCost.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <functional>

namespace component_link {
// A bare OS entry has no BPF runner supplying an implicit RCU interval.
// Give a nonblocking pointer/current-task access its own interval.
// This adds ordinary stock kfunc calls, no pointer facts: the verifier still checks every load,
// derived lifetime, branch, write authority and release. Plain integer stores
// add no blocking call or pointer-typed escape; ptrtoint remains excluded.
// A constant-size, nonvolatile memset likewise adds only byte stores. Its
// bounds and field authority remain the ordinary verifier's obligations.
// Calls with unknown effects,
// pointer stores, ordinary atomic accesses, volatile stores and pointer results remain
// unchanged. Registered atomic32/64 KOperations are single CPU instructions;
// their scalar writes cannot block and still require verifier write authority.
inline bool protectNativeReadQuery(llvm::Function &function,const ebpfos::BTF &image) {
 using namespace llvm;
 auto &module=*function.getParent();
 if(function.isDeclaration() ||
    !(function.getReturnType()->isIntegerTy() || function.getReturnType()->isVoidTy()) ||
    function.hasFnAttribute("ebpfos.native.query.rcu"))return false;
 unsigned current=koperation_data::descriptorId(module,"current_task");
 unsigned terminal=koperation_data::descriptorId(module,"ud2_terminal");
 unsigned atomic32=koperation_data::descriptorId(module,"atomic32");
 unsigned atomic64=koperation_data::descriptorId(module,"atomic64");
 bool reads=false,needsScope=false;SmallVector<Instruction *,8> exits;
 SmallPtrSet<Function *,8> visiting,checked;
 // Outlined scalar readers are ordinary compiled bodies. Inspect the whole
 // acyclic reader closure, then inline it so every terminal path releases
 // the same interval as its entry. Shared helper definitions stay unchanged.
 std::function<bool(Function &)> inspect=[&](Function &body) {
 if(checked.contains(&body))return true;
 if(!visiting.insert(&body).second || body.isDeclaration() ||
    !(body.getReturnType()->isIntegerTy() || body.getReturnType()->isVoidTy()) ||
    body.hasPersonalityFn())return false;
 SmallVector<Instruction *,8> bodyExits;
 for(Instruction &instruction:instructions(body)) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(auto *load=dyn_cast<LoadInst>(&instruction)) {
   // READ_ONCE remains a volatile load; an RCU interval neither folds the
   // access nor changes its ordering. It adds no blocking operation.
   if(load->isAtomic())return false;
   reads=true;needsScope|=load->getType()->isPointerTy();continue;
  }
  if(auto *store=dyn_cast<StoreInst>(&instruction)) {
   if(&body!=&function || !store->isSimple() || !store->getValueOperand()->getType()->isIntegerTy())return false;
   continue;
  }
  if(isa<PtrToIntInst>(instruction) || instruction.mayWriteToMemory()) {
   // Inline assembly uses an explicit memory clobber even for one CPU read.
   if(!isa<CallInst>(instruction))return false;
  }
  if(auto *call=dyn_cast<CallBase>(&instruction)) {
   if(!isa<CallInst>(call) || call->hasOperandBundles())return false;
   if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand())) {
    if(ebpfos::emptyAssemblyTemplate(assembly->getAsmString()))continue; // register/ordering barrier
    auto *marker=call->getMetadata("ebpfos.koperation.func");
    auto *id=marker && marker->getNumOperands()==1 ? mdconst::dyn_extract<ConstantInt>(marker->getOperand(0)):nullptr;
    if(!id || !id->getZExtValue())return false;
    if(current && id->equalsInt(current) && call->arg_empty() && !call->doesNotReturn()) {needsScope=true;continue;}
    if(((atomic32 && id->equalsInt(atomic32)) ||
        (atomic64 && id->equalsInt(atomic64))) && !call->doesNotReturn() && &body==&function)continue;
    if(terminal && id->equalsInt(terminal) && call->doesNotReturn() && call->arg_empty()) {
     bodyExits.push_back(call);continue;
    }
    return false;
   }
   if(auto *fill=dyn_cast<MemSetInst>(call)) {
    if(&body!=&function || fill->isVolatile() || !isa<ConstantInt>(fill->getLength()) ||
       fill->getDestAddressSpace())return false;
    continue;
   }
   auto *callee=call->getCalledFunction();
   if(!callee)return false;
   if(callee->isIntrinsic()) {
    if(call->mayHaveSideEffects() || !call->doesNotAccessMemory())return false;
   } else if(call->isMustTailCall() || call->getFunctionType()!=callee->getFunctionType() ||
       call->getCallingConv()!=callee->getCallingConv() || callee->isInterposable() ||
       !isInlineViable(*callee).isSuccess() || !inspect(*callee))return false;
  } else if(isa<ReturnInst>(instruction))bodyExits.push_back(&instruction);
  else if(instruction.mayHaveSideEffects() && !isa<UnreachableInst>(instruction))return false;
 }
 // A nonreturning path must leave through the retained terminal operation;
 // adding a scope must not manufacture an unmatched escape on another edge.
 for(BasicBlock &block:body)if(isa<UnreachableInst>(block.getTerminator())) {
  auto *call=dyn_cast_or_null<CallInst>(block.getTerminator()->getPrevNonDebugInstruction());
  if(!call || !call->doesNotReturn() || !llvm::is_contained(bodyExits,call))return false;
 }
 if(bodyExits.empty())return false;
 visiting.erase(&body);checked.insert(&body);return true;
 };
 if(!inspect(function) || !reads || !needsScope)return false;
 auto type=FunctionType::get(Type::getVoidTy(module.getContext()),false);
 for(StringRef name:{"bpf_rcu_read_lock","bpf_rcu_read_unlock"}) {
  auto ids=image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return false;
  auto *proto=image.type(image.type(ids[0])->type);
  if(!proto || !btf_is_func_proto(proto) || proto->type || btf_vlen(proto))return false;
  if(auto *value=module.getNamedValue(name)) {
   auto *f=dyn_cast<Function>(value);
   if(!f || !f->isDeclaration() || f->getFunctionType()!=type ||
      f->getCallingConv()!=CallingConv::C || f->getSection()!=".ksyms")return false;
  }
 }
 // The complete reader closure and both scope declarations checked before
 // mutation. Inlining retains volatile accesses and original failure paths.
 while(true) {
  CallInst *selected=nullptr;
  for(Instruction &instruction:instructions(function))
   if(auto *call=dyn_cast<CallInst>(&instruction))
    if(auto *callee=call->getCalledFunction();callee && !callee->isIntrinsic()) {
     selected=call;break;
    }
  if(!selected)break;
  InlineFunctionInfo information;
  if(!InlineFunction(*selected,information).isSuccess())
   report_fatal_error("native scoped reader inline failed");
 }
 for(Instruction &instruction:instructions(function)) {
  if(isa<ReturnInst>(instruction))exits.push_back(&instruction);
  else if(auto *call=dyn_cast<CallInst>(&instruction);call && call->doesNotReturn())exits.push_back(call);
 }
 auto declaration=[&](StringRef name) {
  if(auto *f=module.getFunction(name))return f;
  auto *f=Function::Create(type,GlobalValue::ExternalLinkage,name,module);
  f->setSection(".ksyms");f->setDSOLocal(false);
  DIBuilder debug(module,true);auto *file=debug.createFile("native-query-rcu","/");
  auto *signature=debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr}));
  f->setSubprogram(debug.createFunction(file,name,name,file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  debug.finalize();return f;
 };
 auto *lock=declaration("bpf_rcu_read_lock"),*unlock=declaration("bpf_rcu_read_unlock");
 IRBuilder<> start(&*function.getEntryBlock().getFirstInsertionPt());
 start.SetCurrentDebugLocation(function.getSubprogram() ? DILocation::get(module.getContext(),function.getSubprogram()->getLine(),0,function.getSubprogram()):nullptr);
 start.CreateCall(lock);
 for(auto *exit:exits) {IRBuilder<> end(exit);end.SetCurrentDebugLocation(exit->getDebugLoc());end.CreateCall(unlock);}
 function.setMemoryEffects(MemoryEffects::unknown());
 function.removeFnAttr(Attribute::NoSync);function.removeFnAttr(Attribute::Speculatable);
 function.addFnAttr("ebpfos.native.query.rcu");
 SmallPtrSet<Function *,8> affected;affected.insert(&function);bool changed=true;
 while(changed) {
  changed=false;
  for(Function &caller:module)for(Instruction &instruction:instructions(caller))
   if(auto *call=dyn_cast<CallBase>(&instruction))
    if(auto *callee=call->getCalledFunction();callee && affected.contains(callee)) {
     call->setMemoryEffects(MemoryEffects::unknown());call->removeFnAttr(Attribute::NoSync);call->removeFnAttr(Attribute::Speculatable);
     caller.setMemoryEffects(MemoryEffects::unknown());caller.removeFnAttr(Attribute::NoSync);caller.removeFnAttr(Attribute::Speculatable);
     changed|=affected.insert(&caller).second;
    }
 }
 return true;
}
}
