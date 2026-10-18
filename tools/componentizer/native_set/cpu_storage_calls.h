// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../btf_debug_types.h"
#include "../compiler_functions.h"
#include "../idioms/percpu_area_types.h"
#include "declarations.h"
#include "call_witness.h"
#include "bound_object_consumers.h"
#include "../btf_object_layout.h"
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
// Only an address of persistent, mutable kernel storage participates. Reading
// a pointer from that storage does not inherit its allocation or lifetime.
inline std::optional<std::pair<llvm::GlobalVariable *,uint64_t>> directGlobalStorage(
    llvm::Value *value,const llvm::DataLayout &layout) {
  using namespace llvm;
  APInt offset(64,0);
  while(auto *gep=dyn_cast<GEPOperator>(value)) {
    APInt part(64,0);bool overflow=false;
    if(gep->getPointerAddressSpace() || !gep->accumulateConstantOffset(layout,part))return {};
    offset=offset.sadd_ov(part,overflow);if(overflow)return {};
    value=gep->getPointerOperand();
  }
  auto *global=dyn_cast<GlobalVariable>(value);
  if(offset.isNegative() || !global || !global->isDeclaration() || global->isConstant() ||
      global->isThreadLocal() || global->getAddressSpace() || global->getSection()!=".ksyms")return {};
  return std::pair{global,offset.getZExtValue()};
}
inline bool persistentKernelStorage(ImageTypes &types,llvm::Value *value,unsigned target,
    const llvm::SmallPtrSetImpl<const btf_type *> &allocated,
    const StaticDataIdentities &identities) {
  return allStorageAlternatives(value,types.layout,[&](Value *base,int64_t displacement) {
  auto *global=dyn_cast<GlobalVariable>(base);
  if(displacement<0 || !global || !directGlobalStorage(base,types.layout))return false;
  uint64_t offset=displacement;
  // Share the earlier source/native extent, layout, declaration and local
  // symbol checks. A .ksyms spelling alone establishes none of those facts.
  unsigned root=boundNativeAllocation(*global,types,allocated,identities);
  if(!root)return false;
  // Match a complete record or a complete embedded record/array element,
  // preserving every qualifier and rejecting unions and pointer dereferences.
  std::set<std::pair<unsigned,uint64_t>> seen;
  auto match=[&](auto &&self,unsigned id,uint64_t at)->bool {
    if(!seen.insert({id,at}).second || types.declarationTags.count(id))return false;
    auto *record=types.image.type(id);if(!record)return false;
    if(btf_is_typedef(record))return self(self,record->type,at);
    // Native compilation units can retain distinct IDs for the same complete
    // C record. Require its exact nominal graph, including all qualifiers and
    // declaration contracts, rather than equating different shapes by name.
    if(!at && btf_is_struct(record) && record->size) {
      std::set<std::pair<unsigned,unsigned>> graph;
      if(id==target || types.image.sameGraph(id,target,graph))return true;
    }
    if(btf_is_array(record)) {
      auto *array=btf_array(record);auto bytes=btf__resolve_size(types.image.data,array->type);
      return bytes>0 && at/uint64_t(bytes)<array->nelems &&
          self(self,array->type,at%uint64_t(bytes));
    }
    if(!btf_is_struct(record) || at>=record->size)return false;
    for(unsigned i=0;i<btf_vlen(record);++i) {
      const auto &field=btf_members(record)[i];auto bit=btf_member_bit_offset(record,i);
      auto bytes=btf__resolve_size(types.image.data,field.type);
      if(!btf_member_bitfield_size(record,i) && !(bit%8) && bytes>0 && at>=bit/8 &&
          at-bit/8<uint64_t(bytes) && self(self,field.type,at-bit/8))return true;
    }
    return false;
  };
  return match(match,root,offset);
  });
}
// Keep an immutable literal operand in the outlined body. It stays the same
// allocation and native-call operand, rather than becoming a trusted formal.
inline bool readonlyLiteral(llvm::Value *value) {
  using namespace llvm;
  auto *constant=dyn_cast<Constant>(value);if(!constant)return false;
  auto *global=dyn_cast<GlobalVariable>(constant->stripPointerCasts());
  auto *array=global ? dyn_cast<ArrayType>(global->getValueType()):nullptr;
  return global && global->hasDefinitiveInitializer() && global->isConstant() &&
      !global->isThreadLocal() && !global->getAddressSpace() &&
      array && array->getNumElements() && array->getElementType()->isIntegerTy(8) &&
      (isa<ConstantDataArray>(global->getInitializer()) ||
       isa<ConstantAggregateZero>(global->getInitializer()));
}
// Compose an existing checked global argument with a permanent storage
// operand. This is not a producer fact: loaded pointers and interior values
// do not acquire the incoming argument's type, trust or lifetime. Both the
// original global entry and the outlined call keep their verifier checks.
inline bool checkedStorageArgument(llvm::Value *value,ImageTypes &types,unsigned nativeType) {
  using namespace llvm;
  auto *argument=dyn_cast<Argument>(value);if(!argument)return false;
  auto &function=*argument->getParent();auto *scope=function.getSubprogram();
  if(function.isDeclaration() || function.hasLocalLinkage() || function.isVarArg() ||
      function.hasFnAttribute("ebpfos.scalar-tail") || !scope || !scope->getType() ||
      !argument->getType()->isPointerTy() || argument->getType()->getPointerAddressSpace() ||
      argument->hasByValAttr() || argument->hasStructRetAttr() || argument->hasInAllocaAttr() ||
      argument->hasPreallocatedAttr())return false;
  auto signature=scope->getType()->getTypeArray();
  if(signature.size()!=function.arg_size()+1)return false;
  auto *source=dyn_cast_or_null<DIType>(signature[argument->getArgNo()+1]);
  if(!source || !objectParameterLayout(types,nativeType,source))return false;
  bool seen=false;
  for(DINode *node:scope->getRetainedNodes())if(auto *variable=dyn_cast<DILocalVariable>(node))
    if(variable->getScope()==scope && variable->getArg()==argument->getArgNo()+1) {
      seen=true;
      if(variable->getType()!=source || variable->getAnnotations().empty())return false;
      bool trusted=false;
      for(Metadata *annotation:variable->getAnnotations()->operands()) {
        auto *pair=dyn_cast<MDTuple>(annotation);
        auto *kind=pair && pair->getNumOperands()==2 ? dyn_cast<MDString>(pair->getOperand(0)):nullptr;
        auto *tag=kind ? dyn_cast<MDString>(pair->getOperand(1)):nullptr;
        if(!kind || kind->getString()!="btf_decl_tag" || !tag)return false;
        if(tag->getString()=="arg:trusted")trusted=true;
        else if(tag->getString()!="arg:nullable")return false;
      }
      if(!trusted)return false;
    }
  return seen;
}
// Compile the unchanged native call in a separately checked global function.
// The ordinary caller must supply the exact BTF object; the global retains its
// checked trusted input and the original native call is checked again. This
// composes existing global/kfunc contracts, without changing a verifier rule.
inline unsigned outlineStorageCalls(llvm::Module &module) {
  using namespace llvm;
  const char *imagePath=std::getenv("EBPFOS_TYPE_BTF"),*listPath=std::getenv("EBPFOS_NATIVE_SET");
  if(!imagePath || !listPath)return 0;
  SmallVector<CallInst *,8> calls;
  for(Function &function:module) {
    if(function.getName().starts_with("__ebpfos_cpu_native_") ||
        function.getName().starts_with("__ebpfos_storage_native_"))continue;
    for(Instruction &instruction:instructions(function))if(auto *call=dyn_cast<CallInst>(&instruction)) {
      bool pointer=false;
      for(Value *argument:call->args())if(argument->getType()->isPointerTy()) {
        bool object=allStorageAlternatives(argument,module.getDataLayout(),
            [&](Value *base,int64_t offset) {
          return offset>=0 && (directCpuStorage(base,module.getDataLayout()) ||
              directGlobalStorage(base,module.getDataLayout()).has_value());
        });
        pointer |= object;
      }
      if(pointer && call->getCalledFunction() && existingKoperationMetadata(*call,"ebpfos.native.entry"))
        calls.push_back(call);
    }
  }
  if(calls.empty())return 0;
  ImageTypes types(imagePath,module.getDataLayout());auto list=read(listPath);
  SmallPtrSet<const btf_type *,16> allocated;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *section=types.image.type(id);if(!btf_is_datasec(section))continue;
    auto name=types.image.name(id);if(name!=".data" && name!=".bss")continue;
    for(unsigned i=0;i<btf_vlen(section);++i)
      allocated.insert(types.image.type(btf_var_secinfos(section)[i].type));
  }
  StaticDataIdentities identities(imagePath);
  std::unique_ptr<DIBuilder> descriptionsBuilder;DIFile *file=nullptr;DICompileUnit *unit=nullptr;
  struct Variant {AttributeList attributes;Function *function;SmallVector<Value *,5> captures;};
  DenseMap<Function *,SmallVector<Variant,2>> forwarders;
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
    bool valid=true;SmallVector<Value *,5> captures(call->arg_size(),nullptr);
    SmallVector<uint64_t,5> buffers(call->arg_size(),0);
    for(auto [flag,index,name]:types.image.storageDeclTags[ids[0]])
      valid &= !flag && index==-1 && name=="bpf_kfunc";
    for(unsigned i=0;i<call->arg_size();++i) {
      StringRef formal=btf__name_by_offset(types.image.data,btf_params(proto)[i].name_off);
      if(formal.contains("__") &&
          !(i && buffers[i-1] && formal.ends_with("__sz"))) {valid=false;break;}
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
        // A native sized byte buffer is independent of a neighbouring kernel
        // object. Capture an exact positive count and describe that span on
        // the compiled forwarder; every caller must supply writable memory.
        // Keep qualified pointers, dynamic counts and other native contracts
        // outside this rule. No field pointer becomes a storage capability.
        if(i+1<call->arg_size() && StringRef(btf__name_by_offset(types.image.data,
              btf_params(proto)[i+1].name_off)).ends_with("__sz")) {
          auto *count=dyn_cast<ConstantInt>(call->getArgOperand(i+1));
          auto *countType=types.image.type(types.image.strip(btf_params(proto)[i+1].type,false));
          valid &= physical->isPointerTy() && !physical->getPointerAddressSpace() &&
              type && btf_is_ptr(type) && (!target || (record && btf_is_int(record))) &&
              count && !count->isZero() && count->getValue().ule(INT32_MAX) &&
              countType && btf_is_int(countType) && countType->size*8==count->getBitWidth();
          if(!valid)break;
          buffers[i]=count->getZExtValue();captures[i+1]=count;continue;
        }
        // Keep a source NULL constant at the native call. Capturing it
        // supplies no object, non-null or lifetime fact; the original native
        // prototype still checks this literal in the independently verified
        // forwarder. Sized buffers above retain their caller span checks.
        if(physical->isPointerTy() && !physical->getPointerAddressSpace() &&
            type && btf_is_ptr(type) && isa<ConstantPointerNull>(call->getArgOperand(i))) {
          captures[i]=call->getArgOperand(i);continue;
        }
        if(readonlyLiteral(call->getArgOperand(i))) {
          auto *scalar=record && btf_is_const(record) ? types.image.type(record->type):nullptr;
          valid &= physical->isPointerTy() && !physical->getPointerAddressSpace() &&
              scalar && btf_is_int(scalar) && scalar->size==1;
          captures[i]=call->getArgOperand(i);continue;
        }
        valid &= physical->isPointerTy() && !physical->getPointerAddressSpace() && record &&
            btf_is_struct(record) && record->size;
        if(valid && !directCpuStorage(call->getArgOperand(i),module.getDataLayout()))
          valid &= persistentKernelStorage(types,call->getArgOperand(i),target,allocated,identities) ||
              checkedStorageArgument(call->getArgOperand(i),types,btf_params(proto)[i].type);
      }
    }
    if(!valid)continue;
    auto &variants=forwarders[native];Function *forward=nullptr;
    // Call-site attributes can express different facts even for one native
    // target. Never apply one caller's alignment, memory or value promises
    // to another caller through a shared compiled body.
    for(auto &variant:variants)
      if(variant.attributes==call->getAttributes() && variant.captures==captures)
        {forward=variant.function;break;}
    if(!forward) {
      bool cpuOnly=true;
      for(Value *argument:call->args())if(argument->getType()->isPointerTy())
        cpuOnly &= directCpuStorage(argument,module.getDataLayout());
      std::string name=(cpuOnly ? "__ebpfos_cpu_native_":"__ebpfos_storage_native_")+native->getName().str();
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
      SmallVector<Type *,5> parameters;SmallVector<Metadata *,6> parameterDescriptions{signature->getTypeArray()[0]};
      for(unsigned i=0;i<call->arg_size();++i)if(!captures[i]) {
        parameters.push_back(call->getArgOperand(i)->getType());
        DIType *parameter=cast<DIType>(signature->getTypeArray()[i+1]);
        if(buffers[i]) {
          auto *byte=debug.createBasicType("unsigned char",8,dwarf::DW_ATE_unsigned_char);
          auto *array=debug.createArrayType(buffers[i]*8,8,byte,
              debug.getOrCreateArray({debug.getOrCreateSubrange(0,buffers[i])}));
          parameter=debug.createPointerType(array,64);
        }
        parameterDescriptions.push_back(parameter);
      }
      bool captured=llvm::any_of(captures,[](Value *value){return value;});
      if(captured)signature=debug.createSubroutineType(debug.getOrCreateTypeArray(parameterDescriptions));
      if(!unit)unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"CPU storage calls",true,"",0);
      forward=Function::Create(FunctionType::get(call->getType(),parameters,false),GlobalValue::ExternalLinkage,name,module);
      forward->setCallingConv(native->getCallingConv());forward->setSection(".text");
      forward->addFnAttr(Attribute::NoInline);
      forward->addFnAttr(ebpfos::UnitLocalFunction);
      auto *scope=debug.createFunction(file,name,name,file,1,signature,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);
      scope->replaceUnit(unit);forward->setSubprogram(scope);
      auto tags=debug.getOrCreateArray({MDTuple::get(module.getContext(),{
          MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),"arg:trusted")})});
      auto bufferTags=debug.getOrCreateArray({MDTuple::get(module.getContext(),{
          MDString::get(module.getContext(),"btf_decl_tag"),MDString::get(module.getContext(),"arg:nonnull")})});
      for(unsigned i=0,argument=0;i<call->arg_size();++i)if(!captures[i]) {
        debug.createParameterVariable(scope,"argument_"+std::to_string(argument),argument+1,file,1,
            cast<DIType>(signature->getTypeArray()[argument+1]),true,DINode::FlagZero,
            buffers[i] ? bufferTags:(parameters[argument]->isPointerTy() ? tags:nullptr));
        ++argument;
      }
      IRBuilder<> builder(BasicBlock::Create(module.getContext(),"entry",forward));
      builder.SetCurrentDebugLocation(DILocation::get(module.getContext(),1,0,scope));
      SmallVector<Value *,5> arguments;unsigned argument=0;
      for(Value *capture:captures)arguments.push_back(capture ? capture:forward->getArg(argument++));
      auto *next=builder.CreateCall(native,arguments);next->setCallingConv(native->getCallingConv());
      next->setAttributes(call->getAttributes());markNativeCall(*next,record);
      if(call->getType()->isVoidTy())builder.CreateRetVoid();else builder.CreateRet(next);
      variants.push_back({call->getAttributes(),forward,captures});
    }
    if(llvm::any_of(captures,[](Value *value){return value;})) {
      SmallVector<Value *,5> arguments;SmallVector<AttributeSet,5> attributes;
      for(unsigned i=0;i<call->arg_size();++i)if(!captures[i]) {
        arguments.push_back(call->getArgOperand(i));attributes.push_back(call->getAttributes().getParamAttrs(i));
      }
      auto *next=CallInst::Create(forward->getFunctionType(),forward,arguments,"",call);
      next->takeName(call);next->setCallingConv(call->getCallingConv());
      next->setTailCallKind(call->getTailCallKind());next->copyMetadata(*call);
      next->setAttributes(AttributeList::get(module.getContext(),
          call->getAttributes().getFnAttrs().removeAttribute(module.getContext(),Attribute::Memory),
          call->getAttributes().getRetAttrs(),attributes));
      markNativeCall(*next,nullptr);call->replaceAllUsesWith(next);call->eraseFromParent();
    } else {call->setCalledFunction(forward);markNativeCall(*call,nullptr);}
    ++changed;
  }
  if(descriptionsBuilder)descriptionsBuilder->finalize();return changed;
}
} // namespace ebpfos::native_set
