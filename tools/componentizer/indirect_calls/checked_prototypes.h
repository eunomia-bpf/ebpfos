// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_value_prototypes.h"
#include "checked_callsite_types.h"
// Included after Analysis. Linux records both the iterator and the fully typed
// probe stub in each tracepoint initializer. Recover that declared signature,
// never a signature guessed from an erased pointer or a function-name prefix.
struct CheckedCallPrototypes {
  Analysis &source;
  CheckedPrototypeValues values;
  CheckedCallsiteTypes callsiteTypes;
  struct Probe {GlobalVariable *object;Function *stub;unsigned arrayOffset,record,funcOffset,dataOffset;};
  std::map<Function *,SmallVector<Probe,1>> iterators;
  explicit CheckedCallPrototypes(Analysis &source):source(source),values(source),callsiteTypes(source,values) {
    for(auto &g:source.m.globals()) {
      unsigned var=source.variable(&g);
      auto *record=var ? source.btf.type(source.btf.strip(source.btf.type(var)->type)) : nullptr;
      if(!record || !btf_is_struct(record) || source.btf.name(source.btf.strip(source.btf.type(var)->type))!="tracepoint")continue;
      Function *iterator=nullptr,*stub=nullptr;unsigned arrayOffset=0,probeRecord=0;
      for(unsigned i=0;i<btf_vlen(record);++i) {
        if(btf_member_bitfield_size(record,i) || btf_member_bit_offset(record,i)%8)continue;
        StringRef name=btf__name_by_offset(source.btf.data,btf_members(record)[i].name_off);
        unsigned offset=btf_member_bit_offset(record,i)/8;
        auto *value=source.initialAt(&g,offset);
        if(name=="iterator" && value)iterator=function(value);
        if(name=="probestub" && value)stub=function(value);
        if(name=="funcs") {
          auto *pointer=source.btf.type(source.btf.strip(btf_members(record)[i].type));
          if(pointer && btf_is_ptr(pointer)){arrayOffset=offset;probeRecord=source.btf.strip(pointer->type);}
        }
      }
      auto *probe=source.btf.type(probeRecord);
      if(!iterator || !stub || !probe || !btf_is_struct(probe) || source.btf.name(probeRecord)!="tracepoint_func")continue;
      std::optional<unsigned> funcOffset,dataOffset;
      for(unsigned i=0;i<btf_vlen(probe);++i) {
        if(btf_member_bitfield_size(probe,i) || btf_member_bit_offset(probe,i)%8)continue;
        StringRef name=btf__name_by_offset(source.btf.data,btf_members(probe)[i].name_off);
        if(name=="func")funcOffset=btf_member_bit_offset(probe,i)/8;
        if(name=="data")dataOffset=btf_member_bit_offset(probe,i)/8;
      }
      if(funcOffset && dataOffset)
        iterators[iterator].push_back({&g,stub,arrayOffset,probeRecord,*funcOffset,*dataOffset});
    }
  }
  unsigned traceProbe(CallBase *call) {
    if(call->isInlineAsm() || call->hasOperandBundles() || call->getCallingConv()!=CallingConv::C ||
       call->getFunctionType()->isVarArg() || !call->arg_size())return 0;
    auto found=iterators.find(call->getFunction());if(found==iterators.end())return 0;
    auto *target=dyn_cast<LoadInst>(call->getCalledOperand()->stripPointerCastsAndAliases());
    auto *data=dyn_cast<LoadInst>(call->getArgOperand(0)->stripPointerCastsAndAliases());
    if(!target || !data || target->isAtomic() || data->isAtomic())return 0;
    int64_t funcAt=0,dataAt=0;
    auto *base=GetPointerBaseWithConstantOffset(target->getPointerOperand(),funcAt,source.m.getDataLayout());
    auto *dataBase=GetPointerBaseWithConstantOffset(data->getPointerOperand(),dataAt,source.m.getDataLayout());
    if(base!=dataBase || call->arg_size()!=call->getFunction()->arg_size())return 0;
    for(unsigned i=1;i<call->arg_size();++i)if(call->getArgOperand(i)!=call->getFunction()->getArg(i))return 0;
    unsigned result=0;
    for(auto &probe:found->second) {
      if(funcAt!=probe.funcOffset || dataAt!=probe.dataOffset || call->getFunctionType()!=probe.stub->getFunctionType())return 0;
      if(!source.sourceTypes)source.sourceTypes=std::make_unique<ImageTypes>(source.btfPath.c_str(),source.m.getDataLayout());
      std::set<Value *> visited;unsigned seeds=0;
      std::function<bool(Value *)> array=[&](Value *value) {
        value=value->stripPointerCastsAndAliases();
        if(!visited.insert(value).second)return true;
        if(auto *load=dyn_cast<LoadInst>(value)) {
          int64_t at=0;auto *root=GetPointerBaseWithConstantOffset(load->getPointerOperand(),at,source.m.getDataLayout());
          if(root!=probe.object || at!=probe.arrayOffset || load->isAtomic())return false;
          ++seeds;return true;
        }
        if(auto *phi=dyn_cast<PHINode>(value)) {
          if(!phi->getNumIncomingValues())return false;
          for(auto &incoming:phi->incoming_values())if(!array(incoming))return false;
          return true;
        }
        if(auto *gep=dyn_cast<GetElementPtrInst>(value)) {
          if(gep->getNumIndices()!=1 || !matchesStorage(*source.sourceTypes,gep->getSourceElementType(),probe.record))return false;
          return array(gep->getPointerOperand());
        }
        return false;
      };
      if(!array(base) || !seeds)return 0;
      unsigned prototype=source.prototype(probe.stub);auto *p=source.btf.type(prototype);
      auto *owner=source.btf.type(source.prototype(call->getFunction()));
      if(!p || !owner || !btf_is_func_proto(p) || !btf_is_func_proto(owner) ||
         btf_vlen(p)!=call->arg_size() || btf_vlen(owner)!=call->arg_size() ||
         !abiType(source.btf,call->getType(),p->type))return 0;
      for(unsigned i=0;i<call->arg_size();++i) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(!abiType(source.btf,call->getArgOperand(i)->getType(),btf_params(p)[i].type) ||
           !source.btf.sameGraph(btf_params(p)[i].type,btf_params(owner)[i].type,seen))return 0;
      }
      if(result && result!=prototype)return 0;
      result=prototype;
    }
    return result;
  }
  unsigned get(CallBase *call) {
    if(unsigned original=source.sourceCallPrototype(call,0))return original;
    if(unsigned probe=traceProbe(call))return probe;
    if(unsigned declared=values.get(call))return declared;
    return callsiteTypes.get(call);
  }
};
