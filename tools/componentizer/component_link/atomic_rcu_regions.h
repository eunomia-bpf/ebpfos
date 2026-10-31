// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_image.h"
#include "../native_set/call_witness.h"
#include "compiler_rcu_scopes.h"
#include "retained_rcu_scopes.h"
#include "llvm/IR/CFG.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include <optional>

namespace component_link {
// Retain a source raw-spinlock region as an explicit, balanced stock RCU
// region too. The original lock, unlock and memory operations stay in place.
// No pointer state is asserted: the verifier checks the actual RCU calls,
// nullable loads, every field write and every later lifetime use.
inline unsigned retainAtomicRcuRegions(llvm::Module &module,const char *path) {
  using namespace llvm;
  ebpfos::BTF image(path);if(!image.data)return 0;
  auto stock=[&](StringRef name)->bool {
    auto ids=image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return false;
    auto *p=image.type(image.type(ids[0])->type);
    return p && btf_is_func_proto(p) && !p->type && !btf_vlen(p);
  };
  if(!stock("bpf_rcu_read_lock") || !stock("bpf_rcu_read_unlock"))return 0;
  auto physical=FunctionType::get(Type::getVoidTy(module.getContext()),false);
  for(StringRef name:{"bpf_rcu_read_lock","bpf_rcu_read_unlock"})
    if(auto *value=module.getNamedValue(name)) {
      auto *f=dyn_cast<Function>(value);
      if(!f || !f->isDeclaration() || f->getFunctionType()!=physical ||
          f->getCallingConv()!=CallingConv::C || f->getSection()!=".ksyms")return 0;
    }
  struct Effect {bool acquire;Value *lock;bool shared;};
  auto effect=[&](CallInst &call)->std::optional<Effect> {
    auto *witness=ebpfos::native_set::checkedNativeCall(call);if(!witness)return {};
    unsigned id=mdconst::extract<ConstantInt>(witness->getOperand(2))->getZExtValue();
    auto *f=image.type(id);auto *p=f ? image.type(f->type):nullptr;
    if(!f || !btf_is_func(f) || image.name(id)!=call.getCalledFunction()->getName() ||
        !p || !btf_is_func_proto(p) || btf_vlen(p)!=call.arg_size() ||
        !mdconst::extract<ConstantInt>(witness->getOperand(3))->equalsInt(f->type))return {};
    auto found=image.storageDeclTags.find(id);if(found==image.storageDeclTags.end())return {};
    std::optional<Effect> result;
    for(auto [flag,index,name]:found->second) {
      StringRef tag(name);auto decoded=btf_context_decode(tag.data(),tag.size());
      bool acquire=decoded.operation==BTF_CONTEXT_ACQUIRE;
      bool release=decoded.operation==BTF_CONTEXT_RELEASE;
      if(!acquire && !release) {
        if(tag.starts_with("context_"))return {};
        continue;
      }
      if(result || flag || index!=-1)return {};
      StringRef parameter=tag.drop_front(decoded.resource_offset);unsigned matches=0,slot=0;
      for(unsigned i=0;i<btf_vlen(p);++i)
        if(parameter==btf__name_by_offset(image.data,btf_params(p)[i].name_off)) {++matches;slot=i;}
      if(matches!=1)return {};
      auto *pointer=image.type(image.strip(btf_params(p)[slot].type,false));
      auto *record=pointer && btf_is_ptr(pointer) ? image.type(image.strip(pointer->type,false)):nullptr;
      // A mutex's source region can sleep. Only this actual atomic lock
      // primitive justifies adding an RCU read-side interval around its uses.
      if(!record || !btf_is_struct(record) ||
          image.name(image.strip(pointer->type,false))!="raw_spinlock" || !record->size)return {};
      Value *lock=call.getArgOperand(slot);
      if(!lock->getType()->isPointerTy() || lock->getType()->getPointerAddressSpace())return {};
      result=Effect{acquire,lock->stripPointerCasts(),bool(decoded.shared)};
    }
    return result;
  };
  unsigned count=0;SmallPtrSet<Function *,16> affected;
  for(Function &function:module) {
    if(function.isDeclaration())continue;
    if(function.hasFnAttribute("ebpfos.atomic.rcu.regions")) {affected.insert(&function);continue;}
    DenseMap<CallInst *,Effect> effects;bool existing=false,unsupported=false;
    for(BasicBlock &block:function)for(Instruction &instruction:block)
      if(auto *call=dyn_cast<CallInst>(&instruction)) {
        auto *callee=call->getCalledFunction();
        existing |= callee && (callee->getName()=="bpf_rcu_read_lock" || callee->getName()=="bpf_rcu_read_unlock");
        if(auto e=effect(*call))effects.insert({call,*e});
        else if(auto *witness=ebpfos::native_set::checkedNativeCall(*call)) {
          unsigned id=mdconst::extract<ConstantInt>(witness->getOperand(2))->getZExtValue();
          auto found=image.storageDeclTags.find(id);
          if(found!=image.storageDeclTags.end())for(auto [flag,index,name]:found->second)
            unsupported |= StringRef(name).starts_with("context_");
        }
      }
    if(existing || unsupported || effects.empty())continue;
    // Shared and exclusive transfers must balance in the same mode, including
    // joins. Equal object pointers alone do not establish that contract.
    using Held=std::pair<Value *,bool>;
    DenseMap<BasicBlock *,Held> incoming;incoming[&function.getEntryBlock()]={nullptr,false};
    SmallVector<BasicBlock *,16> pending{&function.getEntryBlock()};
    DenseMap<Instruction *,Value *> starts,ends,protectedBy;bool valid=true;
    while(valid && !pending.empty()) {
      auto *block=pending.pop_back_val();auto [active,shared]=incoming.lookup(block);
      for(Instruction &instruction:*block) {
        if(active)protectedBy[&instruction]=active;
        auto *call=dyn_cast<CallInst>(&instruction);auto e=effects.find(call);
        if(e==effects.end())continue;
        if(e->second.acquire) {
          if(active || !call->getNextNode()) {valid=false;break;}
          active=e->second.lock;shared=e->second.shared;starts.insert({call,active});
        } else {
          if(active!=e->second.lock || !active || shared!=e->second.shared) {valid=false;break;}
          ends.insert({call,active});active=nullptr;shared=false;
        }
      }
      if(!valid)break;
      if(succ_empty(block)) {
        if(!active)continue;
        // A compiler failure edge is nonreturning, but still releases the
        // added RCU scope before its existing exception operation. Ordinary
        // returns with an unmatched source lock refuse the transformation.
        if(!isa<UnreachableInst>(block->getTerminator())) {valid=false;break;}
        Instruction *failure=nullptr;
        for(Instruction &instruction:*block)
          if(auto *call=dyn_cast<CallBase>(&instruction);call && call->doesNotReturn()) {failure=call;break;}
        if(!failure) {valid=false;break;}
        ends.insert({failure,active});continue;
      }
      for(BasicBlock *next:successors(block)) {
        auto [where,fresh]=incoming.try_emplace(next,Held{active,shared});
        if(fresh)pending.push_back(next);
        else if(where->second!=Held{active,shared}) {valid=false;break;}
      }
    }
    if(!valid || starts.empty() || ends.empty())continue;
    // Add no work to scalar-only regions. A guarded pointer load must reach
    // a typed pointer store in that source lock's region. The verifier, not
    // this use walk, decides the loaded pointer's actual lifetime and type.
    SmallPtrSet<Value *,8> needed,escaping;
    for(auto [instruction,lock]:protectedBy) {
      auto *load=dyn_cast<LoadInst>(instruction);
      if(!load || !load->getType()->isPointerTy())continue;
      SmallVector<Value *,8> values{load};SmallPtrSet<Value *,16> seen;
      while(!values.empty()) {
        auto *value=values.pop_back_val();if(!seen.insert(value).second)continue;
        for(User *user:value->users()) {
          if(isa<DbgInfoIntrinsic>(user) || isa<ICmpInst>(user))continue;
          auto *use=dyn_cast<Instruction>(user);
          if(!use || protectedBy.lookup(use)!=lock || isa<PtrToIntInst>(use)) {
            escaping.insert(lock);continue;
          }
          if(auto *store=dyn_cast<StoreInst>(user)) {
            if(store->getValueOperand()->getType()->isPointerTy() &&
                protectedBy.lookup(store)==lock)needed.insert(lock);
          } else if(auto *step=dyn_cast<Instruction>(user))
            if(step->getType()->isPointerTy() && !step->getType()->getPointerAddressSpace() &&
                protectedBy.lookup(step)==lock &&
                (isa<GetElementPtrInst>(step) || isa<BitCastInst>(step) ||
                 isa<FreezeInst>(step) || isa<PHINode>(step) || isa<SelectInst>(step)))values.push_back(step);
        }
      }
    }
    for(auto *lock:escaping)needed.erase(lock);
    if(needed.empty())continue;
    auto declaration=[&](StringRef name)->Function * {
      if(auto *f=module.getFunction(name))return f;
      auto *f=Function::Create(physical,GlobalValue::ExternalLinkage,name,module);
      f->setSection(".ksyms");f->setDSOLocal(false);
      DIBuilder debug(module,true);auto *file=debug.createFile("stock-rcu-regions","/");
      auto *type=debug.createSubroutineType(debug.getOrCreateTypeArray({nullptr}));
      f->setSubprogram(debug.createFunction(file,name,name,file,1,type,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
      debug.finalize();return f;
    };
    auto *lock=declaration("bpf_rcu_read_lock"),*unlock=declaration("bpf_rcu_read_unlock");
    DenseMap<Value *,MDNode *> scopes;
    for(auto *object:needed)scopes[object]=MDNode::getDistinct(module.getContext(),{});
    for(auto [start,object]:starts)if(needed.contains(object)) {
      IRBuilder<> builder(start->getNextNode());builder.SetCurrentDebugLocation(start->getDebugLoc());
      markCompilerRcu(*builder.CreateCall(lock),scopes[object],true);++count;
    }
    for(auto [end,object]:ends)if(needed.contains(object)) {
      IRBuilder<> builder(end);builder.SetCurrentDebugLocation(end->getDebugLoc());
      markCompilerRcu(*builder.CreateCall(unlock),scopes[object],false);
    }
    function.addFnAttr("ebpfos.atomic.rcu.regions");affected.insert(&function);
  }
  // Extraction may retain terminal operations emitted by an older producer,
  // before per-call scope identities existed. Validate their native atomic
  // boundaries, then apply the same cleanup used for newly emitted checks.
  for(Function &function:module)if(!function.isDeclaration() &&
      function.hasFnAttribute("ebpfos.atomic.rcu.regions")) {
    unsigned markers=recoverRetainedRcuScopes(function,effect);
    unsigned exits=closeRetainedRcuTerminals(function);
    if(markers || exits) {count+=exits ? exits:1;affected.insert(&function);}
  }
  // RCU calls synchronize and touch current-task state. Inferred ordinary
  // memory/nosync promises must not hide those new effects from later code
  // generation or from callers linked after the first lowering.
  auto invalidate=[](auto &value) {
    value.setMemoryEffects(MemoryEffects::unknown());
    value.removeFnAttr(Attribute::NoSync);value.removeFnAttr(Attribute::Speculatable);
  };
  for(auto *function:affected)invalidate(*function);
  bool changed=true;
  while(changed) {
    changed=false;
    for(Function &function:module)for(Instruction &instruction:instructions(function))
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        auto *callee=dyn_cast<Function>(call->getCalledOperand()->stripPointerCastsAndAliases());
        if(!callee || !affected.contains(callee))continue;
        invalidate(*call);invalidate(function);changed |= affected.insert(&function).second;
      }
  }
  return count;
}
}
