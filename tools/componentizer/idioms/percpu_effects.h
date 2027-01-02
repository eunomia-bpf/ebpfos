// SPDX-License-Identifier: GPL-2.0-only OR MIT
#pragma once
#include "percpu_address.h"
#include "percpu_selection.h"
#include "../plan/koperation_emitter.h"
#include "../plan/koperation_binding.h"
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/ADT/SmallVector.h"
#include "llvm/ADT/STLExtras.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/GlobalAlias.h"
#include "llvm/IR/Operator.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Support/ModRef.h"
#include <functional>
#include <memory>

namespace x86_effects {
using namespace llvm;
enum class CpuAccess { Read, Write, LockedRmw, LocalRmw };

// The area operand is the actual destination capability. Keep its original
// source variable separately for callback-effect discovery; it supplies no
// selected-pointer, field-write or stored-value authority.
inline void retainCpuEffectSource(CallInst &call,GlobalVariable &source,uint64_t offset) {
  if (!cpuAreaBound(source))return;
  // SimplifyCFG merges identical calls while discarding unknown metadata.
  // Equal call attributes retain the source coordinate through that merge,
  // just as the operation ID and payload already do.
  if (cpuAreaSymbolic(source)) {
    call.addFnAttr(Attribute::get(call.getContext(),"ebpfos.koperation.percpu-source.name",source.getName()));
    call.addFnAttr(Attribute::get(call.getContext(),"ebpfos.koperation.percpu-source.offset",std::to_string(offset)));
  }
  call.setMetadata("ebpfos.koperation.percpu-source",MDNode::get(call.getContext(),{
      cpuAreaSymbolic(source) ? static_cast<Metadata *>(MDString::get(call.getContext(),source.getName())) :
      ValueAsMetadata::get(&source),ConstantAsMetadata::get(
          ConstantInt::get(Type::getInt64Ty(call.getContext()),offset))}));
}

// External template handle only: no bytes are allocated or moved. The local
// BTF names the struct; libbpf resolves its actual kernel VAR/type. Bounds and
// walked field types come from that kernel BTF, never this declaration shell.
inline GlobalVariable *cpuTemplate(GlobalVariable &source) {
  if (!cpuAreaBound(source))return &source;
  auto &module=*source.getParent();auto &context=module.getContext();
  if (auto *root=module.getGlobalVariable("__percpu_area",true))
    return root->getMetadata("ebpfos.percpu.area.root") ? root:nullptr;
  auto *record=StructType::create(context,"__percpu_layout");
  record->setBody({},false);
  auto *root=new GlobalVariable(module,record,false,GlobalValue::ExternalLinkage,
                               nullptr,"__percpu_area");
  root->setSection(".ksyms");
  root->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),cpuAreaNumber(source,0))),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),cpuAreaNumber(source,1)))}));
  root->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,
      cpuAreaSymbolic(source) ? static_cast<Metadata *>(MDString::get(context,"__percpu_layout")) :
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),cpuAreaNumber(source,3)))));
  SmallVector<DIGlobalVariableExpression *,2> descriptions;source.getDebugInfo(descriptions);
  if (descriptions.empty()) { root->eraseFromParent();return nullptr; }
  auto *v=descriptions.front()->getVariable();
  DIBuilder debug(module,true);
  auto *type=debug.createStructType(v->getScope(),"__percpu_layout",v->getFile(),0,
      uint64_t(cpuAreaNumber(source,3))*8,64,DINode::FlagZero,nullptr,debug.getOrCreateArray({}));
  root->addDebugInfo(debug.createGlobalVariableExpression(v->getScope(),root->getName(),
      root->getName(),v->getFile(),0,type,false,false,debug.createExpression()));
  debug.finalize();return root;
}

inline bool exposeCpuSymbol(GlobalVariable &global) {
  if (global.getSection()==".ksyms")return true;
  SmallVector<GlobalAlias *,4> aliases;
  for (GlobalAlias &alias:global.getParent()->aliases())
    if (alias.getAliaseeObject()==&global) aliases.push_back(&alias);
  // A replaceable symbol may denote another allocation in the linked image.
  // Keep that source intact until its binding is known; do not guess an alias.
  if (!aliases.empty() && (global.isInterposable() ||
      llvm::any_of(aliases,[](GlobalAlias *alias){return alias->isInterposable();})))
    return false;
  ebpfos::retainCpuInitializer(global);
  for (GlobalAlias *alias:aliases) {
    // Preserve the exact address expression, including offsets and chains.
    // Separate imported globals would let LLVM assume distinct allocations.
    alias->replaceAllUsesWith(alias->getAliasee());alias->eraseFromParent();
  }
  global.setInitializer(nullptr);
  global.setLinkage(GlobalValue::ExternalLinkage);
  global.setVisibility(GlobalValue::DefaultVisibility);
  global.setSection(".ksyms");
  SmallVector<DIGlobalVariableExpression *,2> descriptions;global.getDebugInfo(descriptions);
  global.eraseMetadata(LLVMContext::MD_dbg);
  DIBuilder debug(*global.getParent(),true);
  for (auto *description:descriptions) {
    auto *v=description->getVariable();
    global.addDebugInfo(debug.createGlobalVariableExpression(v->getScope(),v->getName(),
        v->getLinkageName(),v->getFile(),v->getLine(),v->getType(),false,false,
        description->getExpression(),nullptr,nullptr,v->getAlignInBits()));
  }
  debug.finalize();return true;
}

