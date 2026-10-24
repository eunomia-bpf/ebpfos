// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Direct source uses, not library contracts. Inlined names describe the
// available debug scope; missing scopes remain unknown, never effect-free.
static SmallVector<StringRef,3> protocolFamilies(StringRef name) {
  static const std::set<std::string> locks={
    "spin_lock","spin_unlock","spin_lock_irq","spin_unlock_irq",
    "spin_lock_irqsave","spin_unlock_irqrestore","spin_lock_bh","spin_unlock_bh",
    "raw_spin_lock","raw_spin_unlock","raw_spin_lock_irqsave","raw_spin_unlock_irqrestore",
    "_raw_spin_lock","_raw_spin_unlock","_raw_spin_lock_irq","_raw_spin_unlock_irq",
    "_raw_spin_lock_irqsave","_raw_spin_unlock_irqrestore","_raw_spin_lock_bh","_raw_spin_unlock_bh",
    "mutex_lock","mutex_unlock","mutex_trylock","mutex_lock_interruptible","mutex_lock_killable",
    "down_read","up_read","down_write","up_write","read_lock","read_unlock","write_lock","write_unlock",
    "_raw_spin_trylock","_raw_spin_trylock_bh","_raw_spin_trylock_irq","_raw_spin_trylock_irqsave",
    "raw_spin_trylock","raw_spin_trylock_bh","raw_spin_trylock_irq","raw_spin_trylock_irqsave",
    "spin_trylock","spin_trylock_bh","spin_trylock_irq","spin_trylock_irqsave",
    "_raw_read_lock","_raw_read_unlock","_raw_read_trylock","_raw_read_lock_irq","_raw_read_unlock_irq",
    "_raw_read_lock_irqsave","_raw_read_unlock_irqrestore","_raw_read_lock_bh","_raw_read_unlock_bh",
    "_raw_write_lock","_raw_write_unlock","_raw_write_trylock","_raw_write_lock_irq","_raw_write_unlock_irq",
    "_raw_write_lock_irqsave","_raw_write_unlock_irqrestore","_raw_write_lock_bh","_raw_write_unlock_bh",
    "read_trylock","write_trylock","read_lock_irq","read_unlock_irq","write_lock_irq","write_unlock_irq",
    "read_lock_irqsave","read_unlock_irqrestore","write_lock_irqsave","write_unlock_irqrestore",
    "read_lock_bh","read_unlock_bh","write_lock_bh","write_unlock_bh",
    "down_read_trylock","down_write_trylock","down_read_interruptible","down_read_killable","down_write_killable",
    "downgrade_write","down_read_nested","down_write_nested","down_write_killable_nested",
    "mutex_lock_nested","mutex_lock_interruptible_nested","mutex_lock_killable_nested",
    "refcount_dec_and_mutex_lock","refcount_dec_and_lock","refcount_dec_and_lock_irqsave",
    "kref_put_mutex","kref_put_lock"};
  static const std::set<std::string> rcu={
    "rcu_read_lock","rcu_read_unlock","__rcu_read_lock","__rcu_read_unlock",
    "rcu_read_lock_sched","rcu_read_unlock_sched","rcu_read_lock_bh","rcu_read_unlock_bh",
    "srcu_read_lock","srcu_read_unlock","synchronize_rcu","synchronize_srcu","call_rcu",
    "srcu_read_lock_nmisafe","srcu_read_unlock_nmisafe","srcu_down_read","srcu_up_read",
    "srcu_read_lock_fast","srcu_read_unlock_fast","srcu_read_lock_fast_notrace","srcu_read_unlock_fast_notrace",
    "srcu_read_lock_fast_updown","srcu_down_read_fast","srcu_up_read_fast",
    "call_srcu","srcu_barrier","rcu_barrier","synchronize_rcu_expedited","synchronize_srcu_expedited",
    "rcu_read_lock_sched_notrace","rcu_read_unlock_sched_notrace"};
  static const std::set<std::string> refs={
    "refcount_inc","refcount_dec","refcount_dec_and_test","refcount_inc_not_zero",
    "refcount_add","refcount_sub_and_test","refcount_set","kref_get","kref_put",
    "kref_get_unless_zero","get_file","fput","fget","get_task_struct","put_task_struct",
    "refcount_read","refcount_set_release","refcount_add_not_zero","refcount_add_not_zero_acquire",
    "refcount_inc_not_zero_acquire","refcount_dec_if_one","refcount_dec_not_one",
    "refcount_dec_and_mutex_lock","refcount_dec_and_lock","refcount_dec_and_lock_irqsave",
    "kref_read","kref_init","kref_put_mutex","kref_put_lock"};
  SmallVector<StringRef,3> result;
  if(locks.count(name.str()))result.push_back("lock");
  if(rcu.count(name.str()))result.push_back("rcu");
  if(refs.count(name.str()))result.push_back("refcount");
  return result;
}

