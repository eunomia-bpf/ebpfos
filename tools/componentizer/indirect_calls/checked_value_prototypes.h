// SPDX-License-Identifier: GPL-2.0-only
#pragma once
// Source type descriptions for CHECKED calls only. These facts select an ABI
// witness; they never select producers, close a target set, type a memory
// access or grant an erased receiver pointer bounds/trust/write authority.
struct CheckedPrototypeValues {
  Analysis &source;
  std::map<Value *,SmallVector<DbgValueInst *,2>> declarations;
  std::map<DIType *,std::set<unsigned>> described;
  explicit CheckedPrototypeValues(Analysis &source):source(source) {
    for(auto &f:source.m)for(auto &i:instructions(f))if(auto *dbg=dyn_cast<DbgValueInst>(&i))
      if(dbg->getNumVariableLocationOps()==1 && !dbg->isKillLocation() &&
         !dbg->getExpression()->getNumElements()) {
        auto *value=dbg->getValue();
        // LLVM counts an empty metadata location as one operand although
        // getValue() is null. A killed declaration supplies no source type.
        if(value && value->getType()->isPointerTy() && !value->getType()->getPointerAddressSpace())
          declarations[value].push_back(dbg);
      }
  }
  ImageTypes &types() {
    if(!source.sourceTypes)source.sourceTypes=std::make_unique<ImageTypes>(source.btfPath.c_str(),source.m.getDataLayout());
    return *source.sourceTypes;
  }
  const std::set<unsigned> &description(DIType *debug) {
    auto found=described.find(debug);if(found!=described.end())return found->second;
    std::set<unsigned> result;
    for(unsigned id:types().pointers) {
      std::set<std::pair<unsigned,DIType *>> seen;
      if(types().describes(id,debug,seen,true,true)) {
        unsigned pointee=source.btf.strip(source.btf.type(id)->type);
        if(pointee)result.insert(pointee);
      }
    }
    return described.emplace(debug,std::move(result)).first->second;
  }
  std::set<unsigned> objects(Value *value,Instruction *use,unsigned depth=0) {
    std::set<unsigned> result;if(depth>16 || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return result;
    value=value->stripPointerCastsAndAliases();
    if(unsigned known=source.objectType(value))result.insert(known);
    for(auto *dbg:declarations[value]) {
      if(dbg->getNumVariableLocationOps()!=1 || dbg->getValue()!=value ||
         dbg->getExpression()->getNumElements())continue;
      Analysis::SourceView view{value,0,0,{dbg}};
      if(!source.viewApplies(view,use))continue;
      auto &ids=description(dbg->getVariable()->getType());result.insert(ids.begin(),ids.end());
    }
    if(auto *load=dyn_cast<LoadInst>(value)) {
      auto *gep=dyn_cast<GEPOperator>(load->getPointerOperand()->stripPointerCastsAndAliases());
      if(!gep || gep->getPointerAddressSpace())return result;
      APInt offset(source.m.getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
      if(!gep->accumulateConstantOffset(source.m.getDataLayout(),offset) || offset.isNegative() || offset.getActiveBits()>63)return result;
      auto roots=objects(gep->getPointerOperand(),load,depth+1);
      for(unsigned root:roots) {
        auto *record=source.btf.type(source.btf.strip(root));
        if(!record || !btf_is_struct(record))continue;
        // Byte addressing retains a separately declared source record.
        // Aggregate addressing must also match that record's full storage;
        // a different first-member alias is not a competing field access.
        if(!gep->getSourceElementType()->isIntegerTy(8) &&
           !matchesStorage(types(),gep->getSourceElementType(),root))continue;
        unsigned field=source.atOffset(root,offset.getZExtValue());
        auto *pointer=source.btf.type(source.btf.strip(field));
        if(pointer && btf_is_ptr(pointer))result.insert(source.btf.strip(pointer->type));
      }
    }
    result.erase(0);return result;
  }
  unsigned get(CallBase *call) {
    if(call->isInlineAsm() || call->hasOperandBundles() || call->getFunctionType()->isVarArg())return 0;
    auto candidates=objects(call->getCalledOperand(),call);
    unsigned selected=0;
    for(unsigned id:candidates) {
      auto *p=source.btf.type(id);
      if(!p || !btf_is_func_proto(p) || btf_vlen(p)!=call->arg_size() || !abiType(source.btf,call->getType(),p->type))return 0;
      for(unsigned i=0;i<call->arg_size();++i)
        if(!btf_params(p)[i].type || !abiType(source.btf,call->getArgOperand(i)->getType(),btf_params(p)[i].type))return 0;
      if(selected) {
        std::set<std::pair<unsigned,unsigned>> seen;
        if(!source.btf.sameGraph(selected,id,seen))return 0;
        auto *previous=source.btf.type(selected);
        for(unsigned i=0;i<call->arg_size();++i) {
          StringRef a=btf__name_by_offset(source.btf.data,btf_params(previous)[i].name_off),
            b=btf__name_by_offset(source.btf.data,btf_params(p)[i].name_off);
          if((a.contains("__") || b.contains("__")) && a!=b)return 0;
        }
      } else selected=id;
    }
    return selected;
  }
};