// After GS instructions have consumed their source operands, ordinary address
// expressions must still name Linux's section, not a private BPF data map.
// This is only a template address: adding a loaded scalar CPU delta does not
// acquire a selected-object, non-null or lifetime capability.
inline unsigned exposeCpuTemplateAddresses(Module &module) {
  SmallVector<GlobalVariable *,16> sources;
  for (auto &global:module.globals())
    if (cpuAreaBound(global) && !global.use_empty())sources.push_back(&global);
  unsigned changed=0;
  for (auto *source:sources) {
    if (!source->getMetadata("ebpfos.percpu.symbol") ||
        source->getAddressSpace() || source->isConstant() ||
        source->isThreadLocal() || !source->getValueType()->isSized())continue;
    auto size=module.getDataLayout().getTypeAllocSize(source->getValueType());
    unsigned offset=cpuAreaNumber(*source,2),extent=cpuAreaNumber(*source,3);
    if (size.isScalable() || (!cpuAreaSymbolic(*source) &&
        (offset>extent || size.getFixedValue()>extent-offset)))continue;
    if (!exposeCpuSymbol(*source))continue;
    auto *root=cpuTemplate(*source);if (!root)continue;
    // Stock this_cpu_ptr requires the unmodified template, even when the
    // source symbol denotes a member of the original whole CPU area. Select
    // that same CPU instance first; only the selected pointer takes the field
    // displacement. A template-relative scalar is never a selected object.
    SmallVector<std::pair<CallInst *,uint64_t>,4> selections;
    for(Function &function:module)for(Instruction &instruction:instructions(function)) {
      auto *call=dyn_cast<CallInst>(&instruction);
      auto *cast=call ? dyn_cast<ConstantExpr>(call->getCalledOperand()):nullptr;
      auto *id=cast && cast->getOpcode()==Instruction::IntToPtr ?
          dyn_cast<ConstantInt>(cast->getOperand(0)):nullptr;
      if(!id || id->getZExtValue()!=154 || call->arg_size()!=1 ||
          call->hasOperandBundles() || call->isMustTailCall() ||
          call->getCallingConv()!=CallingConv::C || !call->getType()->isPointerTy() ||
          call->getType()->getPointerAddressSpace() ||
          !call->getArgOperand(0)->getType()->isPointerTy() ||
          call->getArgOperand(0)->getType()->getPointerAddressSpace())continue;
      int64_t member=0;
      auto *base=GetPointerBaseWithConstantOffset(call->getArgOperand(0),member,
                                                module.getDataLayout());
      if(base!=source || member<0 || uint64_t(member)>=size.getFixedValue())continue;
      selections.push_back({call,uint64_t(member)});
    }
    for(auto [call,displacement]:selections) {
      call->setArgOperand(0,root);
      auto *coordinate=ConstantExpr::getAdd(cpuAreaDisplacement(*source),
          ConstantInt::get(Type::getInt64Ty(module.getContext()),displacement));
      if (coordinate->isNullValue())continue;
      call->setTailCallKind(CallInst::TCK_None);
      auto *member=GetElementPtrInst::Create(Type::getInt8Ty(module.getContext()),call,
          {coordinate},
          "cpu.selected.member",call->getNextNode());
      member->setDebugLoc(call->getDebugLoc());
      call->replaceUsesWithIf(member,[&](Use &use){return use.getUser()!=member;});
    }
    auto *address=ConstantExpr::getGetElementPtr(Type::getInt8Ty(module.getContext()),
        root,cpuAreaDisplacement(*source));
    // Source-effect metadata retains the original variable and footprint;
    // its identity is not replaced by the section-wide address expression.
    source->replaceNonMetadataUsesWith(address);
    ++changed;
  }
  changed+=ebpfos::preserveInitializerWitnesses(module);
  return changed;
}

inline Value *cpuPointerRead(IRBuilder<> &builder, Value *address, unsigned bits) {
  if (bits!=64)return nullptr;
  auto field=cpuFieldAddress(address,8,builder.GetInsertBlock()->getModule()->getDataLayout());
  if (!field || !field->indices.empty() || !field->constant.isZero())return nullptr;
  auto *metadata=field->global->getMetadata("ebpfos.percpu.pointer-producer");
  auto *id=metadata && metadata->getNumOperands()==1 ?
      mdconst::dyn_extract<ConstantInt>(metadata->getOperand(0)) : nullptr;
  if (!id || !id->getType()->isIntegerTy(32) || !id->getZExtValue())return nullptr;
  if (!exposeCpuSymbol(*field->global))return nullptr;
  return koperation_data::emitKoperation(builder,id->getZExtValue(),id->getZExtValue(),{},64,true);
}

