// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../plan/koperation_binding.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/InstIterator.h"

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
 for(Instruction &instruction:instructions(function)) {
  if(isa<DbgInfoIntrinsic>(instruction))continue;
  if(auto *load=dyn_cast<LoadInst>(&instruction)) {
   // READ_ONCE remains a volatile load; an RCU interval neither folds the
   // access nor changes its ordering. It adds no blocking operation.
   if(load->isAtomic())return false;
   reads=true;needsScope|=load->getType()->isPointerTy();continue;
  }
  if(auto *store=dyn_cast<StoreInst>(&instruction)) {
   if(!store->isSimple() || !store->getValueOperand()->getType()->isIntegerTy())return false;
   continue;
  }
  if(isa<PtrToIntInst>(instruction) || instruction.mayWriteToMemory()) {
   // Inline assembly uses an explicit memory clobber even for one CPU read.
   if(!isa<CallInst>(instruction))return false;
  }
  if(auto *call=dyn_cast<CallBase>(&instruction)) {
   if(!isa<CallInst>(call) || call->hasOperandBundles())return false;
   if(auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand())) {
    if(assembly->getAsmString().empty())continue; // register/ordering barrier
    auto *marker=call->getMetadata("ebpfos.koperation.func");
    auto *id=marker && marker->getNumOperands()==1 ? mdconst::dyn_extract<ConstantInt>(marker->getOperand(0)):nullptr;
    if(!id || !id->getZExtValue())return false;
    if(current && id->equalsInt(current) && call->arg_empty() && !call->doesNotReturn()) {needsScope=true;continue;}
    if(((atomic32 && id->equalsInt(atomic32)) ||
        (atomic64 && id->equalsInt(atomic64))) && !call->doesNotReturn())continue;
    if(terminal && id->equalsInt(terminal) && call->doesNotReturn() && call->arg_empty()) {
     exits.push_back(call);continue;
    }
    return false;
   }
   if(auto *fill=dyn_cast<MemSetInst>(call)) {
    if(fill->isVolatile() || !isa<ConstantInt>(fill->getLength()) ||
       fill->getDestAddressSpace())return false;
    continue;
   }
   auto *callee=call->getCalledFunction();
   if(!callee || !callee->isIntrinsic() || call->mayHaveSideEffects() || !call->doesNotAccessMemory())return false;
  } else if(isa<ReturnInst>(instruction))exits.push_back(&instruction);
  else if(instruction.mayHaveSideEffects() && !isa<UnreachableInst>(instruction))return false;
 }
 if(!reads || !needsScope || exits.empty())return false;
 // A nonreturning path must leave through the retained terminal operation;
 // adding a scope must not manufacture an unmatched escape on another edge.
 for(BasicBlock &block:function)if(isa<UnreachableInst>(block.getTerminator())) {
  auto *call=dyn_cast_or_null<CallInst>(block.getTerminator()->getPrevNonDebugInstruction());
  if(!call || !call->doesNotReturn() || !llvm::is_contained(exits,call))return false;
 }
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
