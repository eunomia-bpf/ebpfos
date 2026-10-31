// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "declarations.h"
#include <linux/bpf.h>
#include "call_sites.h"
#include "../idioms/percpu_symbol_types.h"
#include "../idioms/percpu_effects.h"
#include "../plan/asm_lifter.h"
#include "native_constant_entry.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/SourceMgr.h"

namespace ebpfos::native_set {
// Recognize an entire native wrapper, not a callee spelling. Its only value
// operation must be the already checked, indivisible GS pointer producer.
inline unsigned nativeCpuPointerRead(llvm::Function &body,ImageTypes &types) {
 using namespace llvm;
 if(body.isDeclaration() || !body.hasExactDefinition() || body.isVarArg() ||
    body.arg_size() || body.size()!=1 || !body.getReturnType()->isPointerTy() ||
    body.getReturnType()->getPointerAddressSpace())return 0;
 SmallVector<Instruction *,4> code;
 for(auto &i:instructions(body))if(!isa<DbgInfoIntrinsic>(i))code.push_back(&i);
 if(code.size()!=3)return 0;
 auto *read=dyn_cast<CallInst>(code[0]);auto *conversion=dyn_cast<IntToPtrInst>(code[1]);
 auto *ret=dyn_cast<ReturnInst>(code[2]);
 if(!read || !read->isInlineAsm() || read->hasOperandBundles() ||
    !conversion || conversion->getOperand(0)!=read || conversion->getType()!=body.getReturnType() ||
    !ret || ret->getReturnValue()!=conversion)return 0;
 auto decoded=asm_lifter::cpuMemoryRead(read,cast<InlineAsm>(read->getCalledOperand()));
 if(!decoded || decoded->bits!=64)return 0;
 auto field=x86_effects::cpuFieldAddress(decoded->memory,8,body.getParent()->getDataLayout());
 if(!field || !field->indices.empty() || !field->constant.isZero())return 0;
 auto &slot=*field->global;
 if(slot.isConstant() || slot.isThreadLocal() || slot.getAddressSpace() ||
    !slot.getValueType()->isPointerTy() || !slot.getSection().starts_with(".data..percpu"))return 0;
 auto ids=types.image.find(BTF_KIND_VAR,slot.getName());
 if(ids.size()!=1 || types.declarationTags.count(ids[0]))return 0;
 unsigned type=types.image.type(ids[0])->type;
 auto area=ebpfos::cpuAreaView(types.image);
 if(!area || !ebpfos::cpuAreaOffset(types.image,*area,slot.getName(),type))return 0;
 auto *scope=body.getSubprogram();auto *signature=scope?scope->getType():nullptr;
 if(!signature || signature->getTypeArray().size()!=1 ||
    !ebpfos::objectParameterLayout(types,type,dyn_cast_or_null<DIType>(signature->getTypeArray()[0])))return 0;
 // The full read/return graph carries this source type even when Clang drops
 // the extern slot's debug declaration. It supplies no writable storage fact.
 SmallVector<DIGlobalVariableExpression *,2> descriptions;slot.getDebugInfo(descriptions);
 for(auto *d:descriptions)if(d->getExpression()->getNumElements() ||
    !ebpfos::objectParameterLayout(types,type,d->getVariable()->getType()))return 0;
 x86_effects::bindCpuPointerProducer(*body.getParent(),slot,types,type);
 auto *tag=slot.getMetadata("ebpfos.percpu.pointer-producer");
 auto *id=tag && tag->getNumOperands()==1 ? mdconst::dyn_extract<ConstantInt>(tag->getOperand(0)):nullptr;
 return id && id->getType()->isIntegerTy(32) ? id->getZExtValue():0;
}

// A Source holder can contain the same complete getter instead of importing
// it. Clang need not describe an extern used only as an assembly immediate;
// the getter's actual return description supplies the same checked layout.
// Analyze a temporary canonical body; retain every Source instruction and
// let the ordinary assembly lowering consume the existing producer binding.
inline void bindSourceCpuPointerReads(llvm::Module &module,const char *image) {
 using namespace llvm;
 SmallVector<Function *,8> getters;
 for(auto &function:module)
  if(!function.isDeclaration() && function.arg_empty() &&
     function.getReturnType()->isPointerTy())getters.push_back(&function);
 if(getters.empty())return;
 ImageTypes types(image,module.getDataLayout());
 for(auto *function:getters) {
  inspectSimplifiedNativeBody(*function,[&](Function &body) {
   return nativeCpuPointerRead(body,types)!=0;
  });
 }
}

// The existing producer has its own checked pointer/lifetime contract. A
// generic imported pointer getter may instead need implicit BPF-runner RCU.
// Select stock get_current_task_btf only after matching the retained native instruction body and
// complete image return type. Unmatched calls keep their ordinary boundary.
inline unsigned importNativeCpuPointerReads(llvm::Module &module,const List &list,
                                            ImageTypes &types,const char *image) {
 using namespace llvm;
 if(Triple(module.getTargetTriple()).getArch()!=Triple::x86_64 ||
    module.getDataLayout().getPointerSizeInBits()!=64)return 0;
 bool needed=false;
 for(auto &[source,target]:list.sources)if(auto *f=module.getFunction(source))
  needed |= f->arg_empty() && f->getReturnType()->isPointerTy() && !f->use_empty();
 if(!needed)return 0;
 SmallString<256> path(image);sys::path::remove_filename(path);
 sys::path::append(path,"kernel","ebpfos","native_inline.o");
 SMDiagnostic error;auto provider=parseIRFile(path,error,module.getContext());
 if(!provider || Triple(provider->getTargetTriple()).getArch()!=Triple::x86_64 ||
    !provider->getModuleInlineAsm().empty() ||
    provider->getDataLayout().getPointerSizeInBits()!=64)return 0;
 x86_effects::bindCpuSymbols(*provider,image);
 unsigned changed=0;
 for(auto &[source,target]:list.sources) {
  auto *f=module.getFunction(source);auto *body=provider->getFunction(target);
  if(!f || !body || f->isVarArg() || !f->arg_empty() ||
     !f->getReturnType()->isPointerTy() || f->getReturnType()->getPointerAddressSpace() ||
     (f->getCallingConv()!=CallingConv::C && f->getCallingConv()!=CallingConv::Fast))continue;
  unsigned producer=nativeCpuPointerRead(*body,types);
  if(!producer || types.image.name(producer)!="bpf_ebpfos_kop_current_task")continue;
  auto ids=types.image.find(BTF_KIND_FUNC,target);
  auto *original=ids.size()==1?types.image.type(types.image.type(ids[0])->type):nullptr;
  auto *replacement=types.image.type(producer);
  auto *proto=replacement && btf_is_func(replacement)?types.image.type(replacement->type):nullptr;
  if(!original || !btf_is_func_proto(original) || btf_vlen(original) ||
     !proto || !btf_is_func_proto(proto) || btf_vlen(proto) ||
     types.image.strip(original->type,false)!=types.image.strip(proto->type,false))continue;
  DISubroutineType *logical=nullptr;
  if(auto *saved=f->getMetadata("ebpfos.source.value-abi"))
   if(saved->getNumOperands()==1)logical=dyn_cast<DISubroutineType>(saved->getOperand(0));
  if(!logical && f->getSubprogram())logical=f->getSubprogram()->getType();
  if(!logical || logical->getTypeArray().size()!=1 ||
     !ebpfos::objectParameterLayout(types,original->type,
         dyn_cast_or_null<DIType>(logical->getTypeArray()[0])))continue;
  bool contracts=false;
  for(auto [type,index,name]:types.image.storageDeclTags[ids[0]])
   contracts |= type || index!=-1 || name!="bpf_kfunc";
  for(auto &contract:list.contracts)contracts |= contract.arguments[0]==target;
  if(contracts)continue;
  for(auto *site:directCallSites(*f)) {
   auto *call=dyn_cast<CallInst>(site);
   if(!call || call->getCalledFunction()!=f || call->getFunctionType()!=f->getFunctionType() ||
      call->getCallingConv()!=f->getCallingConv() || call->hasOperandBundles() ||
      call->isMustTailCall())continue;
   IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
   auto *signature=FunctionType::get(call->getType(),false);
   auto *helper=ConstantExpr::getIntToPtr(builder.getInt64(BPF_FUNC_get_current_task_btf),builder.getPtrTy());
   auto *value=builder.CreateCall(signature,helper,{},"native.current.task");
   value->setDoesNotThrow();value->setMemoryEffects(MemoryEffects::readOnly());
   call->replaceAllUsesWith(value);call->eraseFromParent();++changed;
  }
 }
 return changed;
}
} // namespace ebpfos::native_set