// The original GS access is indivisible with respect to migration. Never
// replace it with selection followed by a second machine memory instruction.
inline Value *cpuNativeRead(IRBuilder<> &builder, Value *address, unsigned bits,
                            bool memoryClobber=true) {
  // A decoded source read without a compiler memory barrier writes no
  // memory. Keep its volatile invocation, but do not invent a write effect.
  auto readEffect=[&](Value *value)->Value * {
    if (!memoryClobber)
      ebpfos::koperationOperation(value)->setMemoryEffects(MemoryEffects::readOnly());
    return value;
  };
  if (auto *pointer=cpuPointerRead(builder,address,bits))return readEffect(pointer);
  if (bits!=8 && bits!=16 && bits!=32 && bits!=64)return nullptr;
  auto *module=builder.GetInsertBlock()->getModule();
  auto field=cpuFieldAddress(address,bits/8,module->getDataLayout());
  if (!field) {
    auto operand=cpuPointerOperand(address,module->getDataLayout());
    unsigned id=koperation_data::descriptorId(*module,"percpu_area_read"+std::to_string(bits));
    if (!operand || !id)return nullptr;
    auto *read=readEffect(koperation_data::emitKoperation(builder,id,
        (uint64_t(id)<<24)|operand->offset,{operand->root},64,true));
    return builder.CreateTruncOrBitCast(read,builder.getIntNTy(bits));
  }
  if (!field || field->last+cpuAreaNumber(*field->global,2)>(cpuAreaBound(*field->global)?0xffffff:32767) ||
      !field->global->getMetadata("ebpfos.percpu.symbol"))return nullptr;
  bool area=cpuAreaBound(*field->global);
  unsigned descriptor=koperation_data::descriptorId(*module,(area?"percpu_area_read":"percpu_read")+std::to_string(bits));
  if (!descriptor)return nullptr;
  Value *condition=nullptr;
  uint64_t offsets[2]={field->first,field->first};
  if (!field->indices.empty()) {
    if (field->indices.size()!=1)return nullptr;
    auto [index,scale]=*field->indices.begin();
    APInt values[2]={APInt(64,0),APInt(64,1)};
    if (auto *select=dyn_cast<SelectInst>(index)) {
      auto *left=dyn_cast<ConstantInt>(select->getFalseValue());
      auto *right=dyn_cast<ConstantInt>(select->getTrueValue());
      if (!left || !right)return nullptr;
      values[0]=left->getValue().sextOrTrunc(64);
      values[1]=right->getValue().sextOrTrunc(64);
      condition=select->getCondition();
    } else {
      auto known=computeKnownBits(index,module->getDataLayout());
      APInt unknown=~(known.Zero|known.One);
      auto range=computeConstantRange(index,true).intersectWith(
          ConstantRange::fromKnownBits(known,true),
          ConstantRange::Signed);
      // A source bit selector has exactly two addresses, including the
      // signed interpretation of an i1 GEP index. This is address choice,
      // not a synthesized bounds or NULL guard.
      if (range.isEmptySet())return nullptr;
      if (unknown.popcount()==1) {
        values[0]=known.One.sextOrTrunc(64);
        values[1]=(known.One|unknown).sextOrTrunc(64);
      } else {
        values[0]=range.getSignedMin().sextOrTrunc(64);
        values[1]=range.getSignedMax().sextOrTrunc(64);
        if (values[1]-values[0]!=APInt(64,1))return nullptr;
      }
    }
    for (unsigned n=0;n<2;++n) {
      APInt offset=field->constant+scale*values[n];
      if (offset.isNegative() || offset.getZExtValue()<field->first ||
          offset.getZExtValue()>field->last)return nullptr;
      offsets[n]=offset.getZExtValue();
    }
    if (!condition)condition=builder.CreateICmpEQ(index,
        ConstantInt::get(index->getType(),values[1].sextOrTrunc(index->getType()->getIntegerBitWidth())));
  }
  if (!exposeCpuSymbol(*field->global))return nullptr;
  auto *root=cpuTemplate(*field->global);if (!root)return nullptr;
  auto emit=[&](IRBuilder<> &at,uint64_t offset)->Value * {
    auto *read=readEffect(koperation_data::emitKoperation(at,descriptor,
        (uint64_t(descriptor)<<(area?24:16))|(offset+cpuAreaNumber(*field->global,2)),{root},64,true));
    auto *call=ebpfos::koperationOperation(read);
    retainCpuEffectSource(*call,*field->global,offset);
    return at.CreateTruncOrBitCast(read,at.getIntNTy(bits));
  };
  if (!condition || offsets[0]==offsets[1])return emit(builder,offsets[0]);
  Instruction *point=&*builder.GetInsertPoint(),*yes,*no;
  SplitBlockAndInsertIfThenElse(condition,point,&yes,&no);
  builder.SetInsertPoint(point);
  IRBuilder<> left(no),right(yes);
  left.SetCurrentDebugLocation(builder.getCurrentDebugLocation());
  right.SetCurrentDebugLocation(builder.getCurrentDebugLocation());
  auto *leftValue=emit(left,offsets[0]),*rightValue=emit(right,offsets[1]);
  auto *result=PHINode::Create(builder.getIntNTy(bits),2,"cpu.read.choice",point);
  result->addIncoming(leftValue,no->getParent());
  result->addIncoming(rightValue,yes->getParent());
  return result;
}

