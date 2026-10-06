// SPDX-License-Identifier: GPL-2.0-only
// Recover enclosing-record read addresses without modifying raw pointer uses.
#define llvmGetPassPluginInfo ebpfosContainerTypeAnalysisPluginInfo
#include "btf_type_pass.cpp"
#undef llvmGetPassPluginInfo
#include "llvm/IR/IRBuilder.h"

namespace {
// Unions retain embedded record storage. Follow record members,
// never pointer alternatives, array elements or bitfield storage.
static bool embedded(ImageTypes &types,unsigned parent,unsigned child,int64_t offset,
                     std::set<unsigned> seen={}) {
  parent=types.image.strip(parent);child=types.image.strip(child);
  auto *record=types.image.type(parent);
  if(offset<0 || !record || !(btf_is_struct(record) || btf_is_union(record)) || !seen.insert(parent).second)return false;
  for(unsigned i=0;i<btf_vlen(record);++i) {
    if(btf_member_bitfield_size(record,i))continue;
    unsigned bits=btf_member_bit_offset(record,i);
    if(bits%8 || int64_t(bits/8)>offset)continue;
    unsigned member=types.image.strip(btf_members(record)[i].type);
    auto *type=types.image.type(member);
    if(!type || !(btf_is_struct(type) || btf_is_union(type)))continue;
    int64_t delta=offset-bits/8;
    std::set<std::pair<unsigned,unsigned>> pairs;
    if(!delta && types.sameStorage(member,child,pairs))return true;
    if(delta<int64_t(type->size) && embedded(types,member,child,delta,seen))return true;
  }
  return false;
}
struct RawAddress {Value *root;int64_t offset;};
static std::optional<RawAddress> rawAddress(ImageTypes &types,Value *value,
                                           SmallPtrSet<Value *,16> seen={}) {
  if(!value || !types.addressValue(value->getType()) || !seen.insert(value).second)return std::nullopt;
  // Address identity, rather than equal pointee types, carries an enclosing
  // view across aliases such as loop-exit PHIs. Keep an unresolved join as
  // its own root when paths differ or recurse; never drop a nullable edge.
  if(isa<PHINode>(value) || isa<SelectInst>(value)) {
    SmallVector<Value *,8> inputs;
    if(auto *phi=dyn_cast<PHINode>(value))for(Value *input:phi->incoming_values())inputs.push_back(input);
    else {auto *select=cast<SelectInst>(value);inputs={select->getTrueValue(),select->getFalseValue()};}
    std::optional<RawAddress> common;
    for(Value *input:inputs) {
      auto next=rawAddress(types,input,seen);
      if(!next || (common && (common->root!=next->root || common->offset!=next->offset)))
        return RawAddress{value,0};
      common=next;
    }
    return common ? common : std::optional<RawAddress>({value,0});
  }
  auto *op=dyn_cast<Operator>(value);
  if(!op)return RawAddress{value,0};
  if(op->getOpcode()!=Instruction::GetElementPtr && op->getOpcode()!=Instruction::PtrToInt &&
      op->getOpcode()!=Instruction::IntToPtr && op->getOpcode()!=Instruction::BitCast &&
      op->getOpcode()!=Instruction::Add && op->getOpcode()!=Instruction::Sub)return RawAddress{value,0};
  auto base=rawAddress(types,op->getOperand(0),seen);if(!base)return std::nullopt;
  int64_t delta=0,next;
  if(auto *gep=dyn_cast<GEPOperator>(value)) {
    APInt bytes(types.layout.getIndexSizeInBits(gep->getPointerAddressSpace()),0);
    if(!gep->accumulateConstantOffset(types.layout,bytes) || !bytes.isSignedIntN(64))return std::nullopt;
    delta=bytes.getSExtValue();
  } else if(op->getOpcode()==Instruction::Add || op->getOpcode()==Instruction::Sub) {
    auto *constant=dyn_cast<ConstantInt>(op->getOperand(1));
    if(!constant || !constant->getValue().isSignedIntN(64))return std::nullopt;
    delta=constant->getSExtValue();
    if(op->getOpcode()==Instruction::Sub && __builtin_sub_overflow(int64_t(0),delta,&delta))return std::nullopt;
  }
  if(__builtin_add_overflow(base->offset,delta,&next))return std::nullopt;
  base->offset=next;return base;
}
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
    auto *type=types.image.type(types.image.strip(id,false));
    return type && btf_is_ptr(type) && !types.image.strip(type->type,false);
  };
  auto *integer=types.image.type(types.image.strip(btf_params(proto)[1].type,false));
  return voidPointer(proto->type) && voidPointer(btf_params(proto)[0].type) &&
      integer && btf_is_int(integer) && integer->size==4 && btf_int_bits(integer)==32 &&
      !btf_int_offset(integer) && !btf_int_encoding(integer) ? proto : nullptr;
}
struct ContainerReads : PassInfoMixin<ContainerReads> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("ebpfos-btf-container-reads requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    auto *proto=readonlyPrototype(types);auto &context=module.getContext();
    auto *pointer=PointerType::get(context,0);
    auto *signature=FunctionType::get(pointer,{pointer,Type::getInt32Ty(context)},false);
    auto *callee=module.getFunction("bpf_rdonly_cast");
    if(callee && (!callee->isDeclaration() || callee->getFunctionType()!=signature ||
        !callee->hasExternalLinkage() || callee->hasFnAttribute(Attribute::NoReturn) ||
        callee->getSection()!=".ksyms" || callee->getCallingConv()!=CallingConv::C))proto=nullptr;
    DIBuilder debug(module,true);unsigned views=0,reads=0,ambiguous=0;
    struct View {Value *root;int64_t offset;unsigned parent;};
    if(proto)for(Function &function:module) {
      if(function.isDeclaration())continue;
      DenseMap<Value *,Address> facts;
      auto *native=prototype(types,function);
      if(matches(types,function,native))for(Argument &arg:function.args())
        if(auto fact=types.pointer(btf_params(native)[arg.getArgNo()].type,arg.getType()))facts[&arg]=*fact;
      for(Instruction &instruction:instructions(function)) {
        auto *node=instruction.getMetadata("ebpfos.btf.pointee");
        if(!node || node->getNumOperands()!=2)continue;
        auto *id=mdconst::dyn_extract<ConstantInt>(node->getOperand(0));
        auto *offset=mdconst::dyn_extract<ConstantInt>(node->getOperand(1));
        if(id && offset && id->getValue().isIntN(32) && offset->getValue().isSignedIntN(64))
          facts[&instruction]={unsigned(id->getZExtValue()),offset->getSExtValue()};
      }
      SmallVector<View,8> candidates;
      for(Instruction &instruction:instructions(function)) {
        auto *description=dyn_cast<DbgValueInst>(&instruction);
        if(!description || description->getNumVariableLocationOps()!=1)continue;
        // An inlined callee's source parameter is a local view in this
        // definition, not its native entry argument. LLVM can retain a
        // container conversion only in that parameter's debug expression.
        // The current definition's own parameter descriptions still cannot
        // supply an enclosing allocation contract.
        if(description->getVariable()->getArg() &&
            (!description->getDebugLoc() || !description->getDebugLoc()->getInlinedAt() ||
             description->getVariable()->getScope()->getSubprogram()==function.getSubprogram()))continue;
        // Optimization can keep a container view solely as a debug value
        // with a constant address expression. Use LLVM's offset decoder;
        // dereferences, fragments and nonconstant expressions are excluded.
        SmallVector<uint64_t,8> operations(description->getExpression()->getElements());
        if(!operations.empty() && operations.back()==dwarf::DW_OP_stack_value)operations.pop_back();
        auto *expression=DIExpression::get(context,operations);int64_t adjustment=0;
        if(!expression->isValid() || !expression->extractIfOffset(adjustment))continue;
        unsigned parent=types.enclosingRecord(description->getVariable()->getType());
        auto raw=rawAddress(types,description->getValue());
        if(!parent || !raw || isa<Constant>(raw->root))continue;
        if(__builtin_add_overflow(raw->offset,adjustment,&raw->offset))continue;
        auto found=facts.find(raw->root);if(found==facts.end())continue;
        int64_t offset;
        if(__builtin_add_overflow(found->second.offset,raw->offset,&offset) ||
            offset>0 || offset==INT64_MIN ||
            !embedded(types,parent,found->second.object,-offset))continue;
        candidates.push_back({raw->root,raw->offset,parent});
        ++views;
      }
      SmallVector<LoadInst *,16> loads;
      for(Instruction &instruction:instructions(function))
        if(auto *load=dyn_cast<LoadInst>(&instruction))loads.push_back(load);
      for(LoadInst *load:loads) {
        if(load->isAtomic() || !(load->getType()->isIntegerTy() || load->getType()->isPointerTy()) ||
            load->getPointerAddressSpace()!=0)continue;
        auto raw=rawAddress(types,load->getPointerOperand());if(!raw)continue;
        auto size=types.layout.getTypeStoreSize(load->getType());
        if(size.isScalable() || !size.getFixedValue() || size.getFixedValue()>8)continue;
        auto rootFact=facts.find(raw->root);int64_t nativeOffset;
        if(rootFact!=facts.end() &&
            !__builtin_add_overflow(rootFact->second.offset,raw->offset,&nativeOffset) &&
            types.field(rootFact->second.object,nativeOffset,size.getFixedValue()))continue;
        std::optional<View> selected;int64_t selectedOffset=0;bool conflict=false;
        for(View candidate:candidates) {
          int64_t offset;
          if(candidate.root!=raw->root || __builtin_sub_overflow(raw->offset,candidate.offset,&offset) ||
              !types.field(candidate.parent,offset,size.getFixedValue()))continue;
          if(selected && (selected->parent!=candidate.parent || selected->offset!=candidate.offset)) {
            conflict=true;break;
          }
          selected=candidate;selectedOffset=offset;
        }
        if(conflict){++ambiguous;continue;}
        if(!selected)continue;
        if(!callee || !callee->getSubprogram()) {
          if(!callee) {
            callee=Function::Create(signature,GlobalValue::ExternalLinkage,"bpf_rdonly_cast",module);
            callee->setSection(".ksyms");
          }
          auto *file=debug.createFile("matching-image-btf",".");DebugTypes imported(types,debug,file);
          SmallVector<Metadata *,4> parameters{imported.get(proto->type)};
          for(unsigned i=0;i<2;++i)parameters.push_back(imported.get(btf_params(proto)[i].type));
          if(!imported.supported)report_fatal_error("unsupported readonly cast prototype");
          callee->setSubprogram(debug.createFunction(file,callee->getName(),callee->getName(),file,0,
              debug.createSubroutineType(debug.getOrCreateTypeArray(parameters)),0,
              DINode::FlagPrototyped,DISubprogram::SPFlagOptimized));
        }
        IRBuilder<> at(load);at.SetCurrentDebugLocation(load->getDebugLoc());
        Value *base=selected->root;
        if(!base->getType()->isPointerTy())base=at.CreateIntToPtr(base,pointer);
        base=at.CreateGEP(at.getInt8Ty(),base,at.getInt64(selected->offset),"container.base");
        Value *typed=at.CreateCall(callee,{base,at.getInt32(selected->parent)},"container.readonly");
        load->setOperand(0,at.CreateGEP(at.getInt8Ty(),typed,at.getInt64(selectedOffset),"container.field"));
        errs()<<"btf_container_read\t"<<function.getName()<<'\t'<<selected->parent<<'\t'
              <<selected->offset<<'\t'<<selectedOffset<<'\n';
        ++reads;
      }
    }
    debug.finalize();
    if(verifyModule(module,&errs()))report_fatal_error("invalid enclosing-record read lowering");
    outs()<<json::Value(json::Object{{"container_views",views},{"container_reads",reads},
        {"ambiguous_reads",ambiguous},{"cast_prototype_supported",bool(proto)}})<<'\n';
    return reads ? PreservedAnalyses::none() : PreservedAnalyses::all();
  }
};
}
extern "C" LLVM_ATTRIBUTE_WEAK PassPluginLibraryInfo llvmGetPassPluginInfo() {
  return {LLVM_PLUGIN_API_VERSION,"ebpfos-btf-container-reads",LLVM_VERSION_STRING,
    [](PassBuilder &builder) {builder.registerPipelineParsingCallback(
      [](StringRef name,ModulePassManager &passes,ArrayRef<PassBuilder::PipelineElement>) {
        if(name!="ebpfos-btf-container-reads")return false;
        passes.addPass(ContainerReads());return true;
      });}};
}
