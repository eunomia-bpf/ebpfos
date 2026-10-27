// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "llvm/ADT/SmallPtrSet.h"
#include "llvm/IR/Constants.h"
#include "llvm/IR/Module.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/TargetParser/Triple.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include <string>

namespace ebpfos::native_set {
inline unsigned nativeEntryLandingPadBytes(const llvm::Function &function) {
  auto *branch=llvm::mdconst::dyn_extract_or_null<llvm::ConstantInt>(
    function.getParent()->getModuleFlag("cf-protection-branch"));
  return branch&&!branch->isZero()&&!function.hasFnAttribute(llvm::Attribute::NoCfCheck)?4:0;
}
// On Linux x86-64 a zero-argument fastcc integer/void function uses the same
// return register and stack call/return convention as C. There are no argument
// registers to remap. Retain fastcc on the body and all its native callers;
// the normal entry importer still checks the complete actual image prototype.
// Physical arity alone is insufficient: optimization may have dropped source
// parameters, so require the retained complete source signature too.
inline bool nativeEntryRegisterConvention(const llvm::Function &function) {
  using namespace llvm;
  if(function.getCallingConv()==CallingConv::C)return true;
  auto *scope=function.getSubprogram();
  auto *type=function.getReturnType();
  return function.getCallingConv()==CallingConv::Fast &&
    Triple(function.getParent()->getTargetTriple()).getArch()==Triple::x86_64 &&
    Triple(function.getParent()->getTargetTriple()).isOSLinux() &&
    function.arg_empty() && !function.isVarArg() && scope && scope->getType() &&
    scope->getType()->getTypeArray().size()==1 &&
    (type->isVoidTy() || (type->isIntegerTy() && type->getIntegerBitWidth()<=64));
}
// Reserve an entry instruction without adding function tracing. LLVM's two
// attributes count padding AFTER and BEFORE the symbol independently. Kernel
// call padding before the symbol must remain intact.
inline std::string reserveNativeEntryPadding(llvm::Function &function,
                                            bool prevailingDefinition=false) {
  using namespace llvm;
  auto &module=*function.getParent();
  if(!StringRef(module.getTargetTriple()).starts_with("x86_64") ||
     module.getDataLayout().getPointerSizeInBits()!=64)return "native_architecture";
  if(function.isDeclaration() || function.isIntrinsic())return "native_definition";
  if(!nativeEntryRegisterConvention(function) || function.getAddressSpace())return "native_calling_convention";
  // Ordinary object preparation cannot choose a weak fallback. Whole-image
  // compilation may retain the stock linker's prevailing final definition;
  // its weak linkage is never changed, and the final link is checked again.
  if((function.isWeakForLinker() && !prevailingDefinition) ||
     function.hasAvailableExternallyLinkage())return "replaceable_definition";
  if(function.hasFnAttribute(Attribute::Naked))return "naked_body";
  auto section=function.getSection();
  // A C noinstr body can reserve a NOP without enabling tracing, sanitizers
  // or profiling. Keep its section and all instrumentation attributes. The
  // linker still checks the replacement's ABI and execution context; this
  // table only identifies patch space. Naked assembly and early boot code
  // remain outside this ordinary C entry mechanism.
  if(section.starts_with(".entry") || section.starts_with(".head") ||
     section.starts_with(".init"))return "native_entry_context";
  auto padding=function.getFnAttribute("patchable-function-entry");
  if(padding.isStringAttribute()) {
    unsigned bytes=0;
    if(padding.getValueAsString().getAsInteger(10,bytes) || (bytes && bytes!=5))
      return "existing_entry_padding";
  }
  function.addFnAttr("patchable-function-entry","5");
  return {};
}
// A reservation is metadata, not permission to invoke a BPF entry. The L1
// consumer must still validate actual instructions, ABI, context and ownership.
inline bool publishNativeEntryReservations(llvm::Module &module,
                                           llvm::ArrayRef<llvm::Function *> functions) {
  using namespace llvm;
  auto &context=module.getContext();auto *pointer=PointerType::getUnqual(context);
  // The consumer can be compiled before reservations exist. Accept only its
  // exact external-weak constant declarations, never initialized/colliding data.
  auto declaration=[&](StringRef name,Type *type) {
    auto *value=module.getNamedValue(name);
    if(!value)return true;
    auto *global=dyn_cast<GlobalVariable>(value);
    return global && global->isDeclaration() && global->hasExternalWeakLinkage() &&
      global->isConstant() && global->getAddressSpace()==0 && global->getValueType()==type;
  };
  if(!declaration("ebpfos_native_entry_functions",pointer) ||
     !declaration("ebpfos_native_entry_offsets",pointer) ||
     !declaration("ebpfos_native_entry_function_count",Type::getInt32Ty(context)) ||
     module.getNamedValue("__ebpfos_native_entry_storage") ||
     module.getNamedValue("__ebpfos_native_entry_offset_storage") ||
     module.getNamedValue("__ebpfos_native_entry_kprobe_blacklist"))return false;
  SmallVector<Constant *,64> addresses,offsets;SmallPtrSet<Function *,32> seen;
  for(auto *function:functions) {
    if(!function || function->getParent()!=&module || !seen.insert(function).second)return false;
    auto padding=function->getFnAttribute("patchable-function-entry");
    if(!padding.isStringAttribute() || padding.getValueAsString()!="5" ||
       !reserveNativeEntryPadding(*function).empty())return false;
    addresses.push_back(function);
    offsets.push_back(ConstantInt::get(Type::getInt8Ty(context),nativeEntryLandingPadBytes(*function)));
  }
  if(addresses.empty())return false;
  auto *array=ArrayType::get(pointer,addresses.size());
  auto *storage=new GlobalVariable(module,array,true,GlobalValue::PrivateLinkage,
    ConstantArray::get(array,addresses),"__ebpfos_native_entry_storage");
  auto *offsetType=ArrayType::get(Type::getInt8Ty(context),offsets.size());
  auto *offsetStorage=new GlobalVariable(module,offsetType,true,GlobalValue::PrivateLinkage,
    ConstantArray::get(offsetType,offsets),"__ebpfos_native_entry_offset_storage");
  auto define=[&](StringRef name,Type *type,Constant *value) {
    auto *global=module.getGlobalVariable(name);
    if(!global)global=new GlobalVariable(module,type,true,GlobalValue::ExternalLinkage,nullptr,name);
    global->setLinkage(GlobalValue::ExternalLinkage);global->setInitializer(value);
    return global;
  };
  auto *table=define("ebpfos_native_entry_functions",pointer,storage);
  auto *offsetTable=define("ebpfos_native_entry_offsets",pointer,offsetStorage);
  auto *count=define("ebpfos_native_entry_function_count",Type::getInt32Ty(context),
    ConstantInt::get(Type::getInt32Ty(context),addresses.size()));
  // Match NOKPROBE_SYMBOL's ordinary Linux section. Prevent another text
  // patcher from owning bytes in the same reserved instruction.
  auto *blacklist=new GlobalVariable(module,array,false,GlobalValue::PrivateLinkage,
    ConstantArray::get(array,addresses),"__ebpfos_native_entry_kprobe_blacklist");
  blacklist->setSection("_kprobe_blacklist");blacklist->setAlignment(Align(8));
  appendToCompilerUsed(module,{table,offsetTable,count,blacklist});return true;
}
}
