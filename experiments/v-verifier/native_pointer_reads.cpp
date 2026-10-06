// SPDX-License-Identifier: GPL-2.0-only
// Trial: recover pointer fields through the stock readonly cast, never trust.
#define llvmGetPassPluginInfo ebpfosTypeAnalysisPluginInfo
#include "../../tools/componentizer/btf_type_pass.cpp"
#undef llvmGetPassPluginInfo
#include "llvm/IR/IRBuilder.h"
namespace {
static const btf_type *readonlyPrototype(ImageTypes &types) {
  auto ids=types.image.find(BTF_KIND_FUNC,"bpf_rdonly_cast");
  if(ids.size()!=1)return nullptr;
  auto *proto=types.image.type(types.image.type(ids[0])->type);
  if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=2)return nullptr;
  for(unsigned id=1;id<btf__type_cnt(types.image.data);++id) {
    auto *tag=types.image.type(id);
    if(!btf_is_decl_tag(tag) || tag->type!=ids[0])continue;
    if(btf_kflag(tag) || btf_decl_tag(tag)->component_idx!=-1 ||
        (types.image.name(id)!="bpf_kfunc" && types.image.name(id)!="bpf_fastcall"))return nullptr;
  }
  auto voidPointer=[&](unsigned id) {
    // Do not erase pointer type tags while deciding the helper ABI.
    auto *type=types.image.type(types.image.strip(id,false));
    return type && btf_is_ptr(type) && !types.image.strip(type->type,false);
  };
  auto *integer=types.image.type(types.image.strip(btf_params(proto)[1].type,false));
  return voidPointer(proto->type) && voidPointer(btf_params(proto)[0].type) &&
      integer && btf_is_int(integer) && integer->size==4 &&
      btf_int_bits(integer)==32 && !btf_int_offset(integer) && !btf_int_encoding(integer) ? proto : nullptr;
}
struct PointerOrigin {Value *base;unsigned target;int64_t offset;};
static std::optional<PointerOrigin> pointerOrigin(ImageTypes &types,Value *value,
    const DenseMap<LoadInst *,unsigned> &reads,SmallPtrSet<Value *,16> seen={}) {
  if(!value || !types.addressValue(value->getType()) || !seen.insert(value).second)return std::nullopt;
  if(auto *load=dyn_cast<LoadInst>(value)) {
    auto found=reads.find(load);
    if(found!=reads.end())return PointerOrigin{load,found->second,0};
    return std::nullopt;
  }
  // A join carries a native pointer-field type only when every incoming
  // path proves the same complete record at its base. Unknown/null inputs,
  // offsets into records and recursive joins are left to later analysis.
  if(isa<PHINode>(value) || isa<SelectInst>(value)) {
    SmallVector<Value *,4> inputs;
    if(auto *phi=dyn_cast<PHINode>(value))for(Value *input:phi->incoming_values())inputs.push_back(input);
    else {auto *select=cast<SelectInst>(value);inputs={select->getTrueValue(),select->getFalseValue()};}
    std::optional<unsigned> target;
    for(Value *input:inputs) {
      auto origin=pointerOrigin(types,input,reads,seen);
      if(!origin || origin->offset || (target && *target!=origin->target))return std::nullopt;
      target=origin->target;
    }
    if(!target)return std::nullopt;
    return PointerOrigin{value,*target,0};
  }
  auto *operation=dyn_cast<Operator>(value);if(!operation)return std::nullopt;
  auto origin=pointerOrigin(types,operation->getOperand(0),reads,seen);if(!origin)return std::nullopt;
  int64_t next;
  if(auto *gep=dyn_cast<GEPOperator>(value)) {
    APInt offset(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if(!gep->accumulateConstantOffset(types.layout,offset) || !offset.isSignedIntN(64) ||
        __builtin_add_overflow(origin->offset,offset.getSExtValue(),&next))return std::nullopt;
    origin->offset=next;return origin;
  }
  if(operation->getOpcode()==Instruction::PtrToInt || operation->getOpcode()==Instruction::IntToPtr ||
      operation->getOpcode()==Instruction::BitCast)return origin;
  auto *constant=operation->getNumOperands()==2 ? dyn_cast<ConstantInt>(operation->getOperand(1)) : nullptr;
  if(!constant || !constant->getValue().isSignedIntN(64))return std::nullopt;
  bool overflow=true;
  if(operation->getOpcode()==Instruction::Add)overflow=__builtin_add_overflow(origin->offset,constant->getSExtValue(),&next);
  if(operation->getOpcode()==Instruction::Sub)overflow=__builtin_sub_overflow(origin->offset,constant->getSExtValue(),&next);
  if(overflow)return std::nullopt;origin->offset=next;return origin;
}
static std::optional<Address> derivedAddress(ImageTypes &types,Instruction &instruction,
                                             const DenseMap<Value *,Address> &facts) {
  auto copy=[&](Value *value) {return constantAddress(types,value,facts);};
  if(isa<PHINode>(instruction) || isa<SelectInst>(instruction)) {
    SmallVector<Value *,4> inputs;
    if(auto *phi=dyn_cast<PHINode>(&instruction))for(Value *input:phi->incoming_values())inputs.push_back(input);
    else {auto *select=cast<SelectInst>(&instruction);inputs={select->getTrueValue(),select->getFalseValue()};}
    std::optional<Address> result;
    for(Value *input:inputs) {
      auto fact=copy(input);
      if(!fact || (result && *result!=*fact))return std::nullopt;
      result=fact;
    }
    return result;
  } else if(auto *gep=dyn_cast<GetElementPtrInst>(&instruction)) {
    APInt offset(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if(!gep->accumulateConstantOffset(types.layout,offset) || !offset.isSignedIntN(64))return std::nullopt;
    auto fact=copy(gep->getPointerOperand());int64_t next;
    if(fact && !__builtin_add_overflow(fact->offset,offset.getSExtValue(),&next)) {fact->offset=next;return fact;}
  } else if(auto *cast=dyn_cast<CastInst>(&instruction)) {
    if((isa<PtrToIntInst>(cast) || isa<IntToPtrInst>(cast) || isa<BitCastInst>(cast)) &&
        types.addressValue(cast->getOperand(0)->getType()))return copy(cast->getOperand(0));
  } else if(auto *binary=dyn_cast<BinaryOperator>(&instruction)) {
    auto *constant=dyn_cast<ConstantInt>(binary->getOperand(1));
    if(!constant || !constant->getValue().isSignedIntN(64))return std::nullopt;
    auto fact=copy(binary->getOperand(0));int64_t next;
    if(!fact)return std::nullopt;
    bool overflow=true;
    if(binary->getOpcode()==Instruction::Add)overflow=__builtin_add_overflow(fact->offset,constant->getSExtValue(),&next);
    if(binary->getOpcode()==Instruction::Sub)overflow=__builtin_sub_overflow(fact->offset,constant->getSExtValue(),&next);
    if(!overflow) {fact->offset=next;return fact;}
  }
  return std::nullopt;
}
struct NativePointerReads : PassInfoMixin<NativePointerReads> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("ebpfos-btf-native-pointer-reads requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());auto &context=module.getContext();
    const auto *proto=readonlyPrototype(types);
    auto *pointer=PointerType::get(context,0);
    auto *signature=FunctionType::get(pointer,{pointer,Type::getInt32Ty(context)},false);
    auto *callee=module.getFunction("bpf_rdonly_cast");
    if(callee && (!callee->isDeclaration() || callee->getFunctionType()!=signature ||
        !callee->hasExternalLinkage() || callee->hasFnAttribute(Attribute::NoReturn) ||
        callee->getSection()!=".ksyms" || callee->getCallingConv()!=CallingConv::C))proto=nullptr;
    DenseMap<GlobalVariable *,Address> globals;nativeStorageRoots(module,types,globals);
    for(GlobalVariable &global:module.globals()) {
      if(!global.isDeclaration() || !global.hasExternalLinkage() || global.getSection()!=".ksyms" ||
          global.getAddressSpace()!=0 || !global.getValueType()->isPointerTy())continue;
      auto ids=types.image.find(BTF_KIND_VAR,global.getName());
      if(ids.size()!=1 || types.declarationTags.count(ids[0]))continue;
      unsigned id=types.image.type(ids[0])->type;
      SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
      if(descriptions.empty() || !matches(types,global.getValueType(),id))continue;
      bool exact=true;
      for(auto *description:descriptions)exact &= types.describesParameter(id,description->getVariable()->getType());
      if(exact)globals[&global]={id,0};
    }
    unsigned reads=0;SmallPtrSet<LoadInst *,16> atomic;DIBuilder debug(module,true);
    if(proto)for(Function &function:module) {
      if(function.isDeclaration())continue;
      DenseMap<Value *,Address> facts;
      for(auto &global:globals)facts[global.first]=global.second;
      for(Instruction &instruction:instructions(function))
        if(auto fact=nativeProducedPointer(types,instruction))facts[&instruction]=*fact;
        else if(auto fact=nativePerCpuStorage(types,instruction,facts))facts[&instruction]=*fact;
      // A compiler adapter's inherited scope does not identify its native ABI.
      auto ids=types.image.find(BTF_KIND_FUNC,function.getName());
      auto *native=ids.size()==1 ? types.image.type(types.image.type(ids[0])->type) : nullptr;
      auto *scope=function.getSubprogram();
      if(matches(types,function,native) && scope && scope->getName()==function.getName() && scope->getType()) {
        auto args=scope->getType()->getTypeArray();
        if(args.size()==function.arg_size()+1)for(Argument &arg:function.args()) {
          unsigned id=btf_params(native)[arg.getArgNo()].type;
          if(types.describesParameter(id,dyn_cast_or_null<DIType>(args[arg.getArgNo()+1])))
            if(auto fact=types.pointer(id,arg.getType()))facts[&arg]=*fact;
        }
      }
      SmallVector<std::pair<LoadInst *,unsigned>,16> candidates;
      bool progress=true;
      while(progress) {
        progress=false;
        for(Instruction &instruction:instructions(function)) {
          if(!types.addressValue(instruction.getType()) || facts.count(&instruction))continue;
          std::optional<Address> fact;
          if(auto *load=dyn_cast<LoadInst>(&instruction)) {
            if(load->isAtomic()) {atomic.insert(load);continue;}
            auto address=constantAddress(types,load->getPointerOperand(),facts);
            if(address)if(auto field=types.field(address->object,address->offset,
                types.layout.getPointerSize(0))) {
              // TYPE_TAG contracts are not a license to cast their pointer.
              auto *type=types.image.type(types.image.strip(*field,false));
              if(type && btf_is_ptr(type)) {
                unsigned target=types.image.strip(type->type,false);
                auto *record=types.image.type(target);
                if(record && btf_is_struct(record) && record->size) {
                  fact=Address{target,0};candidates.push_back({load,target});
                }
              }
            }
          } else if(auto *call=dyn_cast<CallInst>(&instruction)) {
            auto *target=call->getCalledFunction();
            auto *p=target ? prototype(types,*target) : nullptr;
            if(target && target->isDeclaration() && target->getSection()==".ksyms" && matches(types,*target,p))
              fact=types.pointer(p->type,call->getType());
          } else fact=derivedAddress(types,instruction,facts);
          if(!fact)continue;
          facts[&instruction]=*fact;progress=true;
        }
      }
      DenseMap<LoadInst *,unsigned> pointerReads;
      for(auto [load,target]:candidates)pointerReads[load]=target;
      SmallVector<LoadInst *,16> accesses;
      for(Instruction &instruction:instructions(function))
        if(auto *load=dyn_cast<LoadInst>(&instruction))accesses.push_back(load);
      for(LoadInst *load:accesses) {
        if(load->isAtomic() || !(load->getType()->isIntegerTy() || load->getType()->isPointerTy()))continue;
        auto origin=pointerOrigin(types,load->getPointerOperand(),pointerReads);
        if(!origin || origin->offset<0)continue;
        unsigned target=origin->target;
        auto size=types.layout.getTypeStoreSize(load->getType());
        if(size.isScalable() || !size.getFixedValue() || size.getFixedValue()>8 ||
            !types.field(target,origin->offset,size.getFixedValue()))continue;
        if(!callee || !callee->getSubprogram()) {
          if(!callee) {callee=Function::Create(signature,GlobalValue::ExternalLinkage,"bpf_rdonly_cast",module);callee->setSection(".ksyms");}
          auto *file=debug.createFile("matching-image-btf",".");DebugTypes imported(types,debug,file);
          SmallVector<Metadata *,4> args{imported.get(proto->type)};
          for(unsigned i=0;i<2;++i)args.push_back(imported.get(btf_params(proto)[i].type));
          if(!imported.supported)report_fatal_error("unsupported readonly cast prototype");
          callee->setSubprogram(debug.createFunction(file,callee->getName(),callee->getName(),file,0,
              debug.createSubroutineType(debug.getOrCreateTypeArray(args)),0,DINode::FlagPrototyped,DISubprogram::SPFlagOptimized));
        }
        // Keep every original comparison, return and store of the raw value.
        // PTR_UNTRUSTED is non-null in the checker; using it in a source null
        // test could fold that test. Only this dereference address is typed.
        IRBuilder<> at(load);at.SetCurrentDebugLocation(load->getDebugLoc());
        Value *input=origin->base->getType()->isPointerTy() ? origin->base : at.CreateIntToPtr(origin->base,pointer);
        Value *cast=at.CreateCall(callee,{input,at.getInt32(target)},"native.pointer");
        load->setOperand(0,at.CreateGEP(at.getInt8Ty(),cast,at.getInt64(origin->offset),"native.field"));
        errs()<<"btf_native_pointer_read\t"<<function.getName()<<'\t'<<target<<'\t'
              <<origin->offset<<'\t'<<(isa<PHINode>(origin->base) || isa<SelectInst>(origin->base) ? "join" : "field")<<'\n';
        ++reads;
      }
    }
    debug.finalize();
    if(verifyModule(module,&errs()))report_fatal_error("invalid native pointer read lowering");
    outs()<<json::Value(json::Object{{"native_pointer_reads",reads},{"cast_prototype_supported",bool(proto)},
        {"atomic_loads_skipped",unsigned(atomic.size())}})<<'\n';
    return reads ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-native-pointer-read-experiment",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if(name!="ebpfos-btf-native-pointer-reads")return false;
        passes.addPass(NativePointerReads());return true;
      });}};
}
