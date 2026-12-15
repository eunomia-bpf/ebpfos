// SPDX-License-Identifier: GPL-2.0-only
// Analyze enclosing-record read addresses without manufacturing authority.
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
struct ContainerReads : PassInfoMixin<ContainerReads> {
  PreservedAnalyses run(Module &module,ModuleAnalysisManager &) {
    const char *path=std::getenv("EBPFOS_TYPE_BTF");
    if(!path)report_fatal_error("ebpfos-btf-container-reads requires EBPFOS_TYPE_BTF");
    ImageTypes types(path,module.getDataLayout());
    auto &context=module.getContext();
    unsigned views=0,reads=0,ambiguous=0;
    struct View {Value *root;int64_t offset;unsigned parent;};
    for(Function &function:module) {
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
        SmallVector<std::pair<int64_t,unsigned>,4> matches;
        for(View candidate:candidates) {
          int64_t offset;
          if(candidate.root!=raw->root || __builtin_sub_overflow(raw->offset,candidate.offset,&offset) ||
              !types.field(candidate.parent,offset,size.getFixedValue()))continue;
          matches.emplace_back(offset,candidate.parent);
        }
        if(matches.empty())continue;
        // The same load can be described relative to a record and its
        // enclosing structure. Starting with the nearest view, require a
        // chain of exact embedded members. Equal layouts are insufficient.
        llvm::sort(matches);
        bool conflict=false;
        for(unsigned i=1;i<matches.size();++i) {
          auto [innerOffset,inner]=matches[i-1];
          auto [outerOffset,outer]=matches[i];
          if(matches[i-1]==matches[i])continue;
          auto *record=types.image.type(outer);
          if(!record || !btf_is_struct(record) ||
             types.field(outer,outerOffset-innerOffset,0)!=inner ||
             types.field(outer,outerOffset,size.getFixedValue())!=
                 types.field(inner,innerOffset,size.getFixedValue())) {
            conflict=true;break;
          }
        }
        if(conflict){++ambiguous;continue;}
        auto [selectedOffset,parent]=matches.front();
        // A source enclosing-record fact does not grant pointer authority.
        // Report the candidate without calling a native cast or replacing the
        // address. The component's idiom lowering must prove the full view.
        errs()<<"btf_container_candidate\t"<<function.getName()<<'\t'<<parent<<'\t'
              <<raw->offset-selectedOffset<<'\t'<<selectedOffset<<'\n';
        ++reads;
      }
    }
    
    outs()<<json::Value(json::Object{{"container_views",views},{"container_read_candidates",reads},
        {"ambiguous_reads",ambiguous}})<<'\n';
    return PreservedAnalyses::all();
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
