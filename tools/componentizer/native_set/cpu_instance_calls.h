// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "cpu_instance_names.h"
#include "declarations.h"
#include "call_witness.h"
#include "../btf_object_layout.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include <cstdlib>
namespace ebpfos::native_set {
// This entry can name only the permanent object selected when the native
// image was built. No pointer bits or requested type are supplied by BPF.
// The existing verifier checks the returned nominal type and nullable result.
inline llvm::CallInst *originalCpuInstance(llvm::IRBuilder<> &builder,
    llvm::GlobalVariable &source,llvm::Value *cpu,const ebpfos::BTF &image) {
  using namespace llvm;
  const char *path=std::getenv("EBPFOS_NATIVE_SET");if(!path)return nullptr;
  auto *identity=source.getMetadata("ebpfos.percpu.symbol");
  if(!identity || identity->getNumOperands()!=2)return nullptr;
  auto *id=mdconst::dyn_extract<ConstantInt>(identity->getOperand(1));
  if(!id)return nullptr;
  std::string name=cpuInstanceName(source.getName());auto list=read(path);
  auto registration=list.entries.find(name);
  if(registration==list.entries.end() || registration->second.macro!="NATIVE_FUNCTION" ||
      registration->second.arguments[0]!=name || registration->second.arguments.back()!="KF_RET_NULL")return nullptr;
  auto ids=image.find(BTF_KIND_FUNC,name);if(ids.size()!=1)return nullptr;
  unsigned function=ids[0],signature=image.type(function)->type;
  auto *proto=image.type(signature);
  auto *pointer=proto ? image.type(image.strip(proto->type,false)):nullptr;
  if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=1 || !pointer ||
      !btf_is_ptr(pointer) || image.strip(pointer->type,false)!=image.strip(id->getZExtValue(),false))return nullptr;
  auto *parameter=image.type(image.strip(btf_params(proto)[0].type,false));
  if(!parameter || !btf_is_int(parameter) || parameter->size!=4 ||
      btf_int_offset(parameter) || btf_int_bits(parameter)!=32 || btf_int_encoding(parameter))return nullptr;
  for(auto [flag,index,tag]:image.storageDeclTags.count(function) ?
      image.storageDeclTags.at(function):std::set<std::tuple<bool,int32_t,std::string>>{})
    if(flag || index!=-1 || tag!="bpf_kfunc")return nullptr;
  auto &module=*source.getParent();auto &context=module.getContext();
  SmallVector<DIGlobalVariableExpression *,2> descriptions;source.getDebugInfo(descriptions);
  if(descriptions.empty())return nullptr;
  auto *physical=FunctionType::get(builder.getPtrTy(),{builder.getInt32Ty()},false);
  auto *native=module.getFunction(name);
  if(module.getNamedValue(name) && (!native || !native->isDeclaration() ||
      native->getFunctionType()!=physical || native->getCallingConv()!=CallingConv::C ||
      native->getSection()!=".ksyms"))return nullptr;
  if(!native) {
    native=Function::Create(physical,GlobalValue::ExternalLinkage,name,module);
    native->setSection(".ksyms");native->setDSOLocal(false);
  }
  // Keep the same actual source type description, already compared field by
  // field during symbol binding. The native prototype is rechecked above.
  DIBuilder debug(module,true);auto *v=descriptions.front()->getVariable();
  auto *u32=debug.createBasicType("unsigned int",32,dwarf::DW_ATE_unsigned);
  auto *type=debug.createSubroutineType(debug.getOrCreateTypeArray({debug.createPointerType(v->getType(),64),u32}));
  if(!native->getSubprogram())native->setSubprogram(debug.createFunction(v->getFile(),name,name,
      v->getFile(),1,type,1,DINode::FlagPrototyped,DISubprogram::SPFlagZero));
  debug.finalize();
  auto number=[&](unsigned n){return ConstantAsMetadata::get(builder.getInt32(n));};
  auto *record=MDTuple::get(context,{MDString::get(context,name),MDString::get(context,name),number(function),number(signature)});
  native->setMetadata("ebpfos.native.entry",record);
  auto *call=builder.CreateCall(native,{builder.CreateZExtOrTrunc(cpu,builder.getInt32Ty())},"kernel.cpu.object");
  markNativeCall(*call,record);return call;
}
}
