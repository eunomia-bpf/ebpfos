// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Direct source uses, not library contracts. Inlined names describe the
// available debug scope; missing scopes remain unknown, never effect-free.
#include "protocol_uses.h"
using ebpfos::effects::source::protocolFamilies;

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