// A source immediate MOV keeps GS selection and the write in one instruction.
// Its proof calls stock this_cpu_ptr and writes the same field. Scalar symbols
// remain read-only; pointer fields still pass the generic stored-value check.
inline std::optional<CpuPointerOperand> cpuStorePointerOperand(
    IRBuilder<> &builder,Value *address,unsigned payloadBits) {
  auto &layout=builder.GetInsertBlock()->getModule()->getDataLayout();
  auto operand=cpuPointerOperand(address,layout,true);if (!operand)return {};
  Value *origin=address->stripPointerCasts();
  while (auto *gep=dyn_cast<GEPOperator>(origin))
    origin=gep->getPointerOperand()->stripPointerCasts();
  auto *global=dyn_cast<GlobalVariable>(origin);if (!global)return operand;
  origin=address->stripPointerCasts();
  MapVector<Value *,APInt> terms;APInt constant(64,0);
  while (auto *gep=dyn_cast<GEPOperator>(origin)) {
    MapVector<Value *,APInt> part;APInt displacement(64,0);
    if (!gep->collectOffset(layout,64,part,displacement))return {};
    constant+=displacement;
    for (auto &[index,scale]:part) {
      if (!index->getType()->isIntegerTy() ||
          index->getType()->getIntegerBitWidth()>64)return {};
      auto [where,added]=terms.insert({index,scale});
      if (!added)where->second+=scale;
    }
    origin=gep->getPointerOperand()->stripPointerCasts();
  }
  // this_cpu_ptr requires an unmodified template. Put all constant source
  // displacement in the existing payload; retain only the original variable
  // terms in its operand. Nonzero/unknown terms still need a source proof.
  constant+=APInt(64,cpuAreaNumber(*global,2));
  if (constant.isNegative() || constant.getActiveBits()>payloadBits)return {};
  if (!exposeCpuSymbol(*global))return {};
  auto *root=cpuTemplate(*global);if (!root)return {};
  Value *index=builder.getInt64(0);
  for (auto &[value,scale]:terms) {
    auto *term=builder.CreateSExtOrTrunc(value,builder.getInt64Ty());
    index=builder.CreateAdd(index,builder.CreateMul(term,
        ConstantInt::get(builder.getContext(),scale)));
  }
  return CpuPointerOperand{builder.CreateGEP(builder.getInt8Ty(),root,index),
                           constant.getZExtValue(),global};
}

inline bool cpuNativeImmediateStore(IRBuilder<> &builder, Value *address,
                                    unsigned bits, ConstantInt *value) {
  if (!value || (bits!=8 && bits!=16 && bits!=32 && bits!=64))return false;
  APInt immediate=value->getValue().sextOrTrunc(bits);
  if (bits==64 && !immediate.isSignedIntN(32))return false;
  auto *module=builder.GetInsertBlock()->getModule();
  auto field=cpuFieldAddress(address,bits/8,module->getDataLayout());
  if (!field || !field->indices.empty()) {
    unsigned id=koperation_data::descriptorId(*module,"percpu_area_store"+std::to_string(bits));
    if (!id)return false;
    auto operand=cpuStorePointerOperand(builder,address,20);
    if (!operand || operand->offset>0xfffff)return false;
    uint64_t word=immediate.zextOrTrunc(32).getZExtValue();
    auto *result=koperation_data::emitKoperation(builder,id,(word<<20)|operand->offset,
        {operand->root},64,true);
    auto *call=ebpfos::koperationOperation(result);
    call->setMetadata("ebpfos.koperation.percpu-store",MDNode::get(module->getContext(),{
        ConstantAsMetadata::get(builder.getInt32(bits)),
        ConstantAsMetadata::get(builder.getInt32(operand->offset)),
        ConstantAsMetadata::get(builder.getInt32(word))}));
    if (operand->source)
      retainCpuEffectSource(*call,*operand->source,operand->offset);
    return true;
  }
  if (!field || !field->indices.empty() ||
      field->first+cpuAreaNumber(*field->global,2)>(cpuAreaBound(*field->global)?0xfffff:32767) ||
      !field->global->getMetadata("ebpfos.percpu.symbol"))return false;
  bool area=cpuAreaBound(*field->global);
  unsigned id=koperation_data::descriptorId(*module,(area?"percpu_area_store":"percpu_store")+std::to_string(bits));
  if (!id)return false;
  uint64_t word=immediate.zextOrTrunc(32).getZExtValue();
  if (!exposeCpuSymbol(*field->global))return false;
  auto *root=cpuTemplate(*field->global);if (!root)return false;
  unsigned offset=field->first+cpuAreaNumber(*field->global,2);
  auto *result=koperation_data::emitKoperation(builder,id,(word<<(area?20:16))|offset,
      {root},64,true);
  auto *call=ebpfos::koperationOperation(result);
  // The argument names the whole template, not the selected field. Keep the
  // complete footprint separately; opaque-effect consumers stay conservative.
  call->setMetadata("ebpfos.koperation.percpu-store",MDNode::get(module->getContext(),{
      ConstantAsMetadata::get(builder.getInt32(bits)),
      ConstantAsMetadata::get(builder.getInt32(offset)),
      ConstantAsMetadata::get(builder.getInt32(word))}));
  retainCpuEffectSource(*call,*field->global,field->first);
  return true;
}

