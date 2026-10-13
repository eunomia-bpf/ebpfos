// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "read_globals.h"

namespace ebpfos::native_set {
// An allocated original object's address can cross a checked native boundary.
// No field access, offset, pointer storage or unknown call is authorized here.
// The stock loader resolves its actual VAR, and the verifier checks the native
// prototype and argument contracts. Source storage stays external and mutable.
inline unsigned importGlobalObjectArguments(llvm::Module &module, ebpfos::ImageTypes &types) {
  using namespace llvm;
  unsigned count=0;auto allocated=persistentGlobalVariables(types);
  for(GlobalVariable &global:module.globals()) {
    SmallVector<DIGlobalVariableExpression *,2> descriptions;
    unsigned id=nativeGlobalDeclaration(global,types,allocated,
        [&](Type *value,unsigned type) {
          int64_t bytes=btf__resolve_size(types.image.data,type);
          if(bytes<=0 || !value->isSized())return false;
          auto size=module.getDataLayout().getTypeAllocSize(value);
          return !size.isScalable() && size.getFixedValue()==uint64_t(bytes);
        },descriptions);
    if(!id)continue;
    auto *variable=types.image.type(id);
    bool complete=true;unsigned arguments=0;
    // Only the complete address crosses this boundary. Native VAR/BTF and
    // complete source debug layout identify the object; merged LLVM union
    // storage alternatives supply no field offsets or direct access rights.
    for(auto *expression:descriptions)
      complete &= types.describesParameter(variable->type,
          expression->getVariable()->getType());
    if(!complete)continue;
    for(User *user:global.users()) {
      if(isa<DbgInfoIntrinsic>(user))continue;
      auto *call=dyn_cast<CallBase>(user);
      auto *callee=call ? call->getCalledFunction() : nullptr;
      auto *record=callee ? callee->getMetadata("ebpfos.native.entry") : nullptr;
      auto *callRecord=call ? call->getMetadata("ebpfos.native.entry") : nullptr;
      if(!callee || !callee->isDeclaration() || callee->isVarArg() ||
          callee->getSection()!=".ksyms" || !record || record->getNumOperands()!=4 ||
          !callRecord || callRecord->getNumOperands()!=4 ||
          callRecord->getOperand(1)!=record->getOperand(1) ||
          callRecord->getOperand(2)!=record->getOperand(2) ||
          callRecord->getOperand(3)!=record->getOperand(3)) {complete=false;break;}
      auto *name=dyn_cast<MDString>(record->getOperand(1));
      auto *function=mdconst::dyn_extract<ConstantInt>(record->getOperand(2));
      auto *prototype=mdconst::dyn_extract<ConstantInt>(record->getOperand(3));
      auto ids=types.image.find(BTF_KIND_FUNC,callee->getName());
      if(!name || name->getString()!=callee->getName() || !function || !prototype ||
          ids.size()!=1 || function->getZExtValue()!=ids[0]) {complete=false;break;}
      auto *native=types.image.type(ids[0]);
      auto *proto=types.image.type(native->type);
      if(prototype->getZExtValue()!=native->type || !proto || !btf_is_func_proto(proto) ||
          btf_vlen(proto)!=call->arg_size()) {complete=false;break;}
      bool used=false;
      for(unsigned i=0;i<call->arg_size();++i) {
        if(call->getArgOperand(i)!=&global)continue;
        auto *pointer=types.image.type(types.image.strip(btf_params(proto)[i].type));
        // Exact original pointee; a byte buffer, opaque user address or cast
        // to another record needs its own established argument contract.
        if(!pointer || !btf_is_ptr(pointer) || pointer->type!=variable->type) {
          complete=false;break;
        }
        used=true;++arguments;
      }
      if(!used || !complete) {complete=false;break;}
    }
    if(!complete || !arguments)continue;
    global.setSection(".ksyms");global.setDSOLocal(false);
    global.setVisibility(GlobalValue::DefaultVisibility);++count;
  }
  return count;
}
} // namespace ebpfos::native_set
