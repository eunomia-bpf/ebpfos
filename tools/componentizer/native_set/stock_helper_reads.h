// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_barrier.h"
#include "../plan/asm_lifter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/Path.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/TargetParser/Triple.h"

namespace ebpfos::native_set {
// Captured images retain their source IR in the existing link recipe even
// after the original per-TU Kbuild objects are retired. Both stock readers
// use that owner record; their body/type/effect proofs below remain unchanged.
inline std::unique_ptr<llvm::Module> readNativeHelperIR(const char *image,
    llvm::StringRef object, llvm::StringRef helper, llvm::LLVMContext &context) {
  using namespace llvm;
  SmallString<256> directory(image),canonical;
  if(!sys::fs::real_path(image,canonical))directory=canonical;
  sys::path::remove_filename(directory);
  SmallString<256> path(directory);sys::path::append(path,object);
  if (!sys::fs::exists(path)) {
    SmallString<256> recipe(directory);sys::path::append(recipe,"link.json");
    auto file=MemoryBuffer::getFile(recipe);if(!file)return nullptr;
    auto parsed=json::parse((*file)->getBuffer());
    if(!parsed){consumeError(parsed.takeError());return nullptr;}
    auto *record=parsed->getAsObject();
    auto source=record?record->getString("native_ir"):std::nullopt;
    if(!source || source->empty())return nullptr;
    path=*source;
    if(!sys::path::is_absolute(path)) {
      path=directory;sys::path::append(path,*source);
    }
  }
  SMDiagnostic diagnostic;
  auto module=getLazyIRFileModule(path,diagnostic,context,true);
  if(!module)return nullptr;
  if(auto *body=module->getFunction(helper))
    if(auto error=body->materialize()){consumeError(std::move(error));return nullptr;}
  return module;
}
// Match a stock zero-argument scalar helper's entire body, including its data
// binding and return conversion. Source function names are not selection rules.
inline unsigned importStockHelperReads(llvm::Module &module, const char *image,
                                       const ebpfos::BTF &btf) {
  using namespace llvm;
  if(Triple(module.getTargetTriple()).getArch()!=Triple::x86_64 ||
      module.getDataLayout().getPointerSizeInBits()!=64)return 0;
  bool candidate=false;
  for(Function &function:module)for(Instruction &instruction:instructions(function))
    if(auto *call=dyn_cast<CallInst>(&instruction);call && call->isInlineAsm() &&
        call->getType()->isIntegerTy(32))candidate=true;
  if(!candidate)return 0;
  LLVMContext referenceContext;
  auto reference=readNativeHelperIR(image,"kernel/bpf/helpers.o","bpf_get_smp_processor_id",referenceContext);
  if(!reference || Triple(reference->getTargetTriple()).getArch()!=Triple::x86_64)return 0;
  auto *helper=reference->getFunction("bpf_get_smp_processor_id");
  auto ids=btf.find(BTF_KIND_FUNC,"bpf_get_smp_processor_id");
  if(!helper || helper->isDeclaration() || helper->size()!=1 || helper->arg_size()!=5 ||
      !helper->getReturnType()->isIntegerTy(64) || ids.size()!=1)return 0;
  auto *prototype=btf.type(btf.type(ids.front())->type);
  if(!prototype || !btf_is_func_proto(prototype) || btf_vlen(prototype)!=5 ||
      btf__resolve_size(btf.data,prototype->type)!=8)return 0;
  for(Argument &argument:helper->args())
    if(!argument.getType()->isIntegerTy(64) || !argument.use_empty() ||
        btf__resolve_size(btf.data,btf_params(prototype)[argument.getArgNo()].type)!=8)return 0;
  SmallVector<Instruction *,4> body;
  for(Instruction &instruction:instructions(helper))if(!isa<DbgInfoIntrinsic>(instruction))body.push_back(&instruction);
  if(body.size()!=3)return 0;
  auto *expected=dyn_cast<CallInst>(body[0]);
  auto *extension=dyn_cast<SExtInst>(body[1]);auto *ret=dyn_cast<ReturnInst>(body[2]);
  if(!expected || !expected->isInlineAsm() || !expected->getType()->isIntegerTy(32) ||
      !extension || !extension->getType()->isIntegerTy(64) || extension->getOperand(0)!=expected ||
      !ret || ret->getReturnValue()!=extension)return 0;
  auto decode=[](CallInst &call,SmallVector<MCInst,2> &code) {
    auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
    if(!assembly || !call.getType()->isIntegerTy(32) || call.arg_size()!=1 ||
        call.hasOperandBundles() || call.isMustTailCall() || assembly->canThrow() ||
        assembly->getDialect()!=InlineAsm::AD_ATT)return false;
    auto *global=dyn_cast<GlobalVariable>(call.getArgOperand(0));
    if(!global || !global->hasExternalLinkage() || global->hasComdat() ||
        global->isThreadLocal() || global->getAddressSpace() ||
        !global->getValueType()->isIntegerTy(32) ||
        !global->getSection().starts_with(".data..percpu") ||
        call.getParamElementType(0)!=global->getValueType())return false;
    unsigned outputs=0,inputs=0;std::vector<asm_lifter::BoundOperand> operands;
    for(auto constraint:assembly->ParseConstraints()) {
      if(constraint.isMultipleAlternative || constraint.Codes.size()!=1)return false;
      StringRef value=constraint.Codes.front();
      if(constraint.Type==InlineAsm::isClobber) {
        if((!ebpfos::asmPseudoClobber(value) || value == "{memory}"))return false;
        continue;
      }
      asm_lifter::BoundOperand operand;
      if(constraint.Type==InlineAsm::isOutput && !constraint.isIndirect &&
          value=="r" && !outputs++ && !inputs)operand.text="%r10d";
      else if(constraint.Type==InlineAsm::isInput && constraint.isIndirect &&
          value=="m" && outputs==1 && !inputs++)operand.text="(%r11)";
      else return false;
      operands.push_back(std::move(operand));
    }
    std::string expanded;std::unique_ptr<MCRegisterInfo> registers;std::unique_ptr<MCInstrInfo> info;
    if(outputs!=1 || inputs!=1 || !asm_lifter::expand(assembly->getAsmString(),operands,expanded) ||
        !asm_lifter::parse(expanded,code,registers,info) || code.size()!=1)return false;
    auto &description=info->get(code.front().getOpcode());
    return description.mayLoad() && !description.mayStore() && !description.isCall() &&
        !description.isBranch() && !description.hasUnmodeledSideEffects();
  };
  SmallVector<MCInst,2> nativeCode;if(!decode(*expected,nativeCode))return 0;
  auto *nativeAssembly=cast<InlineAsm>(expected->getCalledOperand());
  auto *nativeGlobal=cast<GlobalVariable>(expected->getArgOperand(0));
  SmallVector<CallInst *,8> selected;
  for(Function &function:module)for(Instruction &instruction:instructions(function)) {
    auto *call=dyn_cast<CallInst>(&instruction);if(!call || !call->isInlineAsm())continue;
    auto *assembly=cast<InlineAsm>(call->getCalledOperand());
    if(assembly->getConstraintString()!=nativeAssembly->getConstraintString() ||
        assembly->hasSideEffects()!=nativeAssembly->hasSideEffects())continue;
    SmallVector<MCInst,2> sourceCode;if(!decode(*call,sourceCode))continue;
    auto *global=cast<GlobalVariable>(call->getArgOperand(0));
    if(global->getName()!=nativeGlobal->getName() || global->getSection()!=nativeGlobal->getSection() ||
        global->isConstant()!=nativeGlobal->isConstant())continue;
    auto &a=sourceCode.front(),&b=nativeCode.front();
    if(a.getOpcode()!=b.getOpcode() || a.getFlags()!=b.getFlags() || a.getNumOperands()!=b.getNumOperands())continue;
    bool same=true;
    for(unsigned index=0;index<a.getNumOperands();++index) {
      auto &left=a.getOperand(index),&right=b.getOperand(index);
      same &= (left.isReg() && right.isReg() && left.getReg()==right.getReg()) ||
              (left.isImm() && right.isImm() && left.getImm()==right.getImm());
    }
    if(same)selected.push_back(call);
  }
  for(auto *source:selected) {
    IRBuilder<> builder(source);auto *signature=FunctionType::get(builder.getInt64Ty(),{},false);
    auto *entry=ConstantExpr::getIntToPtr(builder.getInt64(8),PointerType::get(module.getContext(),0));
    auto *call=builder.CreateCall(signature,entry);call->setDebugLoc(source->getDebugLoc());
    call->setMemoryEffects(MemoryEffects::readOnly());call->setDoesNotThrow();
    call->setMetadata("ebpfos.stock.scalar.read",MDNode::get(module.getContext(),{
      MDString::get(module.getContext(),helper->getName()),ConstantAsMetadata::get(builder.getInt32(32))}));
    source->replaceAllUsesWith(builder.CreateTrunc(call,source->getType()));source->eraseFromParent();
  }
  return selected.size();
}
} // namespace ebpfos::native_set
