// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include <algorithm>
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Module.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/GlobalAlias.h"
// Experimental direct interfaces. These names are ignored without the single
// kernel ablation Kconfig and arm. Calls terminate the analysis, including
// callbacks: native safety/progress and Linux lifetime discipline are premises.
inline int diagnosticNativeContracts(const char *source, const char *target) {
  using namespace llvm;
  LLVMContext context; SMDiagnostic error;
  auto module=parseIRFile(source,error,context);
  btf *types=btf__parse(target,nullptr);
  if(!module || libbpf_get_error(types))return 3;
  unsigned total=btf__type_cnt(types),count=0;
  for(unsigned id=1;id<total;++id) {
    auto *type=btf__type_by_id(types,id);
    if(!btf_is_func(type))continue;
    auto *symbol=module->getNamedValue(btf__name_by_offset(types,type->name_off));
    auto *function=dyn_cast_or_null<Function>(symbol);
    if(auto *alias=dyn_cast_or_null<GlobalAlias>(symbol))
      function=dyn_cast_or_null<Function>(alias->getAliaseeObject());
    if(!function || function->isDeclaration())continue;
    auto *prototype=btf__type_by_id(types,type->type);
    unsigned arguments=prototype && btf_is_func_proto(prototype) ? btf_vlen(prototype) : UINT32_MAX;
    if(btf__add_decl_tag(types,"ablation:direct-contract",id,-1)<0)return 4;
    ++count;
    // A specialized IR ABI cannot silently relabel original source arguments.
    // The BTF prototype remains the interface; no derived argument promises.
    if(arguments!=function->arg_size())continue;
    for(Argument &argument:function->args()) {
      if(!argument.getType()->isPointerTy())continue;
      bool read=false,write=false,opaque=false;uint64_t bytes=0;
      int pair=-1;
      auto access=[&](Value *pointer,Value *length,bool output) {
        if(getUnderlyingObject(pointer)!=&argument)return;
        read|=!output;write|=output;
        int64_t offset=0;
        auto *base=GetPointerBaseWithConstantOffset(pointer,offset,module->getDataLayout());
        auto *constant=dyn_cast<ConstantInt>(length);
        if(base==&argument && offset>=0 && constant && constant->getValue().getActiveBits()<63)
          bytes=std::max(bytes,uint64_t(offset)+constant->getZExtValue());
        else if(base==&argument && !offset) {
          if(auto *size=dyn_cast<Argument>(length)) {
            if(pair>=0 && pair!=int(size->getArgNo()))opaque=true;
            pair=size->getArgNo();
          } else opaque=true;
        } else opaque=true;
      };
      for(Instruction &instruction:instructions(function)) {
        if(auto *load=dyn_cast<LoadInst>(&instruction))
          access(load->getPointerOperand(),ConstantInt::get(Type::getInt64Ty(context),module->getDataLayout().getTypeStoreSize(load->getType()).getFixedValue()),false);
        else if(auto *store=dyn_cast<StoreInst>(&instruction))
          access(store->getPointerOperand(),ConstantInt::get(Type::getInt64Ty(context),module->getDataLayout().getTypeStoreSize(store->getValueOperand()->getType()).getFixedValue()),true);
        else if(auto *memory=dyn_cast<MemIntrinsic>(&instruction)) {
          access(memory->getRawDest(),memory->getLength(),true);
          if(auto *transfer=dyn_cast<MemTransferInst>(memory))access(transfer->getRawSource(),memory->getLength(),false);
        }
      }
      auto tag=[&](const std::string &name) {return btf__add_decl_tag(types,name.c_str(),id,argument.getArgNo());};
      // Ignoring calls is not permission to promise that a forwarded input
      // stays read-only. Retain LLVM's established argument obligation.
      if(read && !write && argument.onlyReadsMemory() &&
         tag("ablation:arg:readonly")<0)return 4;
      if(!opaque && pair>=0 && !bytes && tag("ablation:arg:sz:"+std::to_string(pair))<0)return 4;
      if(!opaque && bytes && tag("ablation:arg:bytes:"+std::to_string(bytes))<0)return 4;
      if(opaque && tag("ablation:arg:unbounded-direct-access")<0)return 4;
    }
  }
  unsigned bytes;const void *data=btf__raw_data(types,&bytes);FILE *file=fopen(target,"wb");
  if(!data || !file || fwrite(data,1,bytes,file)!=bytes || fclose(file))return 5;
  printf("diagnostic direct source contracts: %u; native safety/progress and Linux lifetime discipline remain premises\n",count);
  btf__free(types);return 0;
}
