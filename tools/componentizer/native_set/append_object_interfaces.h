// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "object_formal_name.h"
#include "object_formals.h"
#include "declarations.h"
#include "../btf_image_types.h"
#include "../btf_object_layout.h"
namespace ebpfos::native_set {
// Carry already emitted fixed-object interfaces onto a retained image's type
// graph. Reuse the original prototype's real types; create no record layouts.
inline unsigned appendObjectInterfaces(llvm::Module &module,ImageTypes &image,const List &list) {
  using namespace llvm;unsigned count=0;
  for(auto &[symbol,entry]:list.entries) {
    StringRef original,object,storage;unsigned index=0;
    if(!objectFormalName(symbol,original,index,object,storage) || !image.image.find(BTF_KIND_FUNC,symbol).empty())continue;
    auto ids=image.image.find(BTF_KIND_FUNC,original);auto *body=module.getFunction(symbol);
    auto *scope=body?body->getSubprogram():nullptr;auto sig=scope&&scope->getType()?scope->getType()->getTypeArray():DITypeRefArray();
    auto *global=module.getNamedGlobal(object);auto base=list.entries.find(original.str());
    auto *p=ids.size()==1?image.image.type(image.image.type(ids[0])->type):nullptr;
    bool valid=body && !body->isDeclaration() && !body->isVarArg() && body->getCallingConv()==CallingConv::C &&
        !body->getAddressSpace() && scope && scope->getAnnotations().empty() &&
        p && btf_is_func_proto(p) && btf_vlen(p)==body->arg_size()+1 && index<btf_vlen(p) &&
        sig.size()==body->arg_size()+1 && !image.functionSignatureTags.count(ids[0]) &&
        base!=list.entries.end() && base->second.arguments.back()==entry.arguments.back() &&
        global && permanentZeroObject(*global) && objectStorageContract(*global)==storage;
    if(valid)valid=image.describesParameter(p->type,dyn_cast_or_null<DIType>(sig[0]));
    for(auto &contract:list.contracts)if(contract.arguments[0]==original || contract.arguments[0]==symbol)valid=false;
    SmallVector<std::pair<std::string,unsigned>,5> params;unsigned slot=0;
    for(unsigned i=0;valid && i<btf_vlen(p);++i)if(i!=index) {
      valid=objectParameterLayout(image,btf_params(p)[i].type,dyn_cast_or_null<DIType>(sig[slot+1]));
      params.push_back({"arg"+std::to_string(i),btf_params(p)[i].type});++slot;
    }
    if(!valid)report_fatal_error(Twine("cannot retain native fixed-object interface: ")+symbol);
    unsigned result=p->type;int prototype=btf__add_func_proto(image.image.data,result);
    if(prototype<0)report_fatal_error("cannot append fixed-object prototype");
    for(auto &[name,type]:params)if(btf__add_func_param(image.image.data,name.c_str(),type)<0)
      report_fatal_error("cannot append fixed-object formal");
    int function=btf__add_func(image.image.data,symbol.c_str(),BTF_FUNC_GLOBAL,prototype);
    if(function<0 || btf__add_decl_tag(image.image.data,"bpf_kfunc",function,-1)<0)
      report_fatal_error("cannot append fixed-object interface");
    ++count;
  }
  return count;
}
}
