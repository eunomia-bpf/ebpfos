// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "percpu_address.h"
#include "percpu_selection.h"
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
#include <functional>
#include <memory>

namespace x86_effects {
using namespace llvm;
enum class CpuAccess { Read, Write, LockedRmw, LocalRmw };

// The area operand is the actual destination capability. Keep its original
// source variable separately for callback-effect discovery; it supplies no
// selected-pointer, field-write or stored-value authority.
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
