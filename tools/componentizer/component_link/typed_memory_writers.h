// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "memory_call_contracts.h"
#include "llvm/Analysis/InlineCost.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <functional>
#include "llvm/TargetParser/Triple.h"

namespace component_link {
// A writable byte-memory call cannot erase a kernel object's field checks.
// BPF definitions in the linked object have no dynamic interposition.
// Place the actual bound writer in the caller instead. This changes no
// pointer facts: all cloned operations still face ordinary verification.
inline bool typedStorageArgument(llvm::Value *value) {
  using namespace llvm;
  value=getUnderlyingObject(value);
  if(auto *global=dyn_cast<GlobalVariable>(value))return global->getSection()==".ksyms";
  auto *argument=dyn_cast<Argument>(value);
  auto *scope=argument ? argument->getParent()->getSubprogram():nullptr;
  if(!scope)return false;
  for(DINode *node:scope->getRetainedNodes()) {
    auto *variable=dyn_cast<DILocalVariable>(node);
    if(!variable || variable->getScope()!=scope || variable->getArg()!=argument->getArgNo()+1)continue;
    if(variable->getAnnotations().empty())continue;
    for(const MDOperand &operand:variable->getAnnotations()->operands()) {
      auto *tag=dyn_cast_or_null<MDNode>(operand.get());
      if(!tag || tag->getNumOperands()!=2)continue;
      auto *kind=dyn_cast<MDString>(tag->getOperand(0));
      auto *name=dyn_cast<MDString>(tag->getOperand(1));
      if(kind && kind->getString()=="btf_decl_tag" && name &&
          (name->getString()=="arg:trusted" || name->getString()=="arg:untrusted"))return true;
    }
  }
  return false;
}
// Minimum-memory contracts are exposed only after checked object inputs have
// been composed. Early linking retains the ordinary writer behavior.
inline unsigned inlineTypedMemoryWriters(llvm::Module &module,bool includeMinimumMemory=false) {
  using namespace llvm;
  SmallVector<CallInst *,16> selected;
  auto acyclic=[](Function *root) {
    SmallPtrSet<Function *,16> active,complete;
    std::function<bool(Function *)> visit=[&](Function *function) {
      if(complete.contains(function))return true;
      if(!active.insert(function).second)return false;
      for(Instruction &operation:instructions(function))
        if(auto *call=dyn_cast<CallBase>(&operation))
          if(auto *next=call->getCalledFunction();next && !next->isDeclaration() && !visit(next))return false;
      active.erase(function);complete.insert(function);return true;
    };
    return visit(root);
  };
  for(Function &caller:module)for(Instruction &instruction:instructions(caller)) {
    auto *call=dyn_cast<CallInst>(&instruction);
    auto *callee=call ? call->getCalledFunction():nullptr;
    if(!callee || callee==&caller || callee->isDeclarationForLinker() || callee->getSection()==".ksyms" || callee->isVarArg() ||
        !(callee->hasLocalLinkage() || (!callee->isInterposable() &&
          (callee->isDSOLocal() || Triple(module.getTargetTriple()).isBPF()))) ||
        callee->hasFnAttribute(Attribute::OptimizeNone) || call->isMustTailCall() ||
        call->hasOperandBundles() || call->getCallingConv()!=callee->getCallingConv() ||
        call->getFunctionType()!=callee->getFunctionType() ||
        !isInlineViable(*callee).isSuccess() || !acyclic(callee))continue;
    bool writer=false;
    for(unsigned i=0;i<call->arg_size();++i) {
      if(!call->getArgOperand(i)->getType()->isPointerTy() ||
          call->getArgOperand(i)->getType()->getPointerAddressSpace() ||
          !typedStorageArgument(call->getArgOperand(i)) ||
          typedStorageArgument(callee->getArg(i)))continue;
      // A retained minimum-memory extent uses the same fixed-memory ABI.
      // Inline its real body too, retaining every typed field check.
      for(StringRef name:{"ebpfos.scalar.writer.extent","ebpfos.record.writer.extent","ebpfos.byte.writer.extent",
                          "ebpfos.required.memory.extent"}) {
        if(name=="ebpfos.required.memory.extent" && !includeMinimumMemory)continue;
        auto attr=callee->getAttributes().getParamAttr(i,name);uint64_t bytes=0;
        writer |= attr.isStringAttribute() && !attr.getValueAsString().getAsInteger(10,bytes) && bytes;
      }
    }
    if(writer)selected.push_back(call);
  }
  unsigned count=0;
  for(CallInst *call:selected) {
    auto *callee=call->getCalledFunction();
    // Retain existing declarations on writes that lose their function's
    // metadata container. Never invent or merge another function's authority.
    if(auto *fields=callee->getMetadata("ebpfos.source.write.fields")) {
      SmallVector<Metadata *,5> description={MDString::get(module.getContext(),callee->getName()),
          fields,callee->getMetadata("ebpfos.source.write.ranges"),
          callee->getMetadata("ebpfos.source.write.globals")};
      if(auto *bits=callee->getMetadata("ebpfos.source.write.bitfields"))description.push_back(bits);
      auto *declaration=MDNode::get(module.getContext(),description);
      for(Instruction &operation:instructions(callee))
        if((isa<StoreInst>(operation) || isa<AtomicRMWInst>(operation) ||
            isa<AtomicCmpXchgInst>(operation) || isa<MemIntrinsic>(operation)) &&
            !operation.getMetadata("ebpfos.source.write.function"))
          operation.setMetadata("ebpfos.source.write.function",declaration);
    }
    auto name=callee->getName().str();InlineFunctionInfo information;
    if(InlineFunction(*call,information).isSuccess()) {
      errs()<<"TYPED_MEMORY_WRITER_INLINE "<<name<<'\n';++count;
    }
  }
  return count;
}
} // namespace component_link
