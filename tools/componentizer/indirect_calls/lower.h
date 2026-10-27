// SPDX-License-Identifier: GPL-2.0-only
// Included after IndirectAnalysis in the source-BTF compiler plugin.
#include "../scope/callx.h"
struct IndirectLower:PassInfoMixin<IndirectLower> {
  using Field=IndirectAnalysis::Field;
  std::map<Function *,uint64_t> identities;
  std::map<uint64_t,Function *> identityOwners;
  std::set<Argument *> encodedArguments;
  std::map<Argument *,unsigned> argumentPrototypes;
  std::set<Field> encodedFields;
  std::set<GlobalVariable *> encodedTables;
  IndirectAnalysis *sourceAnalysis=nullptr;
  std::map<LoadInst *,std::set<Field>> readFields;
  bool fieldsEncoded(const std::set<Field> &fields) {
    return !fields.empty() && llvm::all_of(fields,[&](Field field){return encodedFields.count(field);});
  }
  bool encodedLoad(LoadInst *load) {
    return sourceAnalysis &&
      (fieldsEncoded(readFields.at(load)) ||
       encodedTables.count(sourceAnalysis->a.callbackTable(load->getPointerOperand())));
  }
  bool representationABI(const AttributeSet &attributes) {
    for(auto kind:{Attribute::Alignment,Attribute::Dereferenceable,Attribute::DereferenceableOrNull,
                  Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,
                  Attribute::StructRet,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
      if(attributes.hasAttribute(kind))return false;
    return true;
  }
  void argumentSources(Value *v,Analysis &a,unsigned proto,std::set<Value *> &path) {
    if(!path.insert(v).second)return;
    auto *bare=v->stripPointerCastsAndAliases();
    if(auto *arg=dyn_cast<Argument>(bare)) {
      auto &values=a.flow(arg);bool okay=a.closedInputs(arg->getParent()) && values.unknown.empty() && !values.targets.empty();
      for(auto *f:values.targets){std::set<std::pair<unsigned,unsigned>> seen;okay &= sameType(a.btf,proto,a.prototype(f),seen);}
      if(okay) {
        auto old=argumentPrototypes.find(arg);
        if(old!=argumentPrototypes.end()) {std::set<std::pair<unsigned,unsigned>> seen;
          if(!sameType(a.btf,proto,old->second,seen)){path.erase(v);return;}
        }
        encodedArguments.insert(arg);argumentPrototypes[arg]=proto;
        for(auto *call:a.callers[arg->getParent()])argumentSources(call->getArgOperand(arg->getArgNo()),a,proto,path);
      }
    } else if(auto *select=dyn_cast<SelectInst>(bare)) {
      argumentSources(select->getTrueValue(),a,proto,path);argumentSources(select->getFalseValue(),a,proto,path);
    } else if(auto *phi=dyn_cast<PHINode>(bare))for(auto &value:phi->incoming_values())argumentSources(value,a,proto,path);
    else if(auto *load=dyn_cast<LoadInst>(bare))if(auto *table=a.callbackTable(load->getPointerOperand()))
      encodedTables.insert(table);
    path.erase(v);
  }
  uint64_t identity(Function *f) {
    auto old=identities.find(f);if(old!=identities.end())return old->second;
    uint64_t id=ebpfos::sourceFunctionIdentity(*f);
    if(!id || (identityOwners.count(id) && identityOwners[id]!=f))
      report_fatal_error("function entry identity collision");
    identityOwners[id]=f;return identities[f]=id;
  }
  bool scalarFlow(Value *v,std::set<Value *> &path) {
    // A loop-carried PHI/selection keeps the same representation. Every
    // other input must still reach a supported producer; revisiting its SSA
    // cycle does not introduce another stored function value.
    if(!path.insert(v).second)return isa<PHINode>(v) || isa<SelectInst>(v) || isa<FreezeInst>(v);
    auto *bare=v->stripPointerCastsAndAliases();bool okay=false;
    if(function(bare) || isa<ConstantPointerNull>(bare))okay=true;
    else if(auto *arg=dyn_cast<Argument>(bare))okay=encodedArguments.count(arg);
    else if(auto *load=dyn_cast<LoadInst>(bare))okay=encodedLoad(load) &&
      (load->getType()->isPointerTy() || load->getType()->isIntegerTy(64));
    else if(auto *zero=dyn_cast<ConstantInt>(bare))okay=zero->isZero() && zero->getBitWidth()==64;
    else if(auto *cast=dyn_cast<Operator>(bare);cast && cast->getOpcode()==Instruction::PtrToInt &&
            cast->getType()->isIntegerTy(64))okay=scalarFlow(cast->getOperand(0),path);
    else if(auto *s=dyn_cast<SelectInst>(bare))okay=scalarFlow(s->getTrueValue(),path) && scalarFlow(s->getFalseValue(),path);
    else if(auto *p=dyn_cast<PHINode>(bare)){okay=true;for(auto &in:p->incoming_values())okay &= scalarFlow(in,path);}
    else if(auto *f=dyn_cast<FreezeInst>(bare))okay=scalarFlow(f->getOperand(0),path);
    path.erase(v);return okay;
  }
  bool scalarFlow(Value *v) {std::set<Value *> path;return scalarFlow(v,path);}
  bool storageValueUsers(Value *value,Analysis &a,
                        const std::map<CallBase *,IndirectAnalysis::Site *> &calls,
                        std::set<Value *> &seen) {
    if(!seen.insert(value).second)return true;
    // A merge may also have a constant-only incoming SSA branch. Translate
    // that branch only if all its users agree on the representation too.
    if(auto *phi=dyn_cast<PHINode>(value)) {
      for(auto &input:phi->incoming_values())if(!isa<Constant>(input) &&
          !storageValueUsers(input,a,calls,seen))return false;
    } else if(auto *select=dyn_cast<SelectInst>(value)) {
      for(auto *input:{select->getTrueValue(),select->getFalseValue()})if(!isa<Constant>(input) &&
          !storageValueUsers(input,a,calls,seen))return false;
    } else if(auto *freeze=dyn_cast<FreezeInst>(value)) {
      if(!isa<Constant>(freeze->getOperand(0)) && !storageValueUsers(freeze->getOperand(0),a,calls,seen))return false;
    }
    for(auto *user:value->users()) {
      if(isa<PHINode>(user) || isa<SelectInst>(user) || isa<FreezeInst>(user)) {
        if(!scalarFlow(user) || !storageValueUsers(user,a,calls,seen))return false;
      } else if(auto *call=dyn_cast<CallBase>(user)) {
        if(call->getCalledOperand()==value) {
          auto found=calls.find(call);
          if(found==calls.end() || !found->second->closed || !isa<CallInst>(call) ||
             call->hasOperandBundles() || cast<CallInst>(call)->isMustTailCall() ||
             call->getFunctionType()->isVarArg() || !scalarABI(*call) ||
             (found->second->values.targets.size()>1 && call->arg_size()>5))return false;
        }
        for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==value) {
          auto *callee=function(call->getCalledOperand());
          if(!callee || i>=callee->arg_size() || !encodedArguments.count(callee->getArg(i)))return false;
        }
      } else if(auto *compare=dyn_cast<ICmpInst>(user)) {
        auto *other=compare->getOperand(compare->getOperand(0)==value ? 1 : 0);
        if(!compare->isEquality() || !scalarFlow(other))return false;
        if(!isa<Constant>(other) && !storageValueUsers(other,a,calls,seen))return false;
      } else if(auto *store=dyn_cast<StoreInst>(user)) {
        if(store->getValueOperand()!=value ||
           (!encodedFields.count(sourceAnalysis->residence(store->getPointerOperand(),store)) &&
            !encodedTables.count(a.callbackTable(store->getPointerOperand()))))return false;
      } else return false;
    }
    return true;
  }
  bool scalarABI(CallBase &call) {
    auto simple=[](Type *t){return t->isIntegerTy() || (t->isPointerTy() && t->getPointerAddressSpace()==0);};
    auto *type=call.getFunctionType();
    if(!type->getReturnType()->isVoidTy() && !simple(type->getReturnType()))return false;
    for(auto *p:type->params())if(!simple(p))return false;
    return true;
  }
  Value *encode(Value *v,Instruction *before,DenseMap<Value *,Value *> &cache) {
    auto cached=cache.find(v);if(cached!=cache.end())return cached->second;
    IRBuilder<> builder(before);auto *type=builder.getInt64Ty();auto *bare=v->stripPointerCastsAndAliases();
    if(auto *f=function(bare))return ConstantInt::get(type,identity(f));
    if(auto *arg=dyn_cast<Argument>(bare);arg && encodedArguments.count(arg))return builder.CreatePtrToInt(arg,type,"entry.identity");
    if(auto *load=dyn_cast<LoadInst>(bare);load && encodedLoad(load))
      return load->getType()->isIntegerTy(64) ? static_cast<Value *>(load) : builder.CreatePtrToInt(load,type,"entry.identity");
    if(isa<ConstantPointerNull>(bare))return ConstantInt::get(type,0);
    if(auto *zero=dyn_cast<ConstantInt>(bare);zero && zero->isZero())return ConstantInt::get(type,0);
    if(auto *cast=dyn_cast<Operator>(bare);cast && cast->getOpcode()==Instruction::PtrToInt)
      return encode(cast->getOperand(0),before,cache);
    if(auto *s=dyn_cast<SelectInst>(bare)) {
      auto *left=encode(s->getTrueValue(),before,cache),*right=encode(s->getFalseValue(),before,cache);
      return cache[v]=builder.CreateSelect(s->getCondition(),left,right,"entry.identity");
    }
    if(auto *p=dyn_cast<PHINode>(bare)) {
      auto *out=PHINode::Create(type,p->getNumIncomingValues(),"entry.identity",p);
      cache[v]=out;
      for(unsigned i=0;i<p->getNumIncomingValues();++i)out->addIncoming(
        encode(p->getIncomingValue(i),p->getIncomingBlock(i)->getTerminator(),cache),p->getIncomingBlock(i));
      return out;
    }
    if(auto *f=dyn_cast<FreezeInst>(bare))return cache[v]=builder.CreateFreeze(encode(f->getOperand(0),before,cache));
    report_fatal_error("unsupported closed function-value representation");
  }
  Constant *encoded(Constant *v) {
    auto *pointer=dyn_cast<PointerType>(v->getType());
    if(!pointer || pointer->getAddressSpace()!=0)report_fatal_error("entry storage must be an ordinary source pointer");
    if(isa<ConstantPointerNull>(v))return v;
    auto *f=function(v);if(!f)report_fatal_error("initializer is not a closed function value");
    return ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(v->getContext()),identity(f)),pointer);
  }
  Constant *encodedTable(Constant *value) {
    if(auto *type=dyn_cast<ArrayType>(value->getType())) {
      SmallVector<Constant *> values;
      for(uint64_t i=0;i<type->getNumElements();++i)values.push_back(encodedTable(value->getAggregateElement(i)));
      return ConstantArray::get(type,values);
    }
    return encoded(value);
  }
  Constant *replaceLeaf(Constant *v,Type *type,uint64_t offset,Constant *replacement,const DataLayout &layout) {
    if(auto *s=dyn_cast<StructType>(type)) {
      auto *span=layout.getStructLayout(s);unsigned index=span->getElementContainingOffset(offset);
      SmallVector<Constant *> values;for(unsigned i=0;i<s->getNumElements();++i)values.push_back(v->getAggregateElement(i));
      values[index]=replaceLeaf(values[index],s->getElementType(index),offset-span->getElementOffset(index),replacement,layout);
      return ConstantStruct::get(s,values);
    }
    if(auto *array=dyn_cast<ArrayType>(type)) {
      uint64_t bytes=layout.getTypeAllocSize(array->getElementType());unsigned index=offset/bytes;
      SmallVector<Constant *> values;for(unsigned i=0;i<array->getNumElements();++i)values.push_back(v->getAggregateElement(i));
      values[index]=replaceLeaf(values[index],array->getElementType(),offset%bytes,replacement,layout);
      return ConstantArray::get(array,values);
    }
    if(offset || type!=replacement->getType())report_fatal_error("entry initializer leaf differs from its source layout");
    return replacement;
  }
  MDNode *description(Analysis &a,unsigned proto,StringRef name,const std::set<Function *> &targets,bool complete) {
    auto &c=a.m.getContext();SmallVector<Metadata *> members;
    for(auto *f:targets)members.push_back(ValueAsMetadata::get(f));
    auto mdInt=[&](unsigned n)->Metadata *{return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),n));};
    return MDNode::get(c,{mdInt(complete),mdInt(proto),MDString::get(c,name),MDNode::get(c,members)});
  }
  Function *dispatch(Analysis &a,IndirectAnalysis::Site &s,unsigned ordinal) {
    auto &c=a.m.getContext();auto *source=s.call->getFunctionType();
    SmallVector<Type *> params{Type::getInt64Ty(c)};for(auto *type:source->params())params.push_back(type);
    auto *f=Function::Create(FunctionType::get(source->getReturnType(),params,false),
      GlobalValue::InternalLinkage,"__ebpfos_dispatch_"+std::to_string(ordinal),a.m);
    f->addFnAttr(Attribute::NoInline);f->addFnAttr("ebpfos.generated","indirect-dispatch");
    f->addFnAttr("ebpfos.btf.prototype",std::to_string(s.prototype));
    // Compiler-generated code has real debug/BTF function information too.
    DIBuilder debug(a.m);auto *file=debug.createFile("indirect_calls","compiler");
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"eBPFOS indirect-call lowering",true,"",0);
    auto debugType=[&](Type *type)->DIType * {
      if(type->isVoidTy())return nullptr;
      if(type->isPointerTy())return debug.createPointerType(nullptr,a.m.getDataLayout().getPointerSizeInBits());
      return debug.createBasicType("integer",type->getIntegerBitWidth(),dwarf::DW_ATE_signed);
    };
    SmallVector<Metadata *> types{debugType(source->getReturnType())};
    for(auto *type:params)types.push_back(debugType(type));
    auto *sp=debug.createFunction(file,f->getName(),f->getName(),file,0,
      debug.createSubroutineType(debug.getOrCreateTypeArray(types)),0,DINode::FlagPrototyped,
      DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
    f->setSubprogram(sp);
    auto *entry=BasicBlock::Create(c,"entry",f),*invalid=BasicBlock::Create(c,"undefined.source.call",f);
    IRBuilder<> builder(entry);builder.SetCurrentDebugLocation(DILocation::get(c,0,0,sp));
    auto *choose=builder.CreateSwitch(f->getArg(0),invalid,s.values.targets.size());
    for(unsigned index=0;index<f->arg_size();++index) {
      std::string name=index ? "argument"+std::to_string(index) : "entry_identity";
      f->getArg(index)->setName(name);
      auto *variable=debug.createParameterVariable(sp,name,index+1,file,0,
        debugType(params[index]),true);
      debug.insertDbgValueIntrinsic(f->getArg(index),variable,debug.createExpression(),
        DILocation::get(c,0,0,sp),choose);
    }
    SmallVector<Value *> arguments;for(unsigned i=1;i<f->arg_size();++i)arguments.push_back(f->getArg(i));
    for(auto *target:s.values.targets) {
      auto *block=BasicBlock::Create(c,"target",f);choose->addCase(builder.getInt64(identity(target)),block);
      builder.SetInsertPoint(block);auto *call=builder.CreateCall(target,arguments);
      call->setCallingConv(s.call->getCallingConv());call->setAttributes(s.call->getAttributes());
      if(source->getReturnType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(call);
    }
    builder.SetInsertPoint(invalid);builder.CreateUnreachable();debug.finalize();return f;
  }
  PreservedAnalyses run(Module &m,ModuleAnalysisManager &) {
    if(ebpfos::scope::usesCallx(m)) {
      if(const char *path=std::getenv("EBPFOS_FIELD_BINDINGS_OUT")) {
        std::error_code error;raw_fd_ostream output(path,error);
        if(error)report_fatal_error("cannot write callx field report");
        output<<json::Value(json::Object{{"mode","callx"},{"target_enumeration",false}})<<'\n';
      }
      return PreservedAnalyses::all();
    }
    const char *path=std::getenv("EBPFOS_STATIC_CALL_BTF");if(!path)report_fatal_error("indirect lowering needs source BTF");
    if(m.getDataLayout().getPointerSizeInBits()!=64)report_fatal_error("entry identities need 64-bit source pointer slots");
    if(m.getNamedMetadata("ebpfos.field.bindings"))report_fatal_error("indirect fields already lowered");
    CallbackSpecialize specialization;specialization.run(m,path);
    Analysis a(m,path,false);IndirectAnalysis analysis(a);analysis.discover();
    sourceAnalysis=&analysis;
    // Freeze source residences before rewriting initializers and stores.
    // Field validation revisits readers while solving a shared encoding.
    readFields.clear();
    for(auto &f:m)for(auto &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i))
      readFields.emplace(load,analysis.readResidences(load->getPointerOperand(),load));
    std::map<Field,json::Array> producerSites;
    if(std::getenv("EBPFOS_FIELD_BINDINGS_OUT"))
      for(auto &[field,info]:analysis.fields)producerSites.emplace(field,analysis.producerSites(info));
    std::map<Field,std::set<Function *>> readers,dispatchers;
    for(auto &[copy,pairs]:analysis.transfers)for(auto [output,input]:pairs)
      readers[input].insert(copy->getFunction());
    for(auto &f:m)for(auto &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i)) {
      for(auto field:readFields.at(load))readers[field].insert(&f);
    }
    // A folded immutable field still owns a code dependency. Publishing its
    // initializer owner must republish the specialized reader with it.
    for(auto &f:m)if(auto *objects=f.getMetadata("ebpfos.specialization.objects"))
      for(auto &object:objects->operands())if(auto *value=dyn_cast<ValueAsMetadata>(object))
        if(auto *global=dyn_cast<GlobalVariable>(value->getValue()))
          for(auto &[field,info]:analysis.fields)for(auto &source:info.sources)
            if(source.global==global)readers[field].insert(&f);
    std::map<CallBase *,IndirectAnalysis::Site *> calls;
    for(auto &s:analysis.sites)calls[s.call]=&s;
    std::set<Field> selected;
    for(auto &s:analysis.sites)if(s.closed)for(auto field:s.fields)
      if(analysis.fields[field].unknown.empty())selected.insert(field);
    // Source fields feeding a selected field need the same representation,
    // including fields that are copied but never called themselves.
    bool added=true;
    while(added) {
      added=false;std::set<Field> dependencies;
      for(auto field:selected)for(auto input:analysis.fields[field].dependencies)
        if(analysis.fields[input].unknown.empty())dependencies.insert(input);
      for(auto input:dependencies)added|=selected.insert(input).second;
    }
    if(analysis.opaqueReads)selected.clear();
    for(auto &s:analysis.sites)if(s.closed && s.fields.empty()) {
      std::set<Value *> path;argumentSources(s.call->getCalledOperand(),a,s.prototype,path);
    }
    for(auto field:selected)for(auto &source:analysis.fields[field].sources) {
      if(source.value) {
        std::set<Value *> path;argumentSources(source.value,a,analysis.fields[field].prototype,path);
      }
    }
    for(auto &[g,table]:a.callbackTables)if(table.values.unknown.empty())for(auto *store:table.stores) {
      std::set<Value *> path;argumentSources(store->getValueOperand(),a,table.prototype,path);
    }
    // A byte/erased reader could observe the old code-address representation.
    // Nominally attributed non-code fields are separate source storage; all
    // other reads and memory-effecting assembly keep field encoding open.
    for(auto &f:m)for(auto &i:instructions(f)) {
      if(auto *call=dyn_cast<CallBase>(&i)) {
        auto memory=analysis.callEffects(call);
        if(IndirectAnalysis::opaqueCall(call) && !analysis.transfers.count(dyn_cast<MemTransferInst>(call)) &&
           !analysis.clears.count(dyn_cast<MemSetInst>(call)) &&
           (memory.reads || memory.writes))selected.clear();
      }
      if(auto *load=dyn_cast<LoadInst>(&i))if(readFields.at(load).empty()) {
        if(a.callbackTable(load->getPointerOperand()))continue;
        if(analysis.privateDataAccess(load->getPointerOperand(),load->getType())) {
          ++analysis.privateDataReads;continue;
        }
        if(analysis.nonCodeAccess(load->getPointerOperand(),load->getType(),load)) {
          ++analysis.nonCodeReads;++analysis.dataEffectOwners[&f][1];
        }
        else selected.clear();
      }
    }
    // Rewrite a field representation only when every source reader is handled.
    // Returning, passing, integer-observing or merging a raw code address stays
    // unresolved; a partial rewrite would silently change source behavior.
    bool changed=true;
    while(changed) {
    encodedFields=selected;
    size_t oldFields=selected.size(),oldArguments=encodedArguments.size(),oldTables=encodedTables.size();
    for(auto it=encodedTables.begin();it!=encodedTables.end();) {
      auto *g=*it;bool okay=g->hasLocalLinkage();
      std::set<Value *> pending{g},seen;
      while(!pending.empty()) {
        auto *address=*pending.begin();pending.erase(pending.begin());if(!seen.insert(address).second)continue;
        for(auto *user:address->users()) {
          if(auto *gep=dyn_cast<GEPOperator>(user)) {
            if(a.callbackTable(gep)!=g)okay=false;else pending.insert(gep);
          } else if(auto *load=dyn_cast<LoadInst>(user)) {
            okay &= a.callbackTable(load->getPointerOperand())==g && load->getType()->isPointerTy() &&
              load->getType()->getPointerAddressSpace()==0;
            std::set<Value *> values;okay &= storageValueUsers(load,a,calls,values);
          } else if(auto *store=dyn_cast<StoreInst>(user)) {
            okay &= store->getPointerOperand()==address && a.callbackTable(address)==g &&
              scalarFlow(store->getValueOperand());
          } else okay=false;
        }
      }
      if(okay)++it;else it=encodedTables.erase(it);
    }
    for(auto it=selected.begin();it!=selected.end();) {
      auto field=*it;auto &r=analysis.fields[field];bool okay=true;
      // A bulk copy keeps its bytes and ordering. Every copied code slot
      // must have the same representation at both ends, including destinations
      // with raw pointer observers which cannot be encoded.
      for(auto &[copy,pairs]:analysis.transfers)for(auto [output,input]:pairs)
        if(output==field || input==field)okay &= selected.count(output) && selected.count(input);
      for(auto &source:r.sources) {
        if(source.copied.first)okay &= selected.count(source.copied);
        // Both raw NULL and an encoded NULL identity have all-zero bytes.
        // Keep the memset intact; other slots need not share a representation.
        else if(auto *clear=dyn_cast_or_null<MemSetInst>(source.instruction))okay &= analysis.clears.count(clear);
        else if(source.instruction)okay &= isa<StoreInst>(source.instruction) && scalarFlow(source.value);
        else okay &= source.global && source.global->hasInitializer() && isa<Constant>(source.value) &&
          (function(source.value) || isa<ConstantPointerNull>(source.value));
      }
      for(auto &f:m)for(auto &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i)) {
        const auto &alternatives=readFields.at(load);
        if(alternatives.count(field)) {
          // Every address alternative observes the same identity encoding.
          // Losing one field's readers/producers invalidates the merged load
          // on the next fixed-point iteration, rather than rewriting half.
          okay &= llvm::all_of(alternatives,[&](Field input){return selected.count(input);});
          std::set<Value *> values;
          okay &= storageValueUsers(load,a,calls,values);
        }
      }
      for(auto &s:analysis.sites)if(s.fields.count(field))
        okay &= isa<CallInst>(s.call) && !s.call->hasOperandBundles() && !cast<CallInst>(s.call)->isMustTailCall() &&
          !s.call->getFunctionType()->isVarArg() && scalarABI(*s.call) && s.call->arg_size()<=5;
      if(okay)++it;else it=selected.erase(it);
    }
    for(auto it=encodedArguments.begin();it!=encodedArguments.end();) {
      auto *arg=*it;bool okay=arg->getType()->isPointerTy() && arg->getType()->getPointerAddressSpace()==0 &&
        representationABI(arg->getParent()->getAttributes().getParamAttrs(arg->getArgNo()));
      for(auto *call:a.callers[arg->getParent()])okay &= isa<CallInst>(call) && !call->hasOperandBundles() &&
        !cast<CallInst>(call)->isMustTailCall() && scalarFlow(call->getArgOperand(arg->getArgNo())) &&
        representationABI(call->getAttributes().getParamAttrs(arg->getArgNo()));
      for(auto *user:arg->users()) {
        if(auto *call=dyn_cast<CallBase>(user)) {
          if(call->getCalledOperand()==arg)okay &= calls.count(call) && calls[call]->closed &&
            isa<CallInst>(call) && !call->hasOperandBundles() && !cast<CallInst>(call)->isMustTailCall() &&
            !call->getFunctionType()->isVarArg() && scalarABI(*call) &&
            (calls[call]->values.targets.size()==1 || call->arg_size()<=5);
          for(unsigned index=0;index<call->arg_size();++index)if(call->getArgOperand(index)==arg) {
            auto *callee=function(call->getCalledOperand());
            okay &= callee && index<callee->arg_size() && encodedArguments.count(callee->getArg(index));
          }
        } else if(auto *compare=dyn_cast<ICmpInst>(user)) {
          auto *other=compare->getOperand(compare->getOperand(0)==arg ? 1 : 0);
          okay &= compare->isEquality() && (isa<ConstantPointerNull>(other) || function(other));
        } else if(auto *store=dyn_cast<StoreInst>(user))
          okay &= store->getValueOperand()==arg &&
            (selected.count(analysis.residence(store->getPointerOperand(),store)) ||
             encodedTables.count(a.callbackTable(store->getPointerOperand())));
        else okay=false;
      }
      if(okay)++it;else it=encodedArguments.erase(it);
    }
    changed=oldFields!=selected.size() || oldArguments!=encodedArguments.size() || oldTables!=encodedTables.size();
    }
    std::set<Value *> storageValues;
    for(auto &f:m)for(auto &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i))
      if(encodedLoad(load)) {
        bool okay=storageValueUsers(load,a,calls,storageValues);
        if(!okay)report_fatal_error("callback storage representation changed after solving users");
      }
    for(auto *g:encodedTables) {
      g->setInitializer(encodedTable(g->getInitializer()));
      for(auto *store:a.callbackTables.at(g).stores) {
        DenseMap<Value *,Value *> cache;IRBuilder<> builder(store);
        auto *value=encode(store->getValueOperand(),store,cache);
        store->setOperand(0,builder.CreateIntToPtr(value,store->getValueOperand()->getType()));
      }
    }
    // Every actual callback producer and the private reader use the same
    // representation; passing/returning it through an unsupported path blocks
    // the whole parameter channel instead of partially rewriting it.
    for(auto *arg:encodedArguments) {
      for(auto *call:a.callers[arg->getParent()]) {
        DenseMap<Value *,Value *> cache;IRBuilder<> builder(call);
        auto *value=encode(call->getArgOperand(arg->getArgNo()),call,cache);
        call->setArgOperand(arg->getArgNo(),builder.CreateIntToPtr(value,arg->getType()));
      }
      for(auto *user:arg->users())if(auto *compare=dyn_cast<ICmpInst>(user))for(unsigned index=0;index<2;++index)
        if(function(compare->getOperand(index)))compare->setOperand(index,encoded(cast<Constant>(compare->getOperand(index))));
    }
    for(auto field:selected) {
      auto &r=analysis.fields[field];
      for(auto &source:r.sources) {
        if(auto *store=dyn_cast_or_null<StoreInst>(source.instruction)) {
          DenseMap<Value *,Value *> cache;IRBuilder<> builder(store);
          auto *value=encode(source.value,store,cache);
          store->setOperand(0,source.value->getType()->isPointerTy() ?
            builder.CreateIntToPtr(value,source.value->getType()) : value);
        } else if(source.global) {
          auto *g=source.global;g->setInitializer(replaceLeaf(g->getInitializer(),g->getValueType(),source.offset,
            encoded(cast<Constant>(source.value)),m.getDataLayout()));
        }
      }
    }
    unsigned lowered=0,blocked=0,ordinal=0;json::Array unresolved;
    for(auto &s:analysis.sites) {
      auto *old=dyn_cast<CallInst>(s.call);bool field=fieldsEncoded(s.fields);
      if(!s.closed || !old || old->hasOperandBundles() || old->isMustTailCall() || s.call->getFunctionType()->isVarArg() || !scalarABI(*s.call) ||
         (s.values.targets.size()>1 && ((!field && !scalarFlow(s.call->getCalledOperand())) || s.call->arg_size()>5))) {
        // Keep the source reason on the call through extraction and ABI
        // lowering, so final code generation diagnoses the unresolved set
        // rather than emitting callx for the stock verifier to reject.
        std::set<std::string> reasons=s.unknown;
        if(s.closed)reasons.insert("unsupported_dispatch_abi_or_representation");
        SmallVector<Metadata *> description;
        for(auto field:s.fields)description.push_back(MDString::get(m.getContext(),analysis.name(field)));
        for(auto &reason:reasons)description.push_back(MDString::get(m.getContext(),reason));
        s.call->setMetadata("ebpfos.unresolved.call",MDNode::get(m.getContext(),description));
        auto row=a.site(s.call);row["unknown"]=strings(reasons);
        std::set<std::string> fields,targets;
        for(auto field:s.fields)fields.insert(analysis.name(field));
        for(auto *target:s.values.targets)targets.insert(target->getName().str());
        row["fields"]=strings(fields);row["targets"]=strings(targets);
        unresolved.push_back(std::move(row));
        ++blocked;continue;
      }
      std::string name="value-flow";
      if(field) {
        name.clear();for(auto input:s.fields){if(!name.empty())name+=" | ";name+=analysis.name(input);}
      }
      auto *md=description(a,s.prototype,name,s.values.targets,true);
      // A singleton needs no selector or rewritten storage representation.
      // Keep producing loads/calls (including atomic/volatile effects) intact.
      // Discovery has already checked the complete set and both prototypes.
      if(s.values.targets.size()==1) {old->setCalledFunction(*s.values.targets.begin());old->setMetadata("ebpfos.binding",md);}
      else {
        IRBuilder<> builder(old);Value *selector=nullptr;
        if(field)selector=builder.CreatePtrToInt(old->getCalledOperand(),builder.getInt64Ty(),"entry.identity");
        else {DenseMap<Value *,Value *> cache;selector=encode(old->getCalledOperand(),old,cache);}
        auto *entry=dispatch(a,s,ordinal++);
        bool inlineDispatch=old->arg_size()==5;
        auto *owner=old->getFunction();
        if(field)for(auto input:s.fields)dispatchers[input].insert(inlineDispatch ? owner : entry);
        SmallVector<Value *> arguments{selector};
        for(auto &arg:old->args())arguments.push_back(arg);
        auto *call=builder.CreateCall(entry,arguments);call->setDebugLoc(old->getDebugLoc());
        SmallVector<AttributeSet> attributes{AttributeSet()};
        for(unsigned i=0;i<old->arg_size();++i)attributes.push_back(old->getAttributes().getParamAttrs(i));
        call->setAttributes(AttributeList::get(m.getContext(),old->getAttributes().getFnAttrs(),
          old->getAttributes().getRetAttrs(),attributes));
        call->setMetadata("ebpfos.binding",md);old->replaceAllUsesWith(call);old->eraseFromParent();
        if(inlineDispatch) {
          // The selector would be a sixth formal. Inline only the generated
          // switch; real targets keep their original five-argument ABI and
          // independent bodies. All source arguments were already evaluated.
          for(auto &instruction:instructions(entry))if(auto *invoke=dyn_cast<CallBase>(&instruction))
            if(!invoke->isInlineAsm() && function(invoke->getCalledOperand()))
              invoke->setMetadata("ebpfos.binding",md);
          InlineFunctionInfo information;
          if(!InlineFunction(*call,information).isSuccess())
            report_fatal_error("cannot inline closed five-argument callback dispatch");
          if(!entry->use_empty())report_fatal_error("inline callback dispatcher retains a code use");
          entry->eraseFromParent();
        }
      }
      ++lowered;
    }
    // Loads/stores already carry identities. Preserve pointer-valued SSA and
    // its control flow, including loop-carried PHIs, but translate constant
    // function inputs and equality operands of that same representation.
    for(auto *value:storageValues) {
      if(isa<PHINode>(value) || isa<SelectInst>(value) || isa<FreezeInst>(value))
        for(auto &input:cast<Instruction>(value)->operands())if(function(input))
          input.set(encoded(cast<Constant>(input.get())));
      for(auto *user:value->users())if(auto *compare=dyn_cast<ICmpInst>(user))for(unsigned index=0;index<2;++index)
        if(function(compare->getOperand(index)))compare->setOperand(index,encoded(cast<Constant>(compare->getOperand(index))));
    }
    // Typed compiler registry: a field publication depends on its target code,
    // every source store writer and the components owning initializer objects.
    auto &c=m.getContext();auto *metadata=m.getOrInsertNamedMetadata("ebpfos.field.bindings");
    Type *ptr=PointerType::getUnqual(c),*i32=Type::getInt32Ty(c),*i64=Type::getInt64Ty(c);
    auto integer=[&](unsigned n){return ConstantInt::get(i32,n);};
    auto *sourceType=StructType::get(c,{i32,i32});
    auto *referenceType=StructType::get(c,{i64,i32});
    std::set<Function *> referencedFunctions;
    auto reference=[&](Function *owner)->Constant * {
      referencedFunctions.insert(owner);
      return ConstantStruct::get(referenceType,{ConstantInt::get(i64,identity(owner)),integer(a.prototype(owner))});
    };
    auto *rowType=StructType::create(c,{i32,i32,i32,i32,ptr,i32,ptr,i32,ptr,i32,ptr,i32,ptr,i32,ptr,i32},"ebpfos.field.binding.entry.v3");
    SmallVector<Constant *> rows;
    json::Array publication;
    auto array=[&](ArrayRef<Constant *> values,Type *type,StringRef name)->GlobalVariable * {
      auto *storage=ArrayType::get(type,values.size());auto *g=new GlobalVariable(m,storage,true,GlobalValue::InternalLinkage,
        ConstantArray::get(storage,values),name);g->setSection(".ebpfos.field.binding.members");return g;
    };
    for(auto &[field,r]:analysis.fields) {
      SmallVector<Constant *> targets,writers,owners,readerValues,dispatcherValues,sourceValues;
      SmallVector<Metadata *> writerMetadata,ownerMetadata,readerMetadata,dispatcherMetadata,sourceMetadata;
      json::Array sourceFields;
      std::set<std::string> targetNames,writerNames,ownerNames,readerNames,dispatcherNames;
      std::set<GlobalVariable *> globals;
      // Publication resolves a target descriptor to its verified export.
      // The descriptor is not a source stored callable value. Actual calls
      // and target metadata retain their Function operands and ABI checks.
      for(auto *f:r.targets){targets.push_back(reference(f));targetNames.insert(f->getName().str());}
      for(auto *f:r.writers){writers.push_back(reference(f));writerMetadata.push_back(ValueAsMetadata::get(f));writerNames.insert(f->getName().str());}
      for(auto &source:r.sources)if(source.global)globals.insert(source.global);
      for(auto *g:globals){owners.push_back(g);ownerMetadata.push_back(ValueAsMetadata::get(g));ownerNames.insert(g->getName().str());}
      for(auto *f:readers[field]){readerValues.push_back(reference(f));readerMetadata.push_back(ValueAsMetadata::get(f));readerNames.insert(f->getName().str());}
      // Generated function addresses depend on allocator history, including
      // report construction. Keep publication and cache inputs deterministic.
      SmallVector<Function *> orderedDispatchers(dispatchers[field].begin(),dispatchers[field].end());
      llvm::sort(orderedDispatchers,[](Function *left,Function *right){return left->getName()<right->getName();});
      for(auto *f:orderedDispatchers){dispatcherValues.push_back(reference(f));dispatcherMetadata.push_back(ValueAsMetadata::get(f));dispatcherNames.insert(f->getName().str());}
      for(auto input:r.dependencies) {
        sourceValues.push_back(ConstantStruct::get(sourceType,{integer(input.first),integer(input.second)}));
        sourceMetadata.push_back(MDNode::get(c,{ConstantAsMetadata::get(integer(input.first)),ConstantAsMetadata::get(integer(input.second))}));
        sourceFields.push_back(json::Object{{"record",input.first},{"member",input.second},{"field",analysis.name(input)}});
      }
      auto *md=description(a,r.prototype,analysis.name(field),r.targets,r.unknown.empty());
      metadata->addOperand(MDNode::get(c,{md,MDNode::get(c,writerMetadata),MDNode::get(c,ownerMetadata),
        MDNode::get(c,readerMetadata),MDNode::get(c,dispatcherMetadata),MDNode::get(c,sourceMetadata)}));
      rows.push_back(ConstantStruct::get(rowType,{integer(field.first),integer(field.second),integer(r.prototype),
        integer((r.unknown.empty()?1:0)|(selected.count(field)?2:0)),array(targets,referenceType,"__ebpfos_field_targets"),integer(targets.size()),
        array(writers,referenceType,"__ebpfos_field_writers"),integer(writers.size()),array(owners,ptr,"__ebpfos_field_owners"),integer(owners.size()),
        array(readerValues,referenceType,"__ebpfos_field_readers"),integer(readerValues.size()),
        array(dispatcherValues,referenceType,"__ebpfos_field_dispatchers"),integer(dispatcherValues.size()),
        array(sourceValues,sourceType,"__ebpfos_field_sources"),integer(sourceValues.size())}));
      publication.push_back(json::Object{{"record",field.first},{"member",field.second},{"field",analysis.name(field)},
        {"prototype",r.prototype},{"closed",r.unknown.empty()},{"encoded",bool(selected.count(field))},
        {"unknown",strings(r.unknown)},{"nullable",r.nullable},
        {"targets",strings(targetNames)},{"writers",strings(writerNames)},{"initializer_objects",strings(ownerNames)},
        {"readers",strings(readerNames)},{"dispatchers",strings(dispatcherNames)},{"source_fields",std::move(sourceFields)},
        {"producer_sites",std::move(producerSites[field])}});
    }
    auto *tableType=ArrayType::get(rowType,rows.size());auto *table=new GlobalVariable(m,tableType,true,GlobalValue::ExternalLinkage,
      ConstantArray::get(tableType,rows),"__ebpfos_field_binding_table");table->setSection(".ebpfos.bindings.fields");appendToCompilerUsed(m,{table});
    json::Array parameters;auto *parameterMetadata=m.getOrInsertNamedMetadata("ebpfos.parameter.bindings");
    json::Array globalPublication;SmallVector<Constant *> globalRows;
    auto *globalMetadata=m.getOrInsertNamedMetadata("ebpfos.global.bindings");
    auto *globalRowType=StructType::create(c,{ptr,i32,i32,i32,ptr,i32,ptr,i32,ptr,i32},"ebpfos.global.binding.entry.v3");
    for(auto &[g,source]:a.callbackTables) {
      std::set<Function *> readerFunctions;
      for(auto &f:m)for(auto &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i))
        if(a.callbackTable(load->getPointerOperand())==g)readerFunctions.insert(&f);
      if(readerFunctions.empty())continue;
      SmallVector<Constant *> targets,readerValues,writerValues;SmallVector<Metadata *> readerMetadata,writerMetadata;
      std::set<std::string> targetNames,readerNames,writerNames;std::set<Function *> writerFunctions;
      for(auto *f:source.values.targets) {
        targets.push_back(reference(f));
        targetNames.insert(f->getName().str());
      }
      for(auto *f:readerFunctions) {
        readerValues.push_back(reference(f));readerMetadata.push_back(ValueAsMetadata::get(f));readerNames.insert(f->getName().str());
      }
      for(auto *writer:source.writers)writerFunctions.insert(writer->getFunction());
      for(auto *f:writerFunctions) {
        writerValues.push_back(reference(f));writerMetadata.push_back(ValueAsMetadata::get(f));writerNames.insert(f->getName().str());
      }
      bool closed=source.values.unknown.empty() && !source.values.targets.empty();
      auto *md=description(a,source.prototype,g->getName(),source.values.targets,closed);
      globalMetadata->addOperand(MDNode::get(c,{md,ValueAsMetadata::get(g),MDNode::get(c,readerMetadata),MDNode::get(c,writerMetadata)}));
      globalRows.push_back(ConstantStruct::get(globalRowType,{g,integer(source.variable),integer(source.prototype),
        integer((closed?1:0)|(encodedTables.count(g)?2:0)),array(targets,referenceType,"__ebpfos_global_targets"),integer(targets.size()),
        array(readerValues,referenceType,"__ebpfos_global_readers"),integer(readerValues.size()),
        array(writerValues,referenceType,"__ebpfos_global_writers"),integer(writerValues.size())}));
      globalPublication.push_back(json::Object{{"object",g->getName()},{"btf_variable",source.variable},
        {"prototype",source.prototype},{"closed",closed},{"encoded",bool(encodedTables.count(g))},
        {"targets",strings(targetNames)},{"readers",strings(readerNames)},{"writers",strings(writerNames)},
        {"readonly",source.readonly},{"unknown",strings(source.values.unknown)}});
    }
    auto *globalTableType=ArrayType::get(globalRowType,globalRows.size());
    auto *globalTable=new GlobalVariable(m,globalTableType,true,GlobalValue::InternalLinkage,
      ConstantArray::get(globalTableType,globalRows),"__ebpfos_global_binding_table");
    globalTable->setSection(".ebpfos.bindings.globals");appendToCompilerUsed(m,{globalTable});
    auto *parameterType=StructType::create(c,{referenceType,i32,i32,ptr,i32,ptr,i32},"ebpfos.parameter.binding.entry.v3");
    SmallVector<Constant *> parameterRows;
    for(auto *arg:encodedArguments) {
      SmallVector<Constant *> targets,producers;SmallVector<Metadata *> producerMetadata;
      std::set<std::string> targetNames,producerNames;std::set<Function *> producerFunctions;
      for(auto *f:a.flow(arg).targets){targets.push_back(reference(f));targetNames.insert(f->getName().str());}
      for(auto *call:a.callers[arg->getParent()])producerFunctions.insert(call->getFunction());
      for(auto *f:producerFunctions){producers.push_back(reference(f));producerMetadata.push_back(ValueAsMetadata::get(f));producerNames.insert(f->getName().str());}
      auto name=arg->getParent()->getName().str()+":argument:"+std::to_string(arg->getArgNo());
      auto *md=description(a,argumentPrototypes[arg],name,a.flow(arg).targets,true);
      parameterMetadata->addOperand(MDNode::get(c,{md,ValueAsMetadata::get(arg->getParent()),
        ConstantAsMetadata::get(integer(arg->getArgNo())),MDNode::get(c,producerMetadata)}));
      parameterRows.push_back(ConstantStruct::get(parameterType,{reference(arg->getParent()),integer(arg->getArgNo()),integer(argumentPrototypes[arg]),
        array(targets,referenceType,"__ebpfos_parameter_targets"),integer(targets.size()),
        array(producers,referenceType,"__ebpfos_parameter_producers"),integer(producers.size())}));
      parameters.push_back(json::Object{{"function",arg->getParent()->getName()},{"argument",arg->getArgNo()},
        {"prototype",argumentPrototypes[arg]},{"targets",strings(targetNames)},{"producers",strings(producerNames)}});
    }
    auto *parametersType=ArrayType::get(parameterType,parameterRows.size());
    auto *parameterTable=new GlobalVariable(m,parametersType,true,GlobalValue::ExternalLinkage,
      ConstantArray::get(parametersType,parameterRows),"__ebpfos_parameter_binding_table");
    parameterTable->setSection(".ebpfos.bindings.parameters");appendToCompilerUsed(m,{parameterTable});
    auto *references=m.getOrInsertNamedMetadata("ebpfos.source.function.references");
    SmallVector<Function *> orderedReferences(referencedFunctions.begin(),referencedFunctions.end());
    llvm::sort(orderedReferences,[](Function *left,Function *right){return left->getName()<right->getName();});
    auto *referenceRow=StructType::create(c,{i64,i32,ptr},"ebpfos.source.function.reference");
    SmallVector<Constant *> referenceRows;
    json::Array referenceReport;
    for(auto *owner:orderedReferences) {
      references->addOperand(MDNode::get(c,{
        ConstantAsMetadata::get(ConstantInt::get(i64,identity(owner))),
        ConstantAsMetadata::get(integer(a.prototype(owner))),ValueAsMetadata::get(owner)}));
      auto *name=ConstantDataArray::getString(c,owner->getName(),true);
      auto *storage=new GlobalVariable(m,name->getType(),true,GlobalValue::PrivateLinkage,name,
        "__ebpfos_source_function_name");
      storage->setUnnamedAddr(GlobalValue::UnnamedAddr::Global);
      storage->setSection(".ebpfos.bindings.function_names");
      referenceRows.push_back(ConstantStruct::get(referenceRow,{
        ConstantInt::get(i64,identity(owner)),integer(a.prototype(owner)),storage}));
      referenceReport.push_back(json::Object{{"identity",identity(owner)},
        {"source_prototype",a.prototype(owner)},{"function",owner->getName()}});
    }
    auto *referenceTableType=ArrayType::get(referenceRow,referenceRows.size());
    auto *referenceTable=new GlobalVariable(m,referenceTableType,true,GlobalValue::ExternalLinkage,
      ConstantArray::get(referenceTableType,referenceRows),"__ebpfos_source_function_references");
    referenceTable->setSection(".ebpfos.bindings.function_refs");appendToCompilerUsed(m,{referenceTable});
    if(const char *report=std::getenv("EBPFOS_FIELD_BINDINGS_OUT")) {
      std::map<std::string,unsigned> reasons;
      for(auto &row:analysis.unattributedWrites)
        if(auto reason=row.getAsObject()->getString("reason"))++reasons[reason->str()];
      json::Object counts;for(auto &[reason,count]:reasons)counts[reason]=count;
      json::Array assemblyOwners;
      for(auto &[function,count]:analysis.assemblyEffectOwners)
        assemblyOwners.push_back(json::Object{{"function",function->getName()},
          {"no_memory",count[0]},{"read_only",count[1]},{"writes",count[2]}});
      json::Array dataOwners;
      for(auto &[function,count]:analysis.dataEffectOwners)
        dataOwners.push_back(json::Object{{"function",function->getName()},
          {"stores",count[0]},{"reads",count[1]},{"intrinsic_writes",count[2]}});
      json::Array assemblyDataOwners;
      for(auto &[function,count]:analysis.assemblyDataOwners)
        assemblyDataOwners.push_back(json::Object{{"function",function->getName()},
          {"reads",count[0]},{"writes",count[1]}});
      json::Array clearOwners;
      for(auto &[clear,fields]:analysis.clears) {
        auto row=a.site(clear);json::Array written;
        for(auto field:fields)written.push_back(json::Object{{"record",field.first},{"member",field.second},
          {"field",analysis.name(field)}});
        row["fields"]=std::move(written);clearOwners.push_back(std::move(row));
      }
      json::Array registerOwners;std::array<unsigned,3> registerCounts{};
      for(auto &[function,count]:analysis.registerEffectOwners) {
        for(unsigned i=0;i<3;++i)registerCounts[i]+=count[i];
        registerOwners.push_back(json::Object{{"function",function->getName()},
          {"reads",count[0]},{"writes",count[1]},{"volatile_reads",count[2]}});
      }
      json::Array stackObjects;unsigned stackRejected=0;
      for(auto &[local,type]:a.localStorage) {
        if(!type){++stackRejected;continue;}
        auto row=a.site(local);row["object"]=a.operand(local);row["type"]=type;
        row["bytes"]=btf__resolve_size(a.btf.data,type);
        row["contains_callbacks"]=analysis.containsCodeStorage(type);
        stackObjects.push_back(std::move(row));
      }
      json::Array erasedCodeFields;
      for(auto field:analysis.erasedCodeFields)
        erasedCodeFields.push_back(json::Object{{"record",field.first},{"member",field.second},
          {"field",analysis.name(field)}});
      json::Array erasedCodeObjects;
      for(auto *object:analysis.erasedCodeObjects)
        erasedCodeObjects.push_back(json::Object{{"object",a.operand(object)},
          {"type",a.objectType(object)}});
      json::Object writeEffects{{"private_data_writes",analysis.privateDataWrites},
        {"private_data_reads",analysis.privateDataReads},
        {"non_code_writes",analysis.nonCodeWrites},{"non_code_reads",analysis.nonCodeReads},
        {"varargs_data_writes",analysis.varargsDataWrites},{"varargs_no_memory",analysis.varargsNoMemory},
        {"data_intrinsic_writes",analysis.dataIntrinsicWrites},
        {"callback_memory_transfers",analysis.transfers.size()},
        {"callback_memory_clears",analysis.clears.size()},
        {"callback_memory_clear_sites",std::move(clearOwners)},
        {"register_state_reads",registerCounts[0]},
        {"register_state_writes",registerCounts[1]},
        {"register_state_volatile_reads",registerCounts[2]},
        {"register_state_owners",std::move(registerOwners)},
        {"source_stack_objects",std::move(stackObjects)},
        {"source_stack_rejected",stackRejected},
        {"erased_callable_fields",std::move(erasedCodeFields)},
        {"erased_callable_objects",std::move(erasedCodeObjects)},
        {"source_data_owners",std::move(dataOwners)},
        {"mc_assembly_no_memory",analysis.assemblyNoMemory},
        {"mc_assembly_read_only",analysis.assemblyReadOnly},
        {"mc_assembly_writes",analysis.assemblyWrites},
        {"mc_assembly_owners",std::move(assemblyOwners)},
        {"mc_assembly_data_owners",std::move(assemblyDataOwners)},
        {"assembly_body_calls",analysis.assemblyBodyCallRows()},
        {"scoped_unknown_writes",std::move(analysis.scopedWrites)},
        {"global_callback_writes",std::move(analysis.globalWrites)},
        {"cpu_source_data_writes",analysis.cpuDataWrites},
        {"unattributed_writes",analysis.unattributedWrites.size()},
        {"unattributed_by_reason",std::move(counts)},
        {"unattributed_write_sites",std::move(analysis.unattributedWrites)}};
      std::error_code error;raw_fd_ostream out(report,error);
      if(error)report_fatal_error("cannot write field publication report");
      out<<formatv("{0:2}\n",json::Value(json::Object{{"schema",1},{"dependency_schema",2},{"target_schema",2},{"source_function_references",std::move(referenceReport)},{"specializations",std::move(specialization.records)},
        {"specialized_calls",specialization.rewritten},{"specialized_call_sites",std::move(specialization.sites)},
        {"constant_record_calls",specialization.recordRewritten},{"constant_record_specializations",specialization.recordClones},
        {"local_record_helpers_inlined",specialization.localRecordInlined},
        {"private_callback_helpers_inlined",specialization.privateCallbackInlined},
        {"absent_callback_helpers_inlined",specialization.absentCallbackInlined},
        {"literal_selector_helpers_inlined",specialization.literalHelpersInlined},
        {"literal_callback_cases_removed",specialization.literalCasesRemoved},
        {"finite_callback_calls",specialization.finiteRewritten},{"finite_callback_specializations",specialization.finiteClones},
        {"callback_refusals",specialization.refusalReport()},{"unresolved_calls",std::move(unresolved)},
        {"write_effects",std::move(writeEffects)},
        {"fields",std::move(publication)},
        {"parameters",std::move(parameters)},{"globals",std::move(globalPublication)}}));
    }
    errs()<<"indirect_calls_lowered="<<lowered<<" unresolved_or_unsupported="<<blocked<<" encoded_fields="<<selected.size()
      <<" field_binding_entries="<<rows.size()<<" encoded_parameters="<<encodedArguments.size()
      <<" encoded_tables="<<encodedTables.size()<<" callback_specializations="<<specialization.clones.size()
      <<" specialized_calls="<<specialization.rewritten<<"\n";
    return PreservedAnalyses::none();
  }
};