// Preserve the input's actual verifier type through stock CPU selection.
// r6 is scratch in both the proof and native emission, explicitly clobbered
// in the call ABI so LLVM preserves values that were live in that register.
inline bool cpuNativeRegisterStore(IRBuilder<> &builder, Value *address,
                                   unsigned bits, Value *value) {
  if (!value || (!value->getType()->isIntegerTy(bits) &&
                  !(bits==64 && value->getType()->isPointerTy())) ||
      (bits!=8 && bits!=16 && bits!=32 && bits!=64))return false;
  auto *module=builder.GetInsertBlock()->getModule();
  auto field=cpuFieldAddress(address,bits/8,module->getDataLayout());
  if (!field || !field->indices.empty()) {
    unsigned id=koperation_data::descriptorId(*module,"percpu_area_regstore"+std::to_string(bits));
    if (!id)return false;
    auto operand=cpuStorePointerOperand(builder,address,24);
    if (!operand)return false;
    auto *result=koperation_data::emitKoperation(builder,id,operand->offset,
        {operand->root,value->getType()->isPointerTy() ? value :
                       builder.CreateZExtOrBitCast(value,builder.getInt64Ty())},
        64,true,0,false,true);
    auto *call=ebpfos::koperationOperation(result);
    call->setMetadata("ebpfos.koperation.percpu-regstore",MDNode::get(module->getContext(),{
        ConstantAsMetadata::get(builder.getInt32(bits)),
        ConstantAsMetadata::get(builder.getInt32(operand->offset))}));
    if (operand->source)
      retainCpuEffectSource(*call,*operand->source,operand->offset);
    return true;
  }
  if (!field || !field->indices.empty() ||
      field->first+cpuAreaNumber(*field->global,2)>(cpuAreaBound(*field->global)?0xffffff:32767) ||
      !field->global->getMetadata("ebpfos.percpu.symbol"))return false;
  bool area=cpuAreaBound(*field->global);
  unsigned id=koperation_data::descriptorId(*module,(area?"percpu_area_regstore":"percpu_regstore")+std::to_string(bits));
  if (!id)return false;
  if (!exposeCpuSymbol(*field->global))return false;
  auto *root=cpuTemplate(*field->global);if (!root)return false;
  unsigned offset=field->first+cpuAreaNumber(*field->global,2);
  auto *result=koperation_data::emitKoperation(builder,id,offset,
      {root,value->getType()->isPointerTy() ? value :
                     builder.CreateZExtOrBitCast(value,builder.getInt64Ty())},
      64,true,0,false,true);
  auto *call=ebpfos::koperationOperation(result);
  call->setMetadata("ebpfos.koperation.percpu-regstore",MDNode::get(module->getContext(),{
      ConstantAsMetadata::get(builder.getInt32(bits)),
      ConstantAsMetadata::get(builder.getInt32(offset))}));
  retainCpuEffectSource(*call,*field->global,field->first);
  return true;
}

