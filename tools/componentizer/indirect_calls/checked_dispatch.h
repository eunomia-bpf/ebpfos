// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_debug_types.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Intrinsics.h"
#include "llvm/Support/JSON.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "checked_dispatch_abi.h"
#include "reference_operands.h"
#include <memory>
#include "../plan/asm_terminal_trap.h"
#include "../plan/koperation_binding.h"

namespace ebpfos {
// One native entry per source prototype, not per possible target. The entry
// keeps pointer arguments in typed registers for the ordinary kfunc checker.
// Its internal guard is deliberately not a BPF-callable scalar dispatcher.
struct CheckedDispatch {
  Module &native;
  ImageTypes &source;
  bool checkedStatus;
  bool destructive;
  unsigned nullMask;
  std::map<unsigned,std::unique_ptr<CheckedDispatch>> projections;
  DIBuilder debug;
  DIFile *file;
  DebugTypes types;
  std::map<unsigned,Function *> entries;
  std::map<unsigned,FunctionType *> physicalTypes;
  std::map<std::string,Function *> references;
  std::map<std::string,unsigned> referencePrototypes;
  explicit CheckedDispatch(Module &native,ImageTypes &source,bool checkedStatus=false,unsigned nullMask=0,bool destructive=false):native(native),source(source),checkedStatus(checkedStatus),destructive(destructive),nullMask(nullMask),
      debug(native),file(debug.createFile("checked_dispatch","compiler")),
      types(source,debug,file,true) {
    debug.createCompileUnit(dwarf::DW_LANG_C,file,"eBPFOS checked dispatch",true,"",0);
    if(!native.getModuleFlag("Debug Info Version"))
      native.addModuleFlag(Module::Warning,"Debug Info Version",DEBUG_METADATA_VERSION);
  }
  ~CheckedDispatch() { debug.finalize(); }
  std::string registrationFlags(const Function &entry) const {
    if(entry.getReturnType()->isPointerTy())
      return destructive ? "KF_DESTRUCTIVE | KF_RET_NULL" : "KF_RET_NULL";
    return destructive ? "KF_DESTRUCTIVE" : "0";
  }
  // A PHI's value is evaluated on its incoming edge, not before the PHI.
  // These no-argument symbol getters have no source-visible effects; placing
  // one before the incoming terminator also works for a critical edge.
  static CallInst *replaceReference(Use &use,Function &getter) {
    auto *instruction=dyn_cast<Instruction>(use.getUser());
    if(!functionReferenceDataOperand(use) || !use->getType()->isPointerTy() || !getter.arg_empty() ||
       !getter.getReturnType()->isIntegerTy(64))return nullptr;
    Instruction *point=instruction;
    if(auto *phi=dyn_cast<PHINode>(instruction)) {
      point=phi->getIncomingBlock(use.getOperandNo())->getTerminator();
      if(!point || point->isEHPad())return nullptr;
      // Switches can have several edges from one predecessor. LLVM requires
      // the same SSA value on all of those PHI inputs. Reuse this symbol's
      // getter result on that predecessor, regardless of visitation order.
      for(unsigned i=0;i<phi->getNumIncomingValues();++i) {
        if(phi->getIncomingBlock(i)!=point->getParent())continue;
        auto *pointer=dyn_cast<IntToPtrInst>(phi->getIncomingValue(i));
        auto *call=pointer ? dyn_cast<CallInst>(pointer->getOperand(0)) : nullptr;
        if(call && call->getCalledFunction()==&getter && call->getParent()==point->getParent()) {
          use=pointer;return call;
        }
      }
    }
    if(!point || point->isEHPad())return nullptr;
    IRBuilder<> builder(point);auto *value=builder.CreateCall(&getter);
    value->setDebugLoc(instruction->getDebugLoc());
    use=builder.CreateIntToPtr(value,use->getType());return value;
  }
  // Requests carry the actual LLVM register ABI as well as the source BTF
  // prototype. BTF alone does not distinguish bool/i1 or optimized formals.
  SmallVector<Function *,16> allEntries() const {
    SmallVector<Function *,16> result;
    for(auto &[id,entry]:entries)result.push_back(entry);
    for(auto &[mask,child]:projections) {auto entries=child->allEntries();result.append(entries.begin(),entries.end());}
    return result;
  }
  json::Object requests() const {
    auto shape=[](FunctionType *type) {
      auto word=[](Type *t)->std::string {
        if(t->isVoidTy())return "void";
        if(t->isPointerTy() && !t->getPointerAddressSpace())return "ptr";
        if(t->isIntegerTy())return "i"+std::to_string(t->getIntegerBitWidth());
        report_fatal_error("unsupported checked export request ABI");
      };
      json::Array parameters;for(auto *p:type->params())parameters.push_back(word(p));
      return json::Object{{"result",word(type->getReturnType())},{"parameters",std::move(parameters)}};
    };
    json::Array calls,symbols;
    for(auto &[prototype,entry]:entries) {
      auto row=shape(physicalTypes.at(prototype));
      row["prototype"]=prototype;if(nullMask)row["null_mask"]=nullMask;calls.push_back(std::move(row));
    }
    for(auto &[mask,child]:projections) {
      auto request=child->requests();
      for(auto &row:*request.getArray("dispatch"))calls.push_back(std::move(row));
    }
    for(auto &[name,entry]:references) {
      auto row=shape(native.getFunction(name)->getFunctionType());
      row["prototype"]=referencePrototypes.at(name);row["symbol"]=name;
      symbols.push_back(std::move(row));
    }
    json::Object result{{"dispatch",std::move(calls)},{"references",std::move(symbols)},{"checked_status",checkedStatus}};
    if(destructive)result["destructive_dispatch"]=true;
    return result;
  }
  Function *reference(Function &symbol,unsigned prototype) {
    if(symbol.getCallingConv()!=CallingConv::C || !supported(symbol.getFunctionType(),prototype,false))return nullptr;
    types.supported=true;
    auto *signature=dyn_cast_or_null<DISubroutineType>(types.get(prototype));
    if(!types.supported || !signature)return nullptr;
    auto name=symbol.getName().str();
    if(auto old=references.find(name);old!=references.end())
      return referencePrototypes.at(name)==prototype ? old->second : nullptr;
    auto &c=native.getContext();auto *word=Type::getInt64Ty(c);
    auto *target=native.getFunction(name);
    if(native.getNamedValue(name) && (!target || target->getFunctionType()!=symbol.getFunctionType() ||
        target->getCallingConv()!=CallingConv::C))return nullptr;
    if(!target)target=Function::Create(symbol.getFunctionType(),GlobalValue::ExternalLinkage,name,native);
    if(native.getNamedValue("__ebpfos_function_ref_"+name))report_fatal_error("function reference entry symbol collision");
    auto *f=Function::Create(FunctionType::get(word,false),GlobalValue::ExternalLinkage,
      "__ebpfos_function_ref_"+name,native);
    auto *integer=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
    auto *scope=debug.createFunction(file,f->getName(),f->getName(),file,1,
      debug.createSubroutineType(debug.getOrCreateTypeArray({integer})),1,
      DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
    f->setSubprogram(scope);f->addFnAttr(Attribute::NoInline);
    IRBuilder<> b(BasicBlock::Create(c,"entry",f));
    b.SetCurrentDebugLocation(DILocation::get(c,1,0,scope));
    b.CreateRet(b.CreatePtrToInt(target,word));
    auto *metadata=native.getOrInsertNamedMetadata("ebpfos.checked.function.references");
    metadata->addOperand(MDNode::get(c,{ValueAsMetadata::get(f),ValueAsMetadata::get(target),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(c),prototype))}));
    appendToCompilerUsed(native,{f});references[name]=f;referencePrototypes[name]=prototype;return f;
  }
  static bool registerType(Type *type) {
    return (type->isIntegerTy() && type->getIntegerBitWidth()<=64) ||
      (type->isPointerTy() && !type->getPointerAddressSpace());
  }
  static Attribute::AttrKind extension(const ImageTypes &source,Type *type,unsigned id) {
    if(!type->isIntegerTy() || type->getIntegerBitWidth()>=32)return Attribute::None;
    auto *t=source.image.type(source.image.strip(id));
    bool sign=t && ((btf_is_int(t) && (btf_int_encoding(t)&BTF_INT_SIGNED)) ||
      ((btf_is_enum(t) || btf_is_enum64(t)) && btf_kflag(t)));
    return sign ? Attribute::SExt : Attribute::ZExt;
  }
  static bool nullProjectionSupported(ImageTypes &source,FunctionType *physical,unsigned prototype,unsigned mask) {
    if(!mask)return true;
    auto *p=source.image.type(prototype);
    if(!p || !btf_is_func_proto(p) || btf_vlen(p)!=physical->getNumParams())return false;
    for(unsigned tagged:source.functionSignatureTags) {
      auto *type=source.image.type(tagged);
      if(tagged==prototype || (type && btf_is_func(type) && type->type==prototype))return false;
    }
    for(unsigned i=0;i<btf_vlen(p);++i) {
      StringRef name=btf__name_by_offset(source.image.data,btf_params(p)[i].name_off);
      if(name.contains("__"))return false;
      if(i>=16 || !(mask&(1u<<i)))continue;
      unsigned id=btf_params(p)[i].type;std::set<unsigned> seen;
      while(id && seen.insert(id).second) {
        auto *type=source.image.type(id);
        if(!type || btf_is_type_tag(type) || source.image.storageDeclTags.count(id))return false;
        if(btf_is_typedef(type) || btf_is_const(type) || btf_is_volatile(type) || btf_is_restrict(type))id=type->type;
        else break;
      }
    }
    return true;
  }
  bool supported(FunctionType *physical,unsigned prototype,bool dispatch=true) {
    auto *p=source.image.type(prototype);
    CheckedSourceABI sourceABI(source.image,physical,prototype,native.getTargetTriple());
    if(!p || !btf_is_func_proto(p) || physical->isVarArg() ||
       !sourceABI.valid ||
       (dispatch && !CheckedDispatchABI(physical,checkedStatus,nullMask).valid) ||
       (!physical->getReturnType()->isVoidTy() && !registerType(physical->getReturnType())))return false;
    for(auto *type:physical->params())if(!registerType(type))return false;
    for(unsigned i=0;i<btf_vlen(p);++i)if(!btf_params(p)[i].type)return false;
    // Dependent annotations cannot disappear or change argument indices.
    if(dispatch && !nullProjectionSupported(source,physical,prototype,nullMask))return false;
    if(dispatch && CheckedDispatchABI(physical,checkedStatus,nullMask).packed)for(unsigned i=0;i<physical->getNumParams();++i)
      if(physical->getParamType(i)->isIntegerTy() &&
         sourceABI.name(prototype,i).find("__")!=std::string::npos)return false;
    auto abi=[&](Type *type,unsigned id) {return checkedRegisterType(source.image,type,id);};
    if(!abi(physical->getReturnType(),p->type))return false;
    for(unsigned i=0;i<physical->getNumParams();++i)
      if(!abi(physical->getParamType(i),sourceABI.slots[i].type))return false;
    return true;
  }
  // Physical C ABI obligations apply to references as well as dispatch targets:
  // an address can escape into an unchanged native callback registration.
  static bool nativeABI(Function &f,ImageTypes &source,unsigned prototype) {
    auto *p=source.image.type(prototype);
    CheckedSourceABI sourceABI(source.image,f.getFunctionType(),prototype,f.getParent()->getTargetTriple());
    auto scalar=[&](Type *physical,unsigned id) {return checkedRegisterType(source.image,physical,id);};
    bool okay=p && btf_is_func_proto(p) && !f.isVarArg() && !f.getAddressSpace() &&
      f.getCallingConv()==CallingConv::C && sourceABI.valid && scalar(f.getReturnType(),p->type);
    if(okay) {
      auto kind=extension(source,f.getReturnType(),p->type);
      if(kind!=Attribute::None)okay &= f.hasRetAttribute(kind);
    }
    if(okay)for(auto &arg:f.args()) {
      okay &= scalar(arg.getType(),sourceABI.slots[arg.getArgNo()].type);
      auto kind=extension(source,arg.getType(),sourceABI.slots[arg.getArgNo()].type);
      if(kind!=Attribute::None)okay &= arg.hasAttribute(kind);
      for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,
                    Attribute::StructRet,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
        okay &= !arg.hasAttribute(kind);
    }
    return okay;
  }
  // Callable membership describes the actual native definition. The BTF
  // supplied here must describe that native unit; call-site witnesses and
  // reference exports keep their separate original source descriptors.
  static bool nativeCatalogCompatible(Function &f,ImageTypes &nativeTypes,
      const std::set<std::string> &restricted={}) {
    auto ids=nativeTypes.image.find(BTF_KIND_FUNC,f.getName());
    auto *scope=f.getSubprogram();std::set<std::pair<unsigned,DIType *>> matched;
    if(f.isDeclaration() || f.isIntrinsic() || restricted.count(f.getName().str()) || !scope || !scope->getType() ||
       !scope->getAnnotations().empty() || f.getCallingConv()!=CallingConv::C ||
       f.isVarArg() || f.getAddressSpace() || f.hasFnAttribute(Attribute::Naked) ||
       f.hasAvailableExternallyLinkage() || f.isWeakForLinker() || ids.size()!=1 ||
       !nativeABI(f,nativeTypes,nativeTypes.image.type(ids[0])->type) ||
       !nativeTypes.describes(nativeTypes.image.type(ids[0])->type,scope->getType(),matched,true,true))return false;
    auto tags=nativeTypes.image.storageDeclTags.find(ids[0]);
    if(tags!=nativeTypes.image.storageDeclTags.end())for(auto &tag:tags->second)
      // Registration alone adds no argument/effect contract. Boundary flags
      // above and the L1 plain-call guard still reject acquire/release/etc.
      if(std::get<0>(tag) || std::get<1>(tag)!=-1 || std::get<2>(tag)!="bpf_kfunc")return false;
    return true;
  }
  // This operates on P's actual native module, before its final link. A BTF
  // FUNC alone cannot prove the machine calling convention or live formals.
  // Taking only these checked C addresses also keeps their ABI live through
  // subsequent native optimization. This catalog is shared by all call sites.
  static std::pair<unsigned,unsigned> nativeCatalog(Module &module,ImageTypes &source,
      const std::set<std::string> &restricted={},bool augment=false) {
    auto &c=module.getContext();auto *word=Type::getInt64Ty(c);
    GlobalVariable *previousStorage=nullptr;
    SmallPtrSet<Function *,32> previous;
    if(augment) {
      auto *table=module.getNamedGlobal("ebpfos_checked_native_functions");
      auto *count=module.getNamedGlobal("ebpfos_checked_native_function_count");
      if(!table || !table->hasInitializer() || table->isWeakForLinker() ||
         !count || !count->hasInitializer() || count->isWeakForLinker())
        report_fatal_error("catalog refresh requires the original defined callable catalog");
      previousStorage=dyn_cast<GlobalVariable>(table->getInitializer()->stripPointerCasts());
      auto *size=dyn_cast<ConstantInt>(count->getInitializer());
      auto *array=previousStorage ? dyn_cast<ArrayType>(previousStorage->getValueType()) : nullptr;
      if(!previousStorage || !previousStorage->isConstant() || !previousStorage->hasPrivateLinkage() ||
         !previousStorage->hasInitializer() || !array || array->getElementType()!=word ||
         !size || size->getBitWidth()!=32 || size->getZExtValue()!=array->getNumElements())
        report_fatal_error("catalog refresh requires the original address storage and count");
      for(unsigned i=0;i<array->getNumElements();++i) {
        auto *address=dyn_cast_or_null<ConstantExpr>(previousStorage->getInitializer()->getAggregateElement(i));
        auto *function=address && address->getOpcode()==Instruction::PtrToInt ?
          dyn_cast<Function>(address->getOperand(0)) : nullptr;
        if(!function || !previous.insert(function).second)
          report_fatal_error("catalog refresh requires unique original function addresses");
      }
    }
    SmallVector<Constant *> addresses;unsigned refused=0;
    for(auto &f:module) {
      if(f.isDeclaration() || f.isIntrinsic())continue;
      // Registration/effect tags remain obligations, not plain callable ABI.
      bool okay=nativeCatalogCompatible(f,source,restricted);
      if(okay) {
        addresses.push_back(ConstantExpr::getPtrToInt(&f,word));previous.erase(&f);
      } else ++refused;
    }
    // Refresh is monotonic, but does not grandfather an unproved permission.
    // Every existing member must pass the same current source, ABI and effect
    // proof as every newly accepted member before any metadata is replaced.
    if(!previous.empty())report_fatal_error("catalog refresh would remove an existing callable permission");
    for(auto name:{"ebpfos_checked_native_functions","ebpfos_checked_native_function_count"})
      if(auto *old=module.getNamedGlobal(name)) {
        if(!augment && old->hasInitializer() && !old->isWeakForLinker())report_fatal_error("native callable catalog already defined");
      }
    auto *array=ArrayType::get(word,addresses.size());
    auto *storage=new GlobalVariable(module,array,true,GlobalValue::PrivateLinkage,
      ConstantArray::get(array,addresses),"__ebpfos_checked_native_storage");
    auto publish=[&](StringRef name,Type *type,Constant *value) {
      auto *old=module.getNamedGlobal(name);
      if(old && old->getValueType()!=type)report_fatal_error("native catalog ABI differs");
      auto *g=old ? old : new GlobalVariable(module,type,true,GlobalValue::ExternalLinkage,nullptr,name);
      g->setInitializer(value);g->setConstant(true);g->setLinkage(GlobalValue::ExternalLinkage);
      appendToCompilerUsed(module,{g});
    };
    publish("ebpfos_checked_native_functions",PointerType::getUnqual(c),storage);
    publish("ebpfos_checked_native_function_count",Type::getInt32Ty(c),ConstantInt::get(Type::getInt32Ty(c),addresses.size()));
    if(previousStorage && previousStorage->use_empty())previousStorage->eraseFromParent();
    return {addresses.size(),refused};
  }
  Function *entry(FunctionType *physical,unsigned prototype,unsigned mask=0) {
    if(mask && mask!=nullMask) {
      auto &child=projections[mask];
      if(!child)child=std::make_unique<CheckedDispatch>(native,source,checkedStatus,mask,destructive);
      return child->entry(physical,prototype,mask);
    }
    if((destructive && !checkedStatus) || !supported(physical,prototype))return nullptr;
    if(auto found=entries.find(prototype);found!=entries.end()) {
      if(physicalTypes.at(prototype)!=physical)return nullptr;
      return found->second;
    }
    CheckedDispatchABI abi(physical,checkedStatus,nullMask);
    CheckedSourceABI sourceABI(source.image,physical,prototype,native.getTargetTriple());
    types.supported=true;
    auto *signature=dyn_cast_or_null<DISubroutineType>(types.get(prototype));
    if(!types.supported || !signature)return nullptr;
    auto &c=native.getContext();auto *word=Type::getInt64Ty(c);
    std::string stem=(destructive ? "__ebpfos_checked_destructive_status_p" :
      checkedStatus ? "__ebpfos_checked_status_p" : "__ebpfos_checked_p")+std::to_string(prototype);
    if(nullMask)stem+="_null"+std::to_string(nullMask);
    if(native.getNamedValue(stem) || native.getNamedValue(stem+"_type"))
      report_fatal_error("checked dispatch symbol collision");
    auto describe=[&](Function *f,DISubroutineType *type) {
      auto *scope=debug.createFunction(file,f->getName(),f->getName(),file,1,type,1,
        DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
      f->setSubprogram(scope);f->addFnAttr(Attribute::NoInline);
      return scope;
    };
    // This never executes. Its actual emitted FUNC BTF is the type witness:
    // source BTF IDs are not compared with IDs in the newly linked image.
    auto *witness=Function::Create(physical,GlobalValue::ExternalLinkage,stem+"_type",native);
    auto *witnessScope=describe(witness,signature);
    IRBuilder<> witnessBody(BasicBlock::Create(c,"entry",witness));
    witnessBody.SetCurrentDebugLocation(DILocation::get(c,1,0,witnessScope));
    if(physical->getReturnType()->isVoidTy())witnessBody.CreateRetVoid();
    else witnessBody.CreateRet(Constant::getNullValue(physical->getReturnType()));
    auto *f=Function::Create(abi.nativeType(),
      GlobalValue::ExternalLinkage,stem,native);
    auto *sourcePrototype=source.image.type(prototype);
    for(auto *defined:{witness,f}) {
      auto kind=extension(source,physical->getReturnType(),sourcePrototype->type);
      if(kind!=Attribute::None)defined->addRetAttr(kind);
      for(unsigned i=0;i<physical->getNumParams() && (defined==witness || !abi.packed);++i) {
        auto attr=extension(source,physical->getParamType(i),sourceABI.slots[i].type);
        if(attr!=Attribute::None)defined->addParamAttr(i,attr);
      }
    }
    auto *flattened=sourceABI.signature(signature,debug);if(!flattened)report_fatal_error("missing checked physical argument description");
    auto *nativeSignature=abi.signature(flattened,debug);
    auto *scope=describe(f,nativeSignature);
    auto *start=BasicBlock::Create(c,"entry",f),*valid=BasicBlock::Create(c,"valid",f),
      *invalid=BasicBlock::Create(c,"invalid",f);
    IRBuilder<> b(start);b.SetCurrentDebugLocation(DILocation::get(c,1,0,scope));
    auto guard=native.getOrInsertFunction(destructive ? "ebpfos_checked_function_destructive" :
      "ebpfos_checked_function",Type::getInt1Ty(c),word,word);
    Value *target=nullptr,*statusWord=nullptr;SmallVector<Value *> actuals(physical->getNumParams(),nullptr);
    for(unsigned i=0;i<physical->getNumParams() && i<16;++i)
      if(nullMask&(1u<<i))actuals[i]=Constant::getNullValue(physical->getParamType(i));
    if(abi.packed) {
      auto *packet=f->getArg(abi.pointers.size());
      auto *read=BasicBlock::Create(c,"packet",f);
      // Fixed-memory kfunc arguments can be NULL. Refuse that value before
      // reading the record; the ordinary checker proves its non-NULL span.
      Value *readable=abi.fixed ? b.CreateIsNotNull(packet) :
        b.CreateICmpEQ(f->getArg(abi.pointers.size()+1),b.getInt32(abi.bytes()));
      b.CreateCondBr(readable,read,invalid);
      b.SetInsertPoint(read);
      for(unsigned i=0;i<abi.pointers.size();++i)actuals[abi.pointers[i]]=f->getArg(i);
      for(unsigned i=0;i<abi.scalars.size();++i) {
        auto *bits=b.CreateAlignedLoad(word,b.CreateConstGEP1_64(word,packet,i),Align(1));
        actuals[abi.scalars[i]]=b.CreateTruncOrBitCast(bits,physical->getParamType(abi.scalars[i]));
      }
      target=b.CreateAlignedLoad(word,b.CreateConstGEP1_64(word,packet,abi.scalars.size()),Align(1));
      if(abi.status)statusWord=b.CreateConstGEP1_64(word,packet,abi.scalars.size()+1);
    } else {
      target=f->getArg(f->arg_size()-1);target->setName("target");
      for(unsigned i=0;i<physical->getNumParams();++i)actuals[i]=f->getArg(i);
    }
    auto *checked=b.CreateCall(guard,{target,b.CreatePtrToInt(witness,word)});
    b.CreateCondBr(checked,valid,invalid);
    b.SetInsertPoint(valid);
    auto *call=b.CreateCall(physical,b.CreateIntToPtr(target,PointerType::getUnqual(c)),actuals);
    SmallVector<AttributeSet> callAttributes;
    for(unsigned i=0;i<physical->getNumParams();++i)callAttributes.push_back(witness->getAttributes().getParamAttrs(i));
    call->setAttributes(AttributeList::get(c,AttributeSet(),witness->getAttributes().getRetAttrs(),callAttributes));
    // The caller initializes status to failure. Only a completed, checked
    // invocation publishes success. Invalid lengths never access the packet.
    if(abi.status)b.CreateAlignedStore(b.getInt64(0),statusWord,Align(1));
    if(physical->getReturnType()->isVoidTy())b.CreateRetVoid();else b.CreateRet(call);
    b.SetInsertPoint(invalid);
    if(abi.status) {
      if(physical->getReturnType()->isVoidTy())b.CreateRetVoid();
      else b.CreateRet(Constant::getNullValue(physical->getReturnType()));
    } else {b.CreateCall(Intrinsic::getDeclaration(&native,Intrinsic::trap));b.CreateUnreachable();}
    // Parameter names and exact source types reach native FUNC BTF. This also
    // retains __sz/__nullable and other existing kfunc argument annotations.
    auto *p=source.image.type(prototype);
    for(auto *described:{witness,f}) {
      std::map<unsigned,DILocalVariable *> variables;
      for(unsigned i=0;i<described->arg_size();++i) {
        unsigned physicalIndex=i;bool sourceArgument=i<physical->getNumParams();
        if(described==f && abi.packed) {
          sourceArgument=i<abi.pointers.size();if(sourceArgument)physicalIndex=abi.pointers[i];
        }
        unsigned logical=sourceArgument ? sourceABI.slots[physicalIndex].parameter : i;
        auto *sp=described->getSubprogram();DIType *type=nullptr;std::string name;unsigned argument=i+1;
        DIExpression *expression=debug.createExpression();
        if(described==witness) {
          argument=logical+1;type=cast<DIType>(signature->getTypeArray()[argument]);
          name=btf__name_by_offset(source.image.data,btf_params(p)[logical].name_off);
          if(sourceABI.slots[i].member!=~0U)
            expression=debug.createExpression({dwarf::DW_OP_LLVM_fragment,uint64_t(sourceABI.slots[i].member)*64,64});
        } else {
          type=cast<DIType>(nativeSignature->getTypeArray()[i+1]);
          name=sourceArgument ? sourceABI.name(prototype,physicalIndex) : abi.packed ?
            (i==abi.pointers.size() ? "packet" : "packet__sz") : "target";
        }
        if(name.empty())name="argument";
        auto *&variable=variables[argument];
        if(!variable)variable=debug.createParameterVariable(sp,name,argument,file,1,type,true);
        debug.insertDbgValueIntrinsic(described->getArg(i),variable,expression,
          DILocation::get(c,1,0,sp),&*described->getEntryBlock().getFirstInsertionPt());
      }
    }
    appendToCompilerUsed(native,{f,witness});entries[prototype]=f;physicalTypes[prototype]=physical;return f;
  }
  // These are source-call ABI requirements, shared by request production and
  // rewriting. A request must not claim an unsupported source call is ready.
  static unsigned literalNullMask(const CallInst &old,bool status) {
    if(CheckedDispatchABI(old.getFunctionType(),status).valid || old.arg_size()>16)return 0;
    unsigned mask=0;
    for(unsigned i=0;i<old.arg_size();++i)
      if(isa<ConstantPointerNull>(old.getArgOperand(i)) && !old.paramHasAttr(i,Attribute::NonNull) &&
         !old.getParamDereferenceableBytes(i))mask|=1u<<i;
    return mask;
  }
  static unsigned entryNullMask(StringRef name) {return checkedEntryNullMask(name);}
  static bool canReplace(const CallInst &old,bool status,unsigned mask=0) {
    CheckedDispatchABI layout(old.getFunctionType(),status,mask);
    if(mask)for(unsigned i=0;i<old.arg_size() && i<16;++i)if(mask&(1u<<i))
      if(!isa<ConstantPointerNull>(old.getArgOperand(i)) || old.paramHasAttr(i,Attribute::NonNull) ||
         old.getParamDereferenceableBytes(i))return false;
    if(old.getCallingConv()!=CallingConv::C || old.hasOperandBundles() || old.isMustTailCall() ||
       old.getCalledOperand()->getType()->getPointerAddressSpace() || !layout.valid)return false;
    for(unsigned i=0;i<old.arg_size();++i)
      for(auto kind:{Attribute::ByVal,Attribute::ByRef,Attribute::InAlloca,Attribute::Preallocated,
                    Attribute::StructRet,Attribute::Nest,Attribute::SwiftSelf,Attribute::SwiftError})
        if(old.paramHasAttr(i,kind))return false;
    return true;
  }
  // Call only after the native image has registered this exact typed entry.
  // No declaration is silently accepted as registration, and source argument
  // values, ABI extensions, evaluation order and volatile loads stay intact.
  static bool replacementABI(const CallInst &old,Function &registered,Function *abort=nullptr,
                             unsigned terminal=0,BasicBlock *refusal=nullptr) {
    bool status=checkedStatusEntry(registered.getName());
    auto *physical=old.getFunctionType();unsigned mask=entryNullMask(registered.getName());
    CheckedDispatchABI layout(physical,status,mask);
    if(refusal && (!status || abort || terminal || refusal->getParent()!=old.getFunction()))return false;
    if(terminal && (abort || !old.getModule()->getNamedMetadata("ebpfos.koperation.bindings") ||
        koperation_data::descriptorId(*old.getModule(),"ud2_terminal")!=terminal))return false;
    if(status && !terminal && !refusal && (!abort || !abort->isDeclaration() || abort->getSection()!=".ksyms" ||
       abort->getName()!="bpf_throw" || abort->getCallingConv()!=CallingConv::C || abort->getAddressSpace() ||
       abort->getFunctionType()!=FunctionType::get(
         Type::getVoidTy(old.getContext()),{Type::getInt64Ty(old.getContext())},false)))return false;
    return registered.isDeclaration() && registered.getSection()==".ksyms" &&
       canReplace(old,status,mask) && registered.getFunctionType()==layout.nativeType();
  }
  static CallInst *replace(CallInst &old,Function &registered,Function *abort=nullptr,
                           unsigned terminal=0,BasicBlock *refusal=nullptr) {
    if(!replacementABI(old,registered,abort,terminal,refusal))return nullptr;
    bool status=checkedStatusEntry(registered.getName());
    auto *physical=old.getFunctionType();unsigned mask=entryNullMask(registered.getName());
    CheckedDispatchABI layout(physical,status,mask);
    IRBuilder<> b(&old);SmallVector<Value *> args;Value *statusPointer=nullptr;
    auto *target=b.CreatePtrToInt(old.getCalledOperand(),b.getInt64Ty(),"function.reference");
    if(layout.packed) {
      IRBuilder<> entry(&*old.getFunction()->getEntryBlock().getFirstInsertionPt());
      auto *array=ArrayType::get(b.getInt64Ty(),layout.scalars.size()+1+unsigned(layout.status));
      auto *packet=entry.CreateAlloca(array,nullptr,"dispatch.scalars");packet->setAlignment(Align(8));
      for(unsigned i=0;i<layout.scalars.size();++i)
        b.CreateStore(b.CreateZExtOrTrunc(old.getArgOperand(layout.scalars[i]),b.getInt64Ty()),
          b.CreateConstGEP2_64(array,packet,0,i));
      b.CreateStore(target,b.CreateConstGEP2_64(array,packet,0,layout.scalars.size()));
      if(layout.status) {
        statusPointer=b.CreateConstGEP2_64(array,packet,0,layout.scalars.size()+1);
        b.CreateStore(b.getInt64(1),statusPointer);
      }
      for(unsigned i:layout.pointers)args.push_back(old.getArgOperand(i));
      args.push_back(packet);if(!layout.fixed)args.push_back(b.getInt32(layout.bytes()));
    } else {args.append(old.arg_begin(),old.arg_end());args.push_back(target);}
    auto *call=b.CreateCall(&registered,args);call->setDebugLoc(old.getDebugLoc());
    auto abi=[&](AttributeSet source) {
      AttrBuilder attributes(old.getContext());
      for(auto kind:{Attribute::SExt,Attribute::ZExt})if(source.hasAttribute(kind))attributes.addAttribute(kind);
      return AttributeSet::get(old.getContext(),attributes);
    };
    SmallVector<AttributeSet> attributes;
    if(layout.packed)attributes.resize(args.size());
    else {
      for(unsigned i=0;i<old.arg_size();++i)attributes.push_back(abi(old.getAttributes().getParamAttrs(i)));
      attributes.push_back(AttributeSet());
    }
    // Callee memory/control effects include the guard and exceptional exit. Source
    // readnone/readonly/nounwind/willreturn promises cannot be copied to it.
    call->setAttributes(AttributeList::get(old.getContext(),AttributeSet(),abi(old.getAttributes().getRetAttrs()),attributes));
    SmallVector<AttributeSet> formals;
    for(unsigned i=0;i<registered.arg_size();++i)formals.push_back(abi(registered.getAttributes().getParamAttrs(i)));
    registered.setAttributes(AttributeList::get(old.getContext(),AttributeSet(),abi(registered.getAttributes().getRetAttrs()),formals));
    if(layout.status) {
      // The verifier sees the exceptional exit in BPF, including all live
      // references and locks. It may reject that path; do not conceal it in
      // a native trap or call bpf_throw from an unchecked native stack frame.
      // The existing terminal instruction uses the same verifier exit checks.
      auto *owner=old.getFunction();owner->setMemoryEffects(MemoryEffects::unknown());
      for(auto attr:{Attribute::WillReturn,Attribute::NoUnwind,Attribute::NoFree,Attribute::NoSync,Attribute::Speculatable,Attribute::NoReturn})owner->removeFnAttr(attr);
      auto *next=old.getParent()->splitBasicBlock(old.getIterator(),"dispatch.continue");
      auto *previous=call->getParent();previous->getTerminator()->eraseFromParent();
      auto *failure=refusal ? refusal : BasicBlock::Create(old.getContext(),"dispatch.failure",old.getFunction(),next);
      b.SetInsertPoint(previous);
      auto *status=b.CreateLoad(b.getInt64Ty(),statusPointer,"dispatch.status");
      b.CreateCondBr(b.CreateICmpEQ(status,b.getInt64(0)),next,failure);
      if(!refusal) {
        b.SetInsertPoint(failure);
        if(terminal)asm_lifter::emitTerminalTrap(b,terminal);
        else b.CreateCall(abort,{b.getInt64(uint64_t(-91))});
        // Stock exceptions still need a structural BPF epilogue. The verifier
        // terminates either failure before it, checking live references/locks.
        auto *result=owner->getReturnType();
        if(result->isVoidTy())b.CreateRetVoid();
        else b.CreateRet(Constant::getNullValue(result));
      }
    }
    old.replaceAllUsesWith(call);old.eraseFromParent();return call;
  }
  // Each attempt has its own ordinary typed kfunc interface. A mismatch has
  // executed no target; only then try the next explicitly declared union
  // member. A completed invocation (including an error result) never retries.
  static bool replaceAlternatives(CallInst &old,ArrayRef<Function *> entries,
                                  Function *abort=nullptr,unsigned terminal=0) {
    if(entries.size()<2)return false;
    for(auto *entry:entries)
      if(!entry || !checkedStatusEntry(entry->getName()) ||
         !replacementABI(old,*entry,abort,terminal))return false;
    auto *owner=old.getFunction();auto *previous=old.getParent();
    auto *join=previous->splitBasicBlock(old.getIterator(),"dispatch.union.join");
    previous->getTerminator()->eraseFromParent();
    SmallVector<BasicBlock *,4> attempts;
    for(unsigned i=0;i<entries.size();++i)
      attempts.push_back(BasicBlock::Create(old.getContext(),"dispatch.union.try",owner,join));
    IRBuilder<>(previous).CreateBr(attempts.front());
    auto *result=old.getType()->isVoidTy() ? nullptr : PHINode::Create(old.getType(),entries.size(),"dispatch.union.result",&old);
    for(unsigned i=0;i<entries.size();++i) {
      auto *copy=cast<CallInst>(old.clone());copy->insertInto(attempts[i],attempts[i]->end());
      IRBuilder<>(attempts[i]).CreateBr(join);
      bool last=i+1==entries.size();
      auto *call=replace(*copy,*entries[i],last ? abort : nullptr,last ? terminal : 0,
                        last ? nullptr : attempts[i+1]);
      assert(call && "validated union dispatch ABI changed");
      auto *success=cast<BranchInst>(call->getParent()->getTerminator())->getSuccessor(0);
      if(result)result->addIncoming(call,success);
    }
    if(result)old.replaceAllUsesWith(result);
    old.eraseFromParent();return true;
  }
};
} // namespace ebpfos
