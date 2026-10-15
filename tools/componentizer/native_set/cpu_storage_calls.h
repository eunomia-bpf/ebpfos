// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_debug_types.h"
#include "../idioms/percpu_area_types.h"
#include "declarations.h"
#include "../plan/koperation_result.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Operator.h"
#include <cstdlib>

namespace ebpfos::native_set {
// Only the existing original-layout CPU storage producer participates. Loaded
// pointers, incoming formals, variable offsets and arbitrary integer addresses
// keep their existing lifetime/argument obligations.
inline bool directCpuStorage(llvm::Value *value,const llvm::DataLayout &layout) {
  using namespace llvm;
  APInt offset(64,0);
  while(auto *gep=dyn_cast<GEPOperator>(value)) {
    APInt part(64,0);bool overflow=false;
    if(gep->getPointerAddressSpace() || !gep->accumulateConstantOffset(layout,part))return false;
    offset=offset.sadd_ov(part,overflow);if(overflow)return false;
    value=gep->getPointerOperand();
  }
  auto *call=dyn_cast<CallInst>(value);
  auto *cast=call ? dyn_cast<ConstantExpr>(call->getCalledOperand()):nullptr;
  auto *number=cast && cast->getOpcode()==Instruction::IntToPtr ?
      dyn_cast<ConstantInt>(cast->getOperand(0)):nullptr;
  auto *global=call && call->arg_size()==1 ? dyn_cast<GlobalVariable>(call->getArgOperand(0)):nullptr;
  return !offset.isNegative() && number && number->getZExtValue()==154 &&
      call->getType()->isPointerTy() && !call->getType()->getPointerAddressSpace() &&
      global && global->isDeclaration() && global->getSection()==".ksyms" &&
      global->getMetadata("ebpfos.percpu.area.root");
}
// Compile the unchanged native call in a separately checked global function.
// The ordinary caller must supply the exact BTF object; the global retains its
// checked trusted input and the original native call is checked again. This
// composes existing global/kfunc contracts, without changing a verifier rule.
inline unsigned outlineCpuStorageCalls(llvm::Module &module) {
  using namespace llvm;
  const char *imagePath=std::getenv("EBPFOS_TYPE_BTF"),*listPath=std::getenv("EBPFOS_NATIVE_SET");
  if(!imagePath || !listPath)return 0;
  SmallVector<CallInst *,8> calls;
  for(Function &function:module) {
    if(function.getName().starts_with("__ebpfos_cpu_native_"))continue;
    for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction)) {
      bool pointer=false,storage=true;
      for(Value *argument:call->args())if(argument->getType()->isPointerTy()) {
        pointer=true;storage &= directCpuStorage(argument,module.getDataLayout());
      }
      if(pointer && storage && call->getCalledFunction() && existingKoperationMetadata(*call,"ebpfos.native.entry"))
        calls.push_back(call);
    }
  }
  if(calls.empty())return 0;
  ImageTypes types(imagePath,module.getDataLayout());auto list=read(listPath);
  std::unique_ptr<DIBuilder> descriptionsBuilder;DIFile *file=nullptr;DICompileUnit *unit=nullptr;
  DenseMap<Function *,SmallVector<std::pair<AttributeList,Function *>,2>> forwarders;
  unsigned changed=0;
  for(CallInst *call:calls) {
    auto *native=call->getCalledFunction();auto *record=native->getMetadata("ebpfos.native.entry");
    auto *actual=call->getMetadata("ebpfos.native.entry");
    if(!native->isDeclaration() || native->getSection()!=".ksyms" || native->isVarArg() ||
        !record || record->getNumOperands()!=4 || actual!=record || call->isMustTailCall() ||
        call->hasOperandBundles() || call->doesNotReturn() || call->arg_size()>5 ||
        existingKoperationMetadata(*call,"ebpfos.koperation.func") ||
        call->getFnAttr("ebpfos.koperation.func").isValid() ||
        call->getFunctionType()!=native->getFunctionType() ||
        call->getCallingConv()!=native->getCallingConv() ||
        (!call->getType()->isVoidTy() && (!call->getType()->isIntegerTy() ||
          call->getType()->getIntegerBitWidth()>64)))continue;
    auto *name=dyn_cast<MDString>(record->getOperand(1));
    auto *id=mdconst::dyn_extract<ConstantInt>(record->getOperand(2));
    auto *prototype=mdconst::dyn_extract<ConstantInt>(record->getOperand(3));
    auto ids=types.image.find(BTF_KIND_FUNC,native->getName());
    if(!name || name->getString()!=native->getName() || !id || !prototype || ids.size()!=1 ||
        id->getZExtValue()!=ids[0])continue;
    auto *function=types.image.type(ids[0]),*proto=types.image.type(function->type);
    if(prototype->getZExtValue()!=function->type || !btf_is_func_proto(proto) ||
        btf_vlen(proto)!=call->arg_size())continue;
    auto entry=list.entries.find(name->getString().str());if(entry==list.entries.end())continue;
    StringRef flags=entry->second.arguments.back();uint64_t bits=0;
    if(flags!="KF_DESTRUCTIVE" && (flags.getAsInteger(0,bits) || (bits!=0 && bits!=64)))continue;
    bool valid=true;
    for(auto [flag,index,name]:types.image.storageDeclTags[ids[0]])
      valid &= !flag && index==-1 && name=="bpf_kfunc";
    for(unsigned i=0;i<call->arg_size();++i) {
      StringRef formal=btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off);
      if(formal.contains("__")){valid=false;break;}
      unsigned id=btf_params(proto)[i].type;
      while(id && btf_is_typedef(types.image.type(id)))id=types.image.type(id)->type;
      auto *type=types.image.type(id);Type *physical=call->getArgOperand(i)->getType();
      if(physical->isIntegerTy()) {
        valid &= physical->getIntegerBitWidth()<=64 && type &&
            (btf_is_int(type) || btf_is_enum(type) || btf_is_enum64(type));
      } else {
        unsigned target=type && btf_is_ptr(type) ? type->type:0;
        while(target && btf_is_typedef(types.image.type(target)))target=types.image.type(target)->type;
        auto *record=types.image.type(target);
        valid &= physical->isPointerTy() && !physical->getPointerAddressSpace() && record &&
            btf_is_struct(record) && record->size;
      }
    }
    if(!valid)continue;
    auto &variants=forwarders[native];Function *forward=nullptr;
    // Call-site attributes can express different facts even for one native
    // target. Never apply one caller's alignment, memory or value promises
    // to another caller through a shared compiled body.
    for(auto &[attributes,function]:variants)
      if(attributes==call->getAttributes()){forward=function;break;}
    if(!forward) {
      std::string name="__ebpfos_cpu_native_"+native->getName().str();
      if(!variants.empty())name+="_call_"+std::to_string(variants.size());
      if(module.getNamedValue(name))continue;
      if(!descriptionsBuilder) {
        descriptionsBuilder=std::make_unique<DIBuilder>(module,true);
        file=descriptionsBuilder->createFile("cpu-native-calls.c","/");
      }
      auto &debug=*descriptionsBuilder;
      DebugTypes descriptions(types,debug,file,true);
      auto *signature=dyn_cast_or_null<DISubroutineType>(descriptions.get(function->type));
      if(!signature || !descriptions.supported)continue;
      if(!unit)unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"CPU storage calls",true,"",0);
      forward=Function::Create(native->getFunctionType(),GlobalValue::ExternalLinkage,name,module);
      forward->setCallingConv(native->getCallingConv());forward->setSection(".text");
      forward->addFnAttr(Attribute::NoInline);
      auto *scope=debug.createFunction(file,name,name,file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
      scope->replaceUnit(unit);forward->setSubprogram(scope);
      auto tags=debug.getOrCreateArray({MDTuple::get(module.getContext(),{
          MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),"arg:trusted")})});
      for(unsigned i=0;i<call->arg_size();++i)
        debug.createParameterVariable(scope,"argument_"+std::to_string(i),i+1,file,1,
            cast<DIType>(signature->getTypeArray()[i+1]),true,DINode::FlagZero,
            call->getArgOperand(i)->getType()->isPointerTy() ? tags:nullptr);
      IRBuilder<> builder(BasicBlock::Create(module.getContext(),"entry",forward));
      builder.SetCurrentDebugLocation(DILocation::get(module.getContext(),1,0,scope));
      SmallVector<Value *,5> arguments;for(Argument &argument:forward->args())arguments.push_back(&argument);
      auto *next=builder.CreateCall(native,arguments);next->setCallingConv(native->getCallingConv());
      next->setAttributes(call->getAttributes());next->setMetadata("ebpfos.native.entry",record);
      if(call->getType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(next);
      variants.push_back({call->getAttributes(),forward});
    }
    call->setCalledFunction(forward);call->setMetadata("ebpfos.native.entry",nullptr);++changed;
  }
  if(descriptionsBuilder)descriptionsBuilder->finalize();return changed;
}
} // namespace ebpfos::native_set
