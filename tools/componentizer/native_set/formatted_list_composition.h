// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "string_contract_name.h"
#include "null_formal_name.h"
#include "string_contract_types.h"
#include "declarations.h"
#include "call_witness.h"
#include "formatted_list_name.h"
#include "../btf_debug_types.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/ValueHandle.h"
namespace ebpfos::native_set {
// A source frame may be formed after an earlier native import has selected
// __str or literal-NULL projections. Recover the original call only while
// selecting a complete list adapter; an unselected call keeps its old ABI.
struct FormattedListComposition {
  struct Call {
    llvm::WeakVH temporary;
    llvm::Function *callee;
    llvm::SmallVector<llvm::Value *,8> arguments;
    llvm::AttributeList attributes;
    llvm::CallInst::TailCallKind tail;
    llvm::DebugLoc location;
    llvm::SmallVector<std::pair<unsigned,llvm::MDNode *>,8> metadata;
  };
  llvm::SmallVector<Call,16> calls;
  llvm::SmallVector<llvm::Function *,4> declarations;
  void finish() {
    using namespace llvm;
    for(auto &saved:calls)if(auto *call=dyn_cast_or_null<CallInst>(saved.temporary)) {
      IRBuilder<> b(call);auto *old=b.CreateCall(saved.callee,saved.arguments);
      old->setCallingConv(CallingConv::C);old->setAttributes(saved.attributes);
      old->setTailCallKind(saved.tail);old->setDebugLoc(saved.location);
      for(auto [kind,node]:saved.metadata)old->setMetadata(kind,node);
      call->replaceAllUsesWith(old);call->eraseFromParent();
    }
    for(auto *f:declarations)if(f->use_empty())f->eraseFromParent();
  }
};
template<class Match>
inline FormattedListComposition composeFormattedListCalls(llvm::Module &m,List &list,
                                                          ImageTypes &image,Match match) {
  using namespace llvm;FormattedListComposition out;DIBuilder debug(m,true);
  auto *file=debug.createFile("matching-image-formatted-list",".");
  auto prototype=[&](StringRef name)->const btf_type * {
    auto ids=image.image.find(BTF_KIND_FUNC,name);
    if(ids.size()!=1 || image.functionSignatureTags.count(ids[0]))return nullptr;
    auto *p=image.image.type(image.image.type(ids[0])->type);
    return p && btf_is_func_proto(p)?p:nullptr;
  };
  auto clean=[&](StringRef name) {
    for(auto &contract:list.contracts)if(contract.arguments[0]==name)return false;
    return true;
  };
  SmallVector<Function *,16> sources;
  for(Function &f:m)if(f.isDeclaration())sources.push_back(&f);
  for(Function *source:sources) {
    auto mapping=list.sources.find(source->getName().str());
    StringRef name=mapping!=list.sources.end()?StringRef(mapping->second):source->getName();
    bool witnessed=false;
    if(!list.entries.count(name.str())) {
      name=ebpfos::nativeEssentialName(source->getName());witnessed=true;
    }
    if(!list.entries.count(name.str()))continue;
    auto *p=prototype(name);
    if(!p || !clean(name) || source->getCallingConv()!=CallingConv::C ||
        source->getAddressSpace() || !match(image,*source,p))continue;
    // Each original slot names a still-present source argument, or NULL.
    SmallVector<int,16> slots;for(unsigned i=0;i<source->arg_size();++i)slots.push_back(i);
    std::set<int> stringSlots;
    bool valid=true,projected=false;
    for(;;) {
      StringRef original;unsigned index=0,mask=0;bool string=stringContractName(name,original,index);
      if(!string){original=name;if(!nullFormalName(original,mask))break;}
      auto before=list.entries.find(original.str()),after=list.entries.find(name.str());
      auto *q=prototype(original);
      if(before==list.entries.end() || after==list.entries.end() ||
          before->second.arguments.back()!=after->second.arguments.back() ||
          !clean(original) || !q || !image.equivalent(p->type,q->type) ||
          btf_vlen(q)>16 || (string ? btf_vlen(p)!=btf_vlen(q) || index>=btf_vlen(q) ||
            !kernelStringParameter(image.image,btf_params(q)[index].type) :
            (mask>>btf_vlen(q)) || btf_vlen(p)+llvm::popcount(mask)!=btf_vlen(q))) {valid=false;break;}
      SmallVector<int,16> expanded;unsigned current=0;
      for(unsigned i=0;i<btf_vlen(q);++i) {
        StringRef oldName=btf__name_by_offset(image.image.data,btf_params(q)[i].name_off);
        if(!string && (mask&(1u<<i))) {
          auto *t=image.image.type(image.image.strip(btf_params(q)[i].type,false));
          valid &= t && btf_is_ptr(t) && !oldName.contains("__");expanded.push_back(-1);continue;
        }
        StringRef newName=btf__name_by_offset(image.image.data,btf_params(p)[current].name_off);
        valid &= image.equivalent(btf_params(q)[i].type,btf_params(p)[current].type) &&
            (string && i==index ? !oldName.contains("__") && newName.str()==oldName.str()+"__str" : oldName==newName);
        expanded.push_back(slots[current++]);
      }
      if(!valid)break;
      if(string)stringSlots.insert(slots[index]);
      slots=std::move(expanded);name=original;p=q;projected=true;
    }
    if(!valid || !projected)continue;
    // Only a registered fixed-format list interface justifies this view.
    bool candidate=false;
    for(auto &[entry,row]:list.entries) {
      StringRef original;unsigned fmt=0,va=0;std::string profile,format,prefix;
      if(formattedListName(entry,original,fmt,va,profile,format,prefix) && original==name &&
          fmt<slots.size() && va<slots.size() && slots[fmt]>=0 && slots[va]>=0 &&
          llvm::all_of(stringSlots,[&](int slot){return slot==slots[fmt];}))candidate=true;
    }
    if(!candidate)continue;
    std::string alias=name.str()+".source-formatted-view."+source->getName().str();
    if(m.getNamedValue(alias))continue;
    SmallVector<Type *,16> parameters;SmallVector<Metadata *,16> signature;
    ebpfos::DebugTypes types(image,debug,file,true);signature.push_back(types.get(p->type));
    for(unsigned i=0;i<slots.size();++i) {
      parameters.push_back(slots[i]<0?PointerType::get(m.getContext(),0):source->getArg(slots[i])->getType());
      signature.push_back(types.get(btf_params(p)[i].type));
    }
    if(!types.supported)continue;
    auto *view=Function::Create(FunctionType::get(source->getReturnType(),parameters,false),GlobalValue::ExternalLinkage,alias,m);
    auto *description=debug.createSubroutineType(debug.getOrCreateTypeArray(signature));
    view->setSubprogram(DISubprogram::get(m.getContext(),file,alias,alias,file,1,description,1,nullptr,0,0,DINode::FlagPrototyped,DISubprogram::SPFlagZero,nullptr));
    list.sources.emplace(alias,name.str());out.declarations.push_back(view);
    SmallVector<CallInst *,16> calls;
    for(User *user:source->users())if(auto *call=dyn_cast<CallInst>(user);call &&
        call->getCalledFunction()==source && call->getFunctionType()==source->getFunctionType() &&
        call->getCallingConv()==CallingConv::C && !call->isMustTailCall() && !call->hasOperandBundles() &&
        (!witnessed || checkedNativeCall(*call)))calls.push_back(call);
    for(CallInst *call:calls) {
      FormattedListComposition::Call saved; saved.callee=source;
      for(Value *arg:call->args())saved.arguments.push_back(arg);
      saved.attributes=call->getAttributes();saved.tail=call->getTailCallKind();saved.location=call->getDebugLoc();call->getAllMetadata(saved.metadata);
      IRBuilder<> b(call);SmallVector<Value *,16> args;
      for(int slot:slots)args.push_back(slot<0?ConstantPointerNull::get(PointerType::get(m.getContext(),0)):call->getArgOperand(slot));
      auto *next=b.CreateCall(view,args);next->setDebugLoc(call->getDebugLoc());saved.temporary=next;
      call->replaceAllUsesWith(next);call->eraseFromParent();out.calls.push_back(std::move(saved));
    }
  }
  debug.finalize();return out;
}
}