static void inventoryCell(raw_ostream &out,StringRef value) {
  out<<'"';for(char c:value){if(c=='"')out<<'"';out<<c;}out<<'"';
}

static void inventory(Module &module,raw_ostream &out) {
  out<<"kind,function,instruction,callee,operation,source,detail\n";
  auto emit=[&](StringRef kind,StringRef function,StringRef site,StringRef callee,
                StringRef operation,StringRef source,StringRef detail) {
    bool first=true;
    for(auto cell:{kind,function,site,callee,operation,source,detail}) {
      if(!first)out<<',';first=false;inventoryCell(out,cell);
    }
    out<<'\n';
  };
  if(!module.getModuleInlineAsm().empty())
    emit("unknown","@module","assembly","","module_assembly","source_ir","unresolved executable memory effects");
  for(auto &function:module) {
    if(function.isDeclaration() || function.isIntrinsic())continue;
    emit("function",function.getName(),"","","definition","source_ir",
         function.getSubprogram() ? "source definition; direct effects only" : "source debug type unavailable");
    std::set<std::pair<const DILocation *,std::string>> inlineSites;
    std::set<std::pair<std::string,std::string>> annotations;
    unsigned index=0;
    for(auto &instruction:instructions(function)) {
      std::string site=std::to_string(index++);
      if(auto *call=dyn_cast<CallBase>(&instruction)) {
        if(isa<DbgInfoIntrinsic>(call))continue;
        auto *target=call->getCalledFunction();
        if(call->isInlineAsm()) {
          // MC and bulk field effects are supplied by the shared writer
          // analysis. An arbitrary asm string supplies no protocol contract.
          emit("assembly",function.getName(),site,"","inline_assembly","source_ir","see field/unknown effects; no named protocol inferred");
        } else if(!target) {
          emit("call",function.getName(),site,"","indirect","source_ir","unresolved callee; do not assume no effects");
        } else if(!target->isIntrinsic()) {
          emit("call",function.getName(),site,target->getName(),target->isDeclaration()?"declaration":"definition",
               "source_ir","callee effects must be included at compatibility checking");
          auto families=protocolFamilies(target->getName());
          StringRef source="direct_call";
          std::string detail="name is a use observation, not a trusted primitive or balanced protocol proof";
          // LLVM links same-named local functions under distinct IR symbols.
          // Use their actual source subprogram name; never strip a guessed
          // numeric suffix or change the real callee identity in the CSV.
          if(families.empty())if(auto *debug=target->getSubprogram()) {
            families=protocolFamilies(debug->getName());
            if(!families.empty()) {
              source="direct_call_source_name";
              detail="source_api="+debug->getName().str()+"; "+detail;
            }
          }
          for(auto family:families)emit(family,function.getName(),site,target->getName(),"observed_api_use",source,detail);
        }
      }
      auto location=instruction.getDebugLoc();
      for(auto *scope=location.get();scope;scope=scope->getInlinedAt()) {
        auto *debug=scope->getScope()->getSubprogram();if(!debug)continue;
        auto name=debug->getName();auto families=protocolFamilies(name);
        if(!families.empty() && scope->getInlinedAt() && inlineSites.emplace(scope->getInlinedAt(),name.str()).second)
          for(auto family:families)emit(family,function.getName(),site,name,"observed_api_use","inlined_source_scope",
              "debug scope only; source body/ordering/resource and unresolved asm still require checking");
        auto *items=dyn_cast_or_null<MDNode>(debug->getRawAnnotations());
        if(!items)continue;
        for(auto &operand:items->operands()) {
          auto *pair=dyn_cast_or_null<MDNode>(operand.get());
          if(!pair || pair->getNumOperands()!=2)continue;
          auto *key=dyn_cast_or_null<MDString>(pair->getOperand(0));
          auto *text=dyn_cast_or_null<MDString>(pair->getOperand(1));
          if(!key || !text || key->getString()!="btf_decl_tag" ||
              !text->getString().starts_with("context_"))continue;
          if(annotations.emplace(name.str(),text->getString().str()).second)
            emit("lock_annotation",function.getName(),site,name,text->getString(),"linux_source_annotation",
                 "declared source obligation; not a proof of balanced lock use");
        }
      }
    }
  }
}