// Scalar CMPXCHG keeps CPU selection and the conditional update in one GS
// instruction. A failed comparison still requires a writable destination.
// Pointer exchanges need their own stored-value/lifetime proof and stay out
// of this scalar instruction binding.
inline Value *cpuNativeCompare(CallInst &source,Value *address,unsigned bits,
                               Value *expected,Value *desired) {
  auto *module=source.getModule();
  if (!expected->getType()->isIntegerTy(bits) ||
      !desired->getType()->isIntegerTy(bits) ||
      (bits!=8 && bits!=16 && bits!=32 && bits!=64))return nullptr;
  unsigned id=koperation_data::descriptorId(*module,"percpu_area_cmpxchg"+std::to_string(bits));
  if (!id)return nullptr;
  auto field=cpuFieldAddress(address,bits/8,module->getDataLayout());
  // A finite source index can select several exact descriptor payloads. The
  // complete inferred range must fit the original object; an array declaration
  // alone supplies no bound. Sixteen limits code expansion, never execution.
  Value *index=nullptr;
  SmallVector<std::pair<APInt,uint64_t>,16> choices;
  if (field && !field->indices.empty()) {
    if (field->indices.size()!=1)return nullptr;
    auto [value,scale]=*field->indices.begin();
    auto range=computeConstantRange(value,true).intersectWith(
        ConstantRange::fromKnownBits(computeKnownBits(value,module->getDataLayout()),true),
        ConstantRange::Signed);
    if (range.isEmptySet())return nullptr;
    auto first=range.getSignedMin().sextOrTrunc(128);
    auto last=range.getSignedMax().sextOrTrunc(128);
    if ((last-first).uge(16))return nullptr;
    index=value;
    for (auto n=first;n.sle(last);++n) {
      auto offset=field->constant.sext(128)+scale.sext(128)*n;
      if (offset.isNegative() || offset.getActiveBits()>64 ||
          offset.getZExtValue()<field->first || offset.getZExtValue()>field->last)
        return nullptr;
      choices.emplace_back(n.sextOrTrunc(value->getType()->getIntegerBitWidth()),
                           offset.getZExtValue());
    }
  }
  Value *root=nullptr;uint64_t offset=0;
  if (field) {
    if (!cpuAreaBound(*field->global) ||
        !field->global->getMetadata("ebpfos.percpu.symbol") ||
        field->last+cpuAreaNumber(*field->global,2)>0xffffff)return nullptr;
    if (!exposeCpuSymbol(*field->global))return nullptr;root=cpuTemplate(*field->global);
    offset=field->first+cpuAreaNumber(*field->global,2);
  } else {
    auto operand=cpuPointerOperand(address,module->getDataLayout());
    if (!operand)return nullptr;
    root=operand->root;offset=operand->offset;
  }
  if (!root)return nullptr;
  auto emit=[&](Instruction *point,uint64_t selected)->Value * {
    IRBuilder<> builder(point);builder.SetCurrentDebugLocation(source.getDebugLoc());
    auto *result=koperation_data::emitKoperation(builder,id,selected,
        {root,builder.CreateZExtOrBitCast(desired,builder.getInt64Ty()),
              builder.CreateZExtOrBitCast(expected,builder.getInt64Ty())},64,true,0,false,true,true);
    auto *call=ebpfos::koperationOperation(result);
    call->setMetadata("ebpfos.koperation.percpu-cmpxchg",MDNode::get(module->getContext(),{
        ConstantAsMetadata::get(builder.getInt32(bits)),
        ConstantAsMetadata::get(builder.getInt32(selected))}));
    if (field)retainCpuEffectSource(*call,*field->global,selected-cpuAreaNumber(*field->global,2));
    return result;
  };
  if (!index)return emit(&source,offset);
  std::function<Value *(unsigned,Instruction *)> dispatch;
  dispatch=[&](unsigned n,Instruction *point)->Value * {
    auto selected=choices[n].second+cpuAreaNumber(*field->global,2);
    if (n+1==choices.size())return emit(point,selected);
    IRBuilder<> builder(point);builder.SetCurrentDebugLocation(source.getDebugLoc());
    auto *condition=builder.CreateICmpEQ(index,ConstantInt::get(index->getType(),choices[n].first));
    Instruction *yes,*no;
    SplitBlockAndInsertIfThenElse(condition,point,&yes,&no);
    auto *left=emit(yes,selected),*right=dispatch(n+1,no);
    auto *result=PHINode::Create(builder.getInt64Ty(),2,"cpu.compare.old",point);
    result->addIncoming(left,yes->getParent());result->addIncoming(right,no->getParent());
    return result;
  };
  return dispatch(0,&source);
}

