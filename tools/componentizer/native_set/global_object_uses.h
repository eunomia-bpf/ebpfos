// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_debug_types.h"
#include "object_arguments.h"
#include "forwarded_trusted_arguments.h"
#include "static_data_identity.h"
#include "llvm/IR/Verifier.h"

namespace ebpfos::native_set {
// Mixed field accesses and native calls must refer to the same original
// allocation. Only fixed, described scalar accesses and ordinary embedded
// object addresses participate. Loaded pointer bits may be compared, never
// dereferenced, stored or forwarded by this rule.
inline bool pointerEqualityUses(llvm::Value &value) {
  bool used=false;
  for(auto *user:value.users()) {
    if(llvm::isa<llvm::DbgInfoIntrinsic>(user))continue;
    auto *compare=llvm::dyn_cast<llvm::ICmpInst>(user);
    if(!compare || !compare->isEquality())return false;
    used=true;
  }
  return used;
}
inline bool ownInitializerUse(llvm::User *user,llvm::GlobalVariable &global,
                             llvm::SmallPtrSetImpl<llvm::User *> &seen) {
  if(user==&global)return global.hasInitializer();
  if(!llvm::isa<llvm::Constant>(user) || llvm::isa<llvm::GlobalValue>(user) ||
      !seen.insert(user).second || user->use_empty())return false;
  for(auto *next:user->users())if(!ownInitializerUse(next,global,seen))return false;
  return true;
}
inline const btf_type *checkedNativePrototype(llvm::CallBase &call,ImageTypes &types) {
  using namespace llvm;
  auto *function=call.getCalledFunction();
  auto *record=function ? function->getMetadata("ebpfos.native.entry"):nullptr;
  auto *actual=call.getMetadata("ebpfos.native.entry");
  if(!function || !function->isDeclaration() || function->isVarArg() ||
      function->getSection()!=".ksyms" || !record || record->getNumOperands()!=4 ||
      !actual || actual->getNumOperands()!=4 || call.hasOperandBundles() ||
      call.getFunctionType()!=function->getFunctionType() ||
      call.getCallingConv()!=function->getCallingConv())return nullptr;
  for(unsigned i=1;i<4;++i)if(actual->getOperand(i)!=record->getOperand(i))return nullptr;
  auto *name=dyn_cast<MDString>(record->getOperand(1));
  auto *id=mdconst::dyn_extract<ConstantInt>(record->getOperand(2));
  auto *signature=mdconst::dyn_extract<ConstantInt>(record->getOperand(3));
  auto ids=types.image.find(BTF_KIND_FUNC,function->getName());
  if(!name || name->getString()!=function->getName() || !id || !signature ||
      ids.size()!=1 || id->getZExtValue()!=ids[0])return nullptr;
  auto *native=types.image.type(ids[0]);auto *proto=types.image.type(native->type);
  return signature->getZExtValue()==native->type && btf_is_func_proto(proto) &&
      btf_vlen(proto)==call.arg_size() ? proto:nullptr;
}
// A checked global-function boundary records the actual pointee, including
// an embedded member.
// Its caller must prove that exact typed member; the native call in the
// callee is then checked again. No compiled function is registered as a kfunc.
inline llvm::Function *nativeMemberForwarder(llvm::CallInst &call,ImageTypes &types,
    ebpfos::DebugTypes &debugTypes,llvm::DIBuilder &debug,llvm::DIFile *file,
    llvm::DICompileUnit *unit,bool composeContext=false) {
  using namespace llvm;
  auto *native=call.getCalledFunction();auto *proto=checkedNativePrototype(call,types);
  if(!proto || call.isMustTailCall() || call.arg_size()>5 ||
      (!call.getType()->isVoidTy() && !call.getType()->isIntegerTy()))return nullptr;
  SmallVector<unsigned,4> pointers;
  for(unsigned i=0;i<call.arg_size();++i) {
    auto *type=call.getArgOperand(i)->getType();
    auto argumentName=llvm::StringRef(btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off));
    if(argumentName.ends_with("__sz"))return nullptr;
    if(type->isIntegerTy())continue;
    unsigned id=btf_params(proto)[i].type;
    while(id && btf_is_typedef(types.image.type(id)))id=types.image.type(id)->type;
    auto *pointer=types.image.type(id);
    unsigned target=pointer && btf_is_ptr(pointer) ? pointer->type:0;
    while(target && btf_is_typedef(types.image.type(target)))target=types.image.type(target)->type;
    if(!type->isPointerTy() || type->getPointerAddressSpace() || !pointer || !target ||
        !btf_is_struct(types.image.type(target)))return nullptr;
    auto name=llvm::StringRef(btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off));
    if(name.ends_with("__nullable") || name.ends_with("__opt") || name.ends_with("__sz"))return nullptr;
    pointers.push_back(i);
  }
  auto ids=types.image.find(BTF_KIND_FUNC,native->getName());
  SmallVector<Metadata *,4> contextTags;
  for(auto [flag,index,name]:types.image.storageDeclTags[ids[0]]) {
    StringRef tag(name);
    if(!flag && index==-1 && tag=="bpf_kfunc")continue;
    if(!composeContext || flag || index!=-1 ||
        !(tag.starts_with("context_acquire:") || tag.starts_with("context_release:") ||
          tag.starts_with("context_try_acquire:")))return nullptr;
    contextTags.push_back(MDTuple::get(native->getContext(),{
        MDString::get(native->getContext(),"btf_decl_tag"),MDString::get(native->getContext(),tag)}));
  }
  // The exact annotation text keeps the same source formal names/types and
  // positions. No synchronization effect is removed or inferred here.
  if(!contextTags.empty())for(unsigned i=0;i<call.arg_size();++i)
    if(!btf_params(proto)[i].name_off)return nullptr;
  std::string name="__ebpfos_native_member_"+native->getName().str();
  auto &module=*native->getParent();
  if(module.getNamedValue(name))return nullptr;
  auto *signature=dyn_cast_or_null<DISubroutineType>(debugTypes.get(types.image.type(ids[0])->type));
  if(!signature || !debugTypes.supported)return nullptr;
  auto *function=Function::Create(native->getFunctionType(),GlobalValue::ExternalLinkage,name,module);
  // Identical checked consumers from separately compiled units share one
  // ordinary global definition at the component link, like other helpers.
  if(composeContext)function->setLinkage(GlobalValue::LinkOnceODRLinkage);
  function->setCallingConv(native->getCallingConv());function->setSection(".text");
  function->addFnAttr(Attribute::NoInline);
  auto *scope=debug.createFunction(file,name,name,file,1,signature,1,DINode::FlagPrototyped,
      DISubprogram::SPFlagDefinition,nullptr,nullptr,nullptr,debug.getOrCreateArray(contextTags));
  scope->replaceUnit(unit);function->setSubprogram(scope);
  auto tags=debug.getOrCreateArray({MDTuple::get(module.getContext(),{
      MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),"arg:trusted")})});
  for(unsigned i=0;i<call.arg_size();++i) {
    bool pointer=llvm::is_contained(pointers,i);
    // Kernel BTF requires a retained name for every global-function input,
    // including scalars that carry no declaration tag.
    std::string parameter=contextTags.empty() ? (pointer ? "object" : "scalar_"+std::to_string(i)) :
        btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off);
    debug.createParameterVariable(scope,parameter,
        i+1,file,1,cast<DIType>(signature->getTypeArray()[i+1]),true,
        DINode::FlagZero,pointer ? tags:nullptr);
  }
  IRBuilder<> builder(BasicBlock::Create(module.getContext(),"entry",function));
  builder.SetCurrentDebugLocation(DILocation::get(module.getContext(),1,0,scope));
  SmallVector<Value *,5> arguments;for(auto &argument:function->args())arguments.push_back(&argument);
  auto *forward=builder.CreateCall(native,arguments);forward->setCallingConv(native->getCallingConv());
  forward->setMetadata("ebpfos.native.entry",call.getMetadata("ebpfos.native.entry"));
  if(call.getType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(forward);
  return function;
}
// Source initializer dependencies follow their actual allocation. A native
// allocation supplies its own original initializer/callbacks; a compiled unit
// must retain every body still reachable from an entry or another live cell.
inline llvm::SmallPtrSet<llvm::GlobalValue *,32> nativeObjectUnitLive(
    llvm::Module &module,llvm::GlobalVariable *borrowed=nullptr) {
  using namespace llvm;
  if(!StringRef(module.getTargetTriple()).starts_with("bpf"))return {};
  SmallVector<GlobalValue *,32> pending;
  for(Function &function:module)
    if(!function.isDeclaration() && !function.getSection().empty() &&
        !function.getSection().starts_with("."))pending.push_back(&function);
  if(pending.empty())return {};
  for(GlobalVariable &global:module.globals())
    if(global.hasAppendingLinkage())pending.push_back(&global);
  SmallPtrSet<GlobalValue *,32> live;
  while(!pending.empty()) {
    auto *value=pending.pop_back_val();if(!live.insert(value).second)continue;
    SmallVector<Value *,32> operands;SmallPtrSet<Value *,32> seen;
    if(auto *function=dyn_cast<Function>(value)) {
      if(function->isDeclaration())continue;
      for(auto &instruction:instructions(function)) {
        if(isa<DbgInfoIntrinsic>(instruction))continue;
        for(Value *operand:instruction.operands())operands.push_back(operand);
      }
    } else if(auto *global=dyn_cast<GlobalVariable>(value)) {
      if(global!=borrowed && global->hasInitializer())operands.push_back(global->getInitializer());
    } else for(Value *operand:value->operands())operands.push_back(operand);
    while(!operands.empty()) {
      auto *operand=operands.pop_back_val();if(!seen.insert(operand).second)continue;
      if(auto *global=dyn_cast<GlobalValue>(operand))pending.push_back(global);
      else if(auto *constant=dyn_cast<Constant>(operand))
        for(Value *part:constant->operands())operands.push_back(part);
    }
  }
  return live;
}
inline unsigned importGlobalNativeObjects(llvm::Module &module,ImageTypes &types,
                                         const char *imagePath) {
  using namespace llvm;
  auto allocated=persistentGlobalVariables(types);SmallPtrSet<const btf_type *,16> mutableStorage;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *section=types.image.type(id);if(!btf_is_datasec(section))continue;
    auto name=types.image.name(id);StringRef area(name);
    if((!area.starts_with(".data") && !area.starts_with(".bss") &&
        !area.starts_with(".sdata") && !area.starts_with(".sbss")) ||
        area.contains("percpu") || area.contains("ro_after_init"))continue;
    for(unsigned i=0;i<btf_vlen(section);++i)
      mutableStorage.insert(types.image.type(btf_var_secinfos(section)[i].type));
  }
  unsigned count=0;
  SmallVector<CallInst *,8> memberCalls;SmallPtrSet<Function *,8> borrowers;
  auto originalLive=nativeObjectUnitLive(module);if(originalLive.empty())return 0;
  for(GlobalVariable &global:module.globals()) {
    if(!global.hasExternalLinkage() || global.isConstant() || global.isThreadLocal() ||
        global.isExternallyInitialized() || global.getAddressSpace() ||
        global.getSection()==".ksyms" || global.getSection().contains("percpu") ||
        (!global.isDeclaration() && !global.hasDefinitiveInitializer()))continue;
    auto ids=types.image.find(BTF_KIND_VAR,global.getName());if(ids.size()!=1)continue;
    auto *variable=types.image.type(ids[0]);unsigned root=types.image.strip(variable->type,false);
    auto *record=types.image.type(root);auto bytes=btf__resolve_size(types.image.data,root);
    bool local=btf_var(variable)->linkage==BTF_VAR_STATIC;
    if(!record || !btf_is_struct(record) || bytes<=0 || !mutableStorage.count(variable) ||
        types.declarationTags.count(ids[0]) ||
        (!local && btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED) ||
        (local && !uniqueStaticDataIdentity(imagePath,global.getName(),bytes)) ||
        !global.getValueType()->isSized() ||
        types.layout.getTypeAllocSize(global.getValueType())!=uint64_t(bytes))continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;ebpfos::sourceGlobalDebug(global,descriptions);
    bool valid=!descriptions.empty();
    for(auto *d:descriptions)valid &= d->getExpression()->getNumElements()==0 &&
        objectParameterLayout(types,root,d->getVariable()->getType());
    if(!valid)continue;
    auto retained=nativeObjectUnitLive(module,&global);
    SmallVector<Value *,16> pending{&global};SmallPtrSet<Value *,16> seen;
    SmallVector<CallInst *,4> calls;bool requiresObject=false;
    while(valid && !pending.empty()) {
      Value *address=pending.pop_back_val();if(!seen.insert(address).second)continue;
      int64_t offset=0;
      if(GetPointerBaseWithConstantOffset(address,offset,types.layout)!=&global || offset<0) {valid=false;break;}
      for(User *user:address->users()) {
        if(isa<DbgInfoIntrinsic>(user))continue;
        if(auto *instruction=dyn_cast<Instruction>(user))
          if(originalLive.count(instruction->getFunction()) &&
              !retained.count(instruction->getFunction()))continue;
        SmallPtrSet<User *,16> initializer;
        if(ownInitializerUse(user,global,initializer))continue;
        if(auto *gep=dyn_cast<GEPOperator>(user)) {
          APInt part(64,0);
          if(gep->getPointerOperand()!=address || gep->getPointerAddressSpace() ||
              !gep->accumulateConstantOffset(types.layout,part)) {valid=false;break;}
          pending.push_back(cast<Value>(user));continue;
        }
        Type *value=nullptr;bool pointer=false;
        if(auto *load=dyn_cast<LoadInst>(user)) {
          if(load->getPointerOperand()!=address || load->isAtomic()) {valid=false;break;}
          value=load->getType();pointer=value->isPointerTy();
          if(pointer && !pointerEqualityUses(*load)) {valid=false;break;}
        } else if(auto *store=dyn_cast<StoreInst>(user)) {
          if(store->getPointerOperand()!=address || store->isAtomic() ||
              store->getValueOperand()->getType()->isPointerTy()) {valid=false;break;}
          value=store->getValueOperand()->getType();
        } else if(auto *call=dyn_cast<CallInst>(user)) {
          auto *proto=checkedNativePrototype(*call,types);bool used=false;
          if(!proto || call->isMustTailCall()) {valid=false;break;}
          for(unsigned i=0;i<call->arg_size();++i)if(call->getArgOperand(i)==address) {
            auto *argument=types.image.type(types.image.strip(btf_params(proto)[i].type));
            unsigned target=argument && btf_is_ptr(argument) ? types.image.strip(argument->type,false):0;
            if(!target || !embeddedStructAtOffset(types,root,target,offset)) {valid=false;break;}
            used=true;requiresObject |= nativeRecordHasPointer(types,btf_params(proto)[i].type);
          }
          if(!used || !valid) {valid=false;break;}
          calls.push_back(call);
          continue;
        } else {valid=false;break;}
        unsigned bits=pointer ? 64:value->isIntegerTy() ? value->getIntegerBitWidth():0;
        if((pointer && value->getPointerAddressSpace()) || !bits || bits>64) {valid=false;break;}
        for(auto *d:descriptions)if(!scalarReadRegion(types,root,d->getVariable()->getType(),offset,bits,pointer))valid=false;
        if(!valid)break;
      }
    }
    if(!valid || calls.empty() || !requiresObject)continue;
    global.setInitializer(nullptr);global.setSection(".ksyms");global.setDSOLocal(false);
    global.setVisibility(GlobalValue::DefaultVisibility);++count;
    for(auto *call:calls)if(call){memberCalls.push_back(call);borrowers.insert(call->getFunction());}
  }
  // Observations made alongside a borrowed native object must use the same
  // running kernel's scalar state, rather than a fresh initializer copy.
  // Reuse the existing read-only source-region proof; no pointer cells or
  // additional writer are imported by this observation rule.
  if(count)for(GlobalVariable &global:module.globals()) {
    if(!global.hasExternalLinkage() || !global.hasDefinitiveInitializer() ||
        global.isConstant() || global.isThreadLocal() || global.isExternallyInitialized() ||
        global.getAddressSpace() || global.getSection().contains("percpu"))continue;
    auto ids=types.image.find(BTF_KIND_VAR,global.getName());if(ids.size()!=1)continue;
    auto *variable=types.image.type(ids[0]);auto *scalar=types.image.type(types.image.strip(variable->type,false));
    if(!allocated.count(variable) || btf_var(variable)->linkage!=BTF_VAR_GLOBAL_ALLOCATED ||
        types.declarationTags.count(ids[0]) || !global.getValueType()->isSized() ||
        types.layout.getTypeAllocSize(global.getValueType())!=btf__resolve_size(types.image.data,variable->type) ||
        (!btf_is_int(scalar) && !btf_is_enum(scalar) && !btf_is_enum64(scalar)))continue;
    SmallVector<GlobalScalarRead,4> reads;if(!globalScalarReadUses(global,reads))continue;
    SmallVector<DIGlobalVariableExpression *,2> descriptions;ebpfos::sourceGlobalDebug(global,descriptions);
    bool valid=!descriptions.empty(),used=false;
    for(auto *d:descriptions)valid &= d->getExpression()->getNumElements()==0 &&
        scalarReadDescription(types,variable->type,d->getVariable()->getType(),reads);
    SmallVector<Value *,4> pending{&global};SmallPtrSet<Value *,8> seen;
    while(valid && !pending.empty()) {
      auto *value=pending.pop_back_val();if(!seen.insert(value).second)continue;
      for(User *user:value->users()) {
        if(isa<DbgInfoIntrinsic>(user))continue;
        if(isa<GEPOperator>(user)){pending.push_back(cast<Value>(user));continue;}
        auto *load=dyn_cast<LoadInst>(user);
        if(!load || !borrowers.count(load->getFunction())){valid=false;break;}
        used=true;
      }
    }
    if(!valid || !used)continue;
    global.setMetadata("ebpfos.native.global.scalar.read",MDNode::get(module.getContext(),{
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),ids[0])),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(module.getContext()),variable->type)),
        ConstantAsMetadata::get(global.getInitializer())}));
    global.setInitializer(nullptr);global.setSection(".ksyms");global.setDSOLocal(false);
    global.setVisibility(GlobalValue::DefaultVisibility);
  }
  if(!memberCalls.empty()) {
    DIBuilder debug(module,true);auto *file=debug.createFile("native-object-members.c","/");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"native object members",true,"",0);
    DebugTypes debugTypes(types,debug,file,true);DenseMap<Function *,Function *> forwarders;
    for(auto *call:memberCalls) {
      auto *native=call->getCalledFunction();auto found=forwarders.find(native);Function *forward=nullptr;
      if(found!=forwarders.end())forward=found->second;
      else {forward=nativeMemberForwarder(*call,types,debugTypes,debug,file,unit);forwarders[native]=forward;}
      if(forward) {call->setCalledFunction(forward);call->setMetadata("ebpfos.native.entry",nullptr);}
    }
    debug.finalize();
  }
  if(count) {
    auto retained=nativeObjectUnitLive(module);SmallVector<GlobalValue *,8> retired;
    for(auto *value:originalLive)
      if(!retained.count(value) && (isa<Function>(value) || isa<GlobalVariable>(value)))retired.push_back(value);
    for(auto *value:retired)value->dropAllReferences();
    for(auto *value:retired)value->eraseFromParent();
  }
  return count;
}
} // namespace ebpfos::native_set
