// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "checked_debug_projections.h"
// Source type descriptions for CHECKED calls only. These facts select an ABI
// witness; they never select producers, close a target set, type a memory
// access or grant an erased receiver pointer bounds/trust/write authority.
struct CheckedPrototypeValues {
  Analysis &source;
  CheckedDebugPointers debugPointers;
  std::map<Value *,SmallVector<DbgValueInst *,2>> declarations;
  std::map<DIType *,std::set<unsigned>> described;
  bool completeSignatures=false,storedSignatures=false;
  explicit CheckedPrototypeValues(Analysis &source):source(source),debugPointers(source) {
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
    // A call-site C signature can outlive every pointer-to-FUNC_PROTO BTF
    // record (for example a symbol formerly called only directly). Match the
    // retained complete signature itself; never guess from register shape.
    auto *pointer=debugPointers.pointer(debug);
    auto *signature=pointer ? dyn_cast_or_null<DISubroutineType>(CheckedDebugPointers::unqualified(pointer->getBaseType())) : nullptr;
    if(completeSignatures && result.empty() && signature)for(unsigned id:source.btf.find(BTF_KIND_FUNC_PROTO,"")) {
      std::set<std::pair<unsigned,DIType *>> seen;
      if(types().describes(id,signature,seen,true,true))result.insert(id);
    }
    return described.emplace(debug,std::move(result)).first->second;
  }
  std::set<unsigned> objects(Value *value,Instruction *use,unsigned depth=0,bool projected=false) {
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
    if(auto *load=dyn_cast<LoadInst>(value);load && projected) {
      // Signature facts only: a source container view selects the field's
      // declared pointee. It grants no receiver type, bounds or write right.
      int64_t offset=0;auto *base=GetPointerBaseWithConstantOffset(
        load->getPointerOperand(),offset,source.m.getDataLayout());
      auto project=[&](unsigned record,int64_t at) {
        auto bytes=btf__resolve_size(source.btf.data,record);
        auto width=source.m.getDataLayout().getPointerSize();
        if(at<0 || bytes<0 || uint64_t(at)>uint64_t(bytes) || width>uint64_t(bytes)-uint64_t(at))return;
        auto *pointer=source.btf.type(source.btf.strip(source.atOffset(record,at)));
        // An untyped cell supplies no signature; explicit, incompatible
        // pointee graphs remain candidates and are refused by get().
        if(!pointer || !btf_is_ptr(pointer) || !source.btf.strip(pointer->type))return;
        result.insert(source.btf.strip(pointer->type));
      };
      auto *gep=dyn_cast<GEPOperator>(load->getPointerOperand()->stripPointerCastsAndAliases());
      for(unsigned record:objects(base,load,depth+1,true)) {
        if(gep && !gep->getSourceElementType()->isIntegerTy(8) &&
           !matchesStorage(types(),gep->getSourceElementType(),record))continue;
        project(record,offset);
      }
      for(auto *views:{&source.sourceViews,&source.effectSourceViews}) {
        auto found=views->find(base);if(found==views->end())continue;
        for(auto &view:found->second) {
          bool valid=false;
          for(auto *definition:view.definitions)if(auto *dbg=dyn_cast<DbgValueInst>(definition)) {
            if(dbg->getNumVariableLocationOps()!=1 || dbg->isKillLocation() || !dbg->getValue() ||
               !dbg->getValue()->getType()->isPointerTy() || dbg->getValue()->getType()->getPointerAddressSpace())continue;
            SmallVector<uint64_t,8> operations(dbg->getExpression()->getElements());
            if(!operations.empty() && operations.back()==dwarf::DW_OP_stack_value)operations.pop_back();
            auto *expression=DIExpression::get(source.m.getContext(),operations);int64_t adjustment=0,at=0;
            if(!expression->isValid() || !expression->extractIfOffset(adjustment))continue;
            auto *root=GetPointerBaseWithConstantOffset(dbg->getValue(),at,source.m.getDataLayout());
            if(root!=base || __builtin_add_overflow(at,adjustment,&at) || at!=view.offset)continue;
            Analysis::SourceView current{base,at,view.record,{dbg}};
            if(!source.viewApplies(current,load))continue;
            for(unsigned candidate:description(dbg->getVariable()->getType())) {
              std::set<std::pair<unsigned,unsigned>> seen;
              valid |= source.btf.sameGraph(candidate,view.record,seen);
            }
          }
          int64_t at;
          if(valid && !__builtin_sub_overflow(offset,view.offset,&at))project(view.record,at);
        }
      }
    } else if(auto *load=dyn_cast<LoadInst>(value)) {
      auto *gep=dyn_cast<GEPOperator>(load->getPointerOperand()->stripPointerCastsAndAliases());
      if(!gep || gep->getPointerAddressSpace())return result;
      APInt offset(source.m.getDataLayout().getIndexTypeSizeInBits(gep->getType()),0);
      if(!gep->accumulateConstantOffset(source.m.getDataLayout(),offset) || offset.isNegative() || offset.getActiveBits()>63)return result;
      auto roots=objects(gep->getPointerOperand(),load,depth+1,projected);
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
  bool callABI(CallBase *call,unsigned id) {
    auto *prototype=source.btf.type(id);
    if(!prototype || !btf_is_func_proto(prototype) || btf_vlen(prototype)!=call->arg_size() ||
       !ebpfos::checkedRegisterType(source.btf,call->getType(),prototype->type))return false;
    for(unsigned i=0;i<call->arg_size();++i)
      if(!btf_params(prototype)[i].type ||
         !ebpfos::checkedRegisterType(source.btf,call->getArgOperand(i)->getType(),btf_params(prototype)[i].type))return false;
    return true;
  }
  bool local(Value *value,Instruction *use,std::set<unsigned> &candidates,std::set<unsigned> &preferred) {
    candidates=objects(value,use);
    auto projected=objects(value,use,0,true);
    candidates.insert(projected.begin(),projected.end());
    // Whole-value declarations constrain the call's expected signature.
    // Union field projections are alternatives, not simultaneous types of
    // the loaded value. Keep an alternative only when it agrees with every
    // independent whole-value declaration. A unique contradictory field,
    // conflicting whole declarations or an unknown callback graph refuses.
    auto collect=[&](const std::set<DIType *> &types,std::set<unsigned> &ids) {
      for(auto *type:types) {
        auto *pointer=debugPointers.pointer(type);
        if(!pointer || !isa_and_nonnull<DISubroutineType>(CheckedDebugPointers::unqualified(pointer->getBaseType())))continue;
        const auto &matched=description(pointer);if(matched.empty())return false;
        ids.insert(matched.begin(),matched.end());
      }
      return true;
    };
    std::set<unsigned> whole,fields;
    if(!collect(debugPointers.get(value,use,0,true,false),whole) ||
       !collect(debugPointers.get(value,use,0,false,true),fields))return false;
    // An assignment into a declared callback cell retains its expected C
    // signature even when optimization removes the later reload. This is a
    // source type witness only: it grants neither receiver access nor target
    // membership. The checked L1 call still validates the actual address.
    if(storedSignatures)for(auto *user:value->users())if(auto *store=dyn_cast<StoreInst>(user)) {
      if(store->getValueOperand()!=value || store->isAtomic() || store->isVolatile() ||
         !source.viewApplies({value,0,0,{store}},use))continue;
      int64_t offset=0;
      auto *base=GetPointerBaseWithConstantOffset(store->getPointerOperand(),offset,
                                                source.m.getDataLayout());
      if(offset<0 || uint64_t(offset)>UINT64_MAX/8)continue;
      std::set<DIType *> declared;
      for(auto *address:debugPointers.get(base,store)) {
        auto *pointer=debugPointers.pointer(address);
        if(pointer)debugPointers.fields(pointer->getBaseType(),uint64_t(offset)*8,declared);
      }
      // All consuming declarations constrain this SSA value independently;
      // an incompatible same-register graph must not be picked by ABI shape.
      if(!collect(declared,whole))return false;
    }
    // Overlapping fields describe alternative source signatures. The actual
    // call instruction constrains their argument/result ABI; it cannot choose
    // between different complete pointee graphs with the same register shape.
    // Independent whole-value/object declarations remain mandatory below.
    // The emitted L1 dispatch still checks the target's complete prototype.
    if(auto *call=dyn_cast<CallBase>(use);call && !call->getFunctionType()->isVarArg() &&
       value->stripPointerCastsAndAliases()==call->getCalledOperand()->stripPointerCastsAndAliases() &&
       fields.size()>1) {
      for(auto it=fields.begin();it!=fields.end();)
        if(!callABI(call,*it))it=fields.erase(it);else ++it;
      if(fields.empty())return false;
    }
    if(!whole.empty() && !fields.empty()) {
      std::set<unsigned> compatible;
      for(unsigned field:fields) {
        bool agrees=true;
        for(unsigned declaration:whole) {
          std::set<std::pair<unsigned,unsigned>> seen;
          agrees &= source.btf.sameGraph(field,declaration,seen);
        }
        if(agrees)compatible.insert(field);
      }
      if(compatible.empty())return false;
      fields=std::move(compatible);
    }
    // Additional flow facts can expose equivalent BTF encodings. Preserve
    // an existing export's source ID, but only after validating every current
    // candidate below; this is never an alternate path around a refusal.
    preferred=candidates;preferred.insert(whole.begin(),whole.end());
    std::set<unsigned> priorFields;
    if(collect(debugPointers.get(value,use,0,false,true,false),priorFields))
      preferred.insert(priorFields.begin(),priorFields.end());
    candidates.insert(whole.begin(),whole.end());
    candidates.insert(fields.begin(),fields.end());
    return true;
  }
  static bool samePrototype(Analysis &source,unsigned left,unsigned right) {
    auto *a=source.btf.type(left),*b=source.btf.type(right);
    if(!a || !b || !btf_is_func_proto(a) || !btf_is_func_proto(b) || btf_vlen(a)!=btf_vlen(b))return false;
    std::set<std::pair<unsigned,unsigned>> seen;
    if(!source.btf.sameGraph(left,right,seen))return false;
    for(unsigned i=0;i<btf_vlen(a);++i) {
      StringRef x=btf__name_by_offset(source.btf.data,btf_params(a)[i].name_off),
        y=btf__name_by_offset(source.btf.data,btf_params(b)[i].name_off);
      if((x.contains("__") || y.contains("__")) && x!=y)return false;
    }
    return true;
  }
  bool samePrototype(unsigned left,unsigned right) {return samePrototype(source,left,right);}
  // Symbol BTF survives lazy body loading. Join its complete source graph
  // directly with every incoming callback graph, without synthesizing debug
  // types or materializing a callee. Unknown edges and cycles prove nothing.
  std::set<unsigned> symbolFlow(Value *value,Instruction *use,SmallPtrSetImpl<Value *> &active,unsigned depth=0) {
    if(depth>16 || !value->getType()->isPointerTy() || value->getType()->getPointerAddressSpace())return {};
    value=value->stripPointerCastsAndAliases();
    if(!active.insert(value).second)return {};
    auto leave=make_scope_exit([&]{active.erase(value);});
    std::set<unsigned> result,preferred;
    if(!local(value,use,result,preferred))return {};
    if(result.empty()) {
      if(auto *target=dyn_cast<Function>(value)) {
        unsigned prototype=source.prototype(target);
        auto symbols=source.btf.find(BTF_KIND_FUNC,target->getName());
        bool complete=prototype && !symbols.empty();
        // Analysis::prototype also serves older static-call equivalence and
        // can erase qualifiers. A symbol used as a checked value needs every
        // exact-name FUNC contract, including qualifiers/tags, to agree.
        for(unsigned id:symbols)complete &= samePrototype(prototype,source.btf.type(id)->type);
        if(complete && ebpfos::CheckedDispatch::nativeABI(*target,types(),prototype))result.insert(prototype);
      } else {
        SmallVector<std::pair<Value *,Instruction *>,4> incoming;
        if(auto *phi=dyn_cast<PHINode>(value))for(unsigned i=0;i<phi->getNumIncomingValues();++i)
          incoming.push_back({phi->getIncomingValue(i),phi->getIncomingBlock(i)->getTerminator()});
        if(auto *select=dyn_cast<SelectInst>(value)) {
          incoming.push_back({select->getTrueValue(),select});incoming.push_back({select->getFalseValue(),select});
        }
        for(auto &[input,edge]:incoming) {
          auto facts=symbolFlow(input,edge,active,depth+1);if(facts.empty())return {};
          result.insert(facts.begin(),facts.end());
        }
      }
    }
    if(result.empty())return {};
    for(unsigned id:result)if(!samePrototype(*result.begin(),id))return {};
    return result;
  }
  unsigned resolve(CallBase *call) {
    if(call->isInlineAsm() || call->hasOperandBundles() || call->getFunctionType()->isVarArg())return 0;
    std::set<unsigned> candidates,preferred;
    if(!local(call->getCalledOperand(),call,candidates,preferred))return 0;
    if(candidates.empty()) {
      SmallPtrSet<Value *,16> active;
      candidates=symbolFlow(call->getCalledOperand(),call,active);
    }
    unsigned selected=0;
    for(unsigned id:candidates) {
      auto *p=source.btf.type(id);
      if(!callABI(call,id))return 0;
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
    for(unsigned id:preferred)if(candidates.count(id))return id;
    return selected;
  }
  unsigned get(CallBase *call) {
    // A standalone prototype search is broader than a declared pointer-cell
    // witness (it can contain several typedef encodings). Keep an existing
    // complete proof; consult the broader source signatures only for gaps.
    if(unsigned existing=resolve(call))return existing;
    completeSignatures=true;described.clear();
    unsigned result=resolve(call);
    if(!result) {
      // Preserve every previous complete proof before consulting additional
      // consuming contexts, which may contain casts for unrelated uses.
      storedSignatures=true;result=resolve(call);storedSignatures=false;
    }
    completeSignatures=false;described.clear();return result;
  }
  SmallVector<unsigned,2> unionAlternatives(CallBase *call) {
    SmallVector<unsigned,2> result;
    if(!isa<CallInst>(call) || call->isInlineAsm() || call->hasOperandBundles() ||
       call->getCallingConv()!=CallingConv::C || call->getFunctionType()->isVarArg())return result;
    // An independent whole-value callback declaration remains mandatory;
    // a union is not an escape hatch around conflicting declarations.
    for(auto *type:debugPointers.get(call->getCalledOperand(),call,0,true,false)) {
      auto *p=debugPointers.pointer(type);
      if(p && isa_and_nonnull<DISubroutineType>(CheckedDebugPointers::unqualified(p->getBaseType())))return {};
    }
    auto signatures=debugPointers.unionSignatures(call->getCalledOperand(),call);
    if(signatures.empty())return result;
    std::set<unsigned> candidates,preferred;
    if(!local(call->getCalledOperand(),call,candidates,preferred) || candidates.empty())return {};
    completeSignatures=true;described.clear();
    auto leave=make_scope_exit([&]{completeSignatures=false;described.clear();});
    for(auto *signature:signatures) {
      const auto &ids=description(signature);if(ids.empty())return {};
      unsigned first=*ids.begin();
      for(unsigned id:ids)if(!samePrototype(first,id) || !callABI(call,id))return {};
      if(!llvm::any_of(result,[&](unsigned id){return samePrototype(first,id);}))result.push_back(first);
    }
    for(unsigned candidate:candidates)
      if(!llvm::any_of(result,[&](unsigned id){return samePrototype(candidate,id);}))return {};
    return result.size()>1 ? result : SmallVector<unsigned,2>{};
  }
};