// Keep GS selection and arithmetic at the source instruction. A source
// boolean/select index has exact addresses: branch on those existing
// conditions here, not on a synthesized bounds/NULL condition or an earlier CPU
// selection. Each path still executes one native GS memory instruction.
inline Value *cpuNativeArithmetic(CallInst &source,Value *address,unsigned bits,
                                  Value *amount,StringRef operation,unsigned flag) {
  auto *module=source.getModule();
  auto field=cpuFieldAddress(address,bits/8,module->getDataLayout());
  auto pointerArithmetic=[&]() -> Value * {
    unsigned id=koperation_data::descriptorId(*module,"percpu_area_"+operation.str()+std::to_string(bits));
    if (!id || flag>2)return nullptr;
    IRBuilder<> builder(&source);builder.SetCurrentDebugLocation(source.getDebugLoc());
    // A variable original-global index is still an address expression. Reuse
    // the original-layout area binding and keep every index in the operand;
    // the stock CPU-selection proof and field access decide its legality.
    // Only exact finite source choices need the dispatch below.
    auto operand=cpuStorePointerOperand(builder,address,24);
    if (!operand)return nullptr;
    auto *result=koperation_data::emitKoperation(builder,id,
        (uint64_t(flag)<<24)|operand->offset,
        {operand->root,builder.CreateZExtOrBitCast(amount,builder.getInt64Ty())},64,true,0,false,true);
    auto *call=ebpfos::koperationOperation(result);
    call->setMetadata("ebpfos.koperation.percpu-rmw",MDNode::get(module->getContext(),{
        ConstantAsMetadata::get(builder.getInt32(bits)),
        ConstantAsMetadata::get(builder.getInt32(operand->offset))}));
    if (operand->source)
      retainCpuEffectSource(*call,*operand->source,operand->offset);
    return result;
  };
  if (!field)return pointerArithmetic();
  bool area=cpuAreaBound(*field->global);
  unsigned id=koperation_data::descriptorId(*module,(area?"percpu_area_":"percpu_")+operation.str()+std::to_string(bits));
  if (!id || field->last+cpuAreaNumber(*field->global,2)>(area?0xffffff:32767) || flag>2 ||
      !field->global->getMetadata("ebpfos.percpu.symbol"))return nullptr;
  struct Choice {
    Value *condition=nullptr;
    uint64_t offset=0;
    std::unique_ptr<Choice> no,yes;
  };
  unsigned choices=0;
  std::function<std::unique_ptr<Choice>(Value *,const APInt &)> choose;
  choose=[&](Value *index,const APInt &scale)->std::unique_ptr<Choice> {
    // Expansion cost only; no source iteration or verifier budget changes.
    if (++choices>31)return {};
    auto result=std::make_unique<Choice>();
    if (auto *constant=dyn_cast<ConstantInt>(index)) {
      APInt offset=field->constant+scale*constant->getValue().sextOrTrunc(64);
      if (offset.isNegative() || offset.getZExtValue()<field->first ||
          offset.getZExtValue()>field->last)return {};
      result->offset=offset.getZExtValue();return result;
    }
    if (auto *extension=dyn_cast<ZExtInst>(index);
        extension && extension->getOperand(0)->getType()->isIntegerTy(1)) {
      result->condition=extension->getOperand(0);
      result->no=choose(ConstantInt::get(index->getType(),0),scale);
      result->yes=choose(ConstantInt::get(index->getType(),1),scale);
    } else if (index->getType()->isIntegerTy(1)) {
      result->condition=index;
      result->no=choose(ConstantInt::get(index->getType(),0),scale);
      result->yes=choose(ConstantInt::get(index->getType(),1),scale);
    } else if (auto *select=dyn_cast<SelectInst>(index)) {
      result->condition=select->getCondition();
      result->no=choose(select->getFalseValue(),scale);
      result->yes=choose(select->getTrueValue(),scale);
    } else return {};
    if (!result->no || !result->yes)return {};
    if (!result->no->condition && !result->yes->condition &&
        result->no->offset==result->yes->offset)return std::move(result->no);
    return result;
  };
  auto choice=std::make_unique<Choice>();choice->offset=field->first;
  if (!field->indices.empty()) {
    if (field->indices.size()!=1)return pointerArithmetic();
    auto [index,scale]=*field->indices.begin();
    choice=choose(index,scale);
    if (!choice)return pointerArithmetic();
  }
  if (!exposeCpuSymbol(*field->global))return nullptr;
  auto *root=cpuTemplate(*field->global);if (!root)return nullptr;
  auto emit=[&](Instruction *point,uint64_t offset)->Value * {
    uint64_t sourceOffset=offset;
    offset+=cpuAreaNumber(*field->global,2);
    IRBuilder<> builder(point);builder.SetCurrentDebugLocation(source.getDebugLoc());
    auto *result=koperation_data::emitKoperation(builder,id,(uint64_t(flag)<<(area?24:16))|offset,
        {root,builder.CreateZExtOrBitCast(amount,builder.getInt64Ty())},64,true,0,false,true);
    auto *call=ebpfos::koperationOperation(result);
    call->setMetadata("ebpfos.koperation.percpu-rmw",MDNode::get(module->getContext(),{
        ConstantAsMetadata::get(builder.getInt32(bits)),ConstantAsMetadata::get(builder.getInt32(offset))}));
    retainCpuEffectSource(*call,*field->global,sourceOffset);
    return result;
  };
  std::function<Value *(Choice &,Instruction *)> dispatch;
  dispatch=[&](Choice &choice,Instruction *point)->Value * {
    if (!choice.condition)return emit(point,choice.offset);
    Instruction *yes,*no;
    SplitBlockAndInsertIfThenElse(choice.condition,point,&yes,&no);
    auto *left=dispatch(*choice.no,no),*right=dispatch(*choice.yes,yes);
    // Nested dispatch moves each original terminator into its merge block.
    auto *result=PHINode::Create(Type::getInt64Ty(module->getContext()),2,"cpu.arithmetic.flag",point);
    result->addIncoming(left,no->getParent());result->addIncoming(right,yes->getParent());
    return result;
  };
  return dispatch(*choice,&source);
}

