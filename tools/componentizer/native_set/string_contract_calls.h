// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "string_contract_name.h"
#include "string_contract_types.h"
#include "declarations.h"
#include "call_witness.h"
#include "program_string_storage.h"
#include "../btf_image_types.h"
#include "llvm/Analysis/ValueTracking.h"
namespace ebpfos::native_set {
// Select an additional checked interface, never change an existing interface's
// requirements. The stock __str checker checks the immutable complete string.
template<class Match>
inline unsigned bindStringContractCalls(llvm::Module &module,const List &list,ImageTypes &types,Match match) {
  using namespace llvm;unsigned changed=0;
  for(auto &[symbol,registration]:list.entries) {
    StringRef original;unsigned index=0;
    if(!stringContractName(symbol,original,index))continue;
    auto marker=list.sources.find(symbol+".source-string");
    auto base=list.entries.find(original.str());
    if(marker==list.sources.end() || marker->second!=symbol || base==list.entries.end() ||
        base->second.arguments.back()!=registration.arguments.back())continue;
    auto before=types.image.find(BTF_KIND_FUNC,original),after=types.image.find(BTF_KIND_FUNC,symbol);
    if(before.size()!=1 || after.size()!=1 || types.functionSignatureTags.count(before[0]) || types.functionSignatureTags.count(after[0]))continue;
    auto *a=types.image.type(types.image.type(before[0])->type),*b=types.image.type(types.image.type(after[0])->type);
    if(!a || !b || !btf_is_func_proto(a) || !btf_is_func_proto(b) || btf_vlen(a)!=btf_vlen(b) ||
        index>=btf_vlen(a) || !types.equivalent(a->type,b->type))continue;
    if(!kernelStringParameter(types.image,btf_params(a)[index].type))continue;
    bool valid=true;
    for(unsigned i=0;i<btf_vlen(a);++i) {
      StringRef oldName=btf__name_by_offset(types.image.data,btf_params(a)[i].name_off);
      StringRef newName=btf__name_by_offset(types.image.data,btf_params(b)[i].name_off);
      valid &= types.equivalent(btf_params(a)[i].type,btf_params(b)[i].type) &&
          (i==index ? !oldName.contains("__") && newName.str()==oldName.str()+"__str" : oldName==newName);
    }
    for(auto &contract:list.contracts)if(contract.arguments[0]==original || contract.arguments[0]==symbol)valid=false;
    if(!valid)continue;
    // Snapshot source mappings: creating a declaration must not discover more
    // candidates in the middle of this interface's traversal.
    for(auto &[sourceName,native]:list.sources) {
      if(native!=original)continue;
      auto *source=module.getFunction(sourceName);
      if(!source || source->getCallingConv()!=CallingConv::C || source->getAddressSpace() || !match(types,*source,b))continue;
      SmallVector<CallInst *,8> calls;
      for(User *user:source->users()) {
        auto *call=dyn_cast<CallInst>(user);
        if(!call || call->getCalledFunction()!=source || call->getFunctionType()!=source->getFunctionType() ||
            call->getCallingConv()!=CallingConv::C || call->isMustTailCall() || call->hasOperandBundles())continue;
        int64_t offset=0;
        auto *global=dyn_cast<GlobalVariable>(GetPointerBaseWithConstantOffset(call->getArgOperand(index),offset,module.getDataLayout()));
        auto *data=global && global->hasDefinitiveInitializer()?dyn_cast<ConstantDataArray>(global->getInitializer()):nullptr;
        // Named Linux data keeps its native allocation. Stock __str requires
        // program map storage, so share the existing storage-placement rule.
        bool program=global && (anonymousKernelConstant(*global) || ebpfos::isProgramStorage(*global));
        auto *array=global?dyn_cast<ArrayType>(global->getValueType()):nullptr;
        bool terminated=offset>=0 && array && array->getElementType()->isIntegerTy(8) &&
            uint64_t(offset)<array->getNumElements() && global->hasDefinitiveInitializer() &&
            ((data && data->getRawDataValues().substr(offset).contains('\0')) ||
             isa<ConstantAggregateZero>(global->getInitializer()));
        if(program && global->isConstant() && terminated)calls.push_back(call);
      }
      if(calls.empty())continue;
      auto *entry=module.getFunction(marker->first);
      if(!entry) {
        entry=Function::Create(source->getFunctionType(),GlobalValue::ExternalLinkage,marker->first,module);
        entry->setCallingConv(CallingConv::C);entry->setAttributes(source->getAttributes());
      }
      if(entry->getFunctionType()!=source->getFunctionType() || entry->getCallingConv()!=CallingConv::C || !entry->isDeclaration())continue;
      for(CallInst *call:calls) {
        call->setCalledFunction(entry);
        markNativeCall(*call,nullptr);call->setMetadata("ebpfos.binding",nullptr);
        ++changed;
      }
    }
  }
  return changed;
}
}