inline unsigned cpuInstances(const Module &module) {
  if (auto *table = module.getNamedMetadata("ebpfos.cpu.instances")) {
    if (table->getNumOperands() == 1 && table->getOperand(0)->getNumOperands() == 1)
      if (auto *count = mdconst::dyn_extract<ConstantInt>(table->getOperand(0)->getOperand(0)))
        return count->getZExtValue();
    return 0;
  }
  // A source definition is useful to standalone instruction-family tests.
  if (auto *offsets = module.getGlobalVariable("__per_cpu_offset", true))
    if (auto *array = dyn_cast<ArrayType>(offsets->getValueType()))
      if (array->getElementType()->isIntegerTy(64)) return array->getNumElements();
  return 0;
}

inline bool pointerBytes(Type *type, uint64_t offset, uint64_t bytes,
                         const DataLayout &layout) {
  if (!type->isSized()) return true;
  if (type->isPointerTy()) return true;
  if (auto *vector = dyn_cast<VectorType>(type))
    return pointerBytes(vector->getElementType(), 0,
                        layout.getTypeAllocSize(vector->getElementType()), layout);
  if (auto *record = dyn_cast<StructType>(type)) {
    auto *fields = layout.getStructLayout(record);
    for (unsigned i = 0; i < record->getNumElements(); ++i) {
      uint64_t start = fields->getElementOffset(i);
      uint64_t size = layout.getTypeAllocSize(record->getElementType(i));
      if (offset < start + size && start < offset + bytes &&
          pointerBytes(record->getElementType(i), offset > start ? offset-start : 0,
                       std::min(bytes, start+size-offset), layout)) return true;
    }
  } else if (auto *array = dyn_cast<ArrayType>(type)) {
    uint64_t stride = layout.getTypeAllocSize(array->getElementType());
    if (!stride) return false;
    for (uint64_t n = offset / stride; n <= (offset+bytes-1) / stride; ++n) {
      uint64_t start = std::max(offset, n * stride);
      uint64_t end = std::min(offset + bytes, (n + 1) * stride);
      if (pointerBytes(array->getElementType(), start - n * stride,
                       end - start, layout)) return true;
    }
  }
  return false;
}

// A BTF VAR names the original template. Stock this_cpu_ptr selects its
// current instance; L1's ordinary BTF field checks govern the resulting object.
// Selection is repeated at each source instruction, never cached across calls.
inline Value *cpuStorageAddress(IRBuilder<> &builder, Value *address,
                               unsigned bits, CpuAccess access) {
  if (bits!=8 && bits!=16 && bits!=32 && bits!=64)return nullptr;
  auto field=cpuFieldAddress(address,bits/8,builder.GetInsertBlock()->getModule()->getDataLayout());
  if (!field || !field->global->getMetadata("ebpfos.percpu.symbol") ||
      (field->global->getSection()!=".ksyms" &&
       !field->global->getSection().starts_with(".data..percpu")) ||
      field->global->isConstant() || field->global->isThreadLocal())return nullptr;
  // Direct GS stores/RMW need indivisible machine effects. Scalar/array
  // symbol views are also stock read-only memory. Leave these accesses
  // unresolved; selection alone grants neither atomicity nor field authority.
  if (access!=CpuAccess::Read)return nullptr;
  auto *global=field->global;
  if (!exposeCpuSymbol(*global))return nullptr;
  auto *root=cpuTemplate(*global);if (!root)return nullptr;
  auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(154),builder.getPtrTy());
  auto *selected=builder.CreateCall(FunctionType::get(builder.getPtrTy(),{builder.getPtrTy()},false),
      helper,{root},"cpu.object");
  // Keep native source offset arithmetic, including its signed indices.
  Value *offset=builder.CreateAdd(cpuAreaDisplacement(*global),
      builder.getInt64(field->constant.getZExtValue()));
  for (auto &[index,scale]:field->indices)
    offset=builder.CreateAdd(offset,builder.CreateMul(builder.CreateSExtOrTrunc(index,builder.getInt64Ty()),
        ConstantInt::get(builder.getInt64Ty(),scale)));
  return builder.CreateGEP(builder.getInt8Ty(),selected,offset,"cpu.field");
}
} // namespace x86_effects
