// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "stock_helper_reads.h"
#include "../idioms/source_initializer_witnesses.h"
#include "../plan/asm_barrier.h"
#include "../plan/asm_lifter.h"
#include "../btf/btf_object_layout.h"
#include "../component_link/exception_paths.h"

namespace ebpfos::native_set {
// Use the stock typed helper only for the exact read performed by the
// selected kernel's helper body. A matching GS opcode alone says nothing
// about the selected object, its layout, or the instruction's effects.
inline unsigned importStockCurrentTaskReads(llvm::Module &module,const char *image,
                                            ImageTypes &types) {
 using namespace llvm;
 Triple target(module.getTargetTriple());
 if((target.getArch()!=Triple::x86_64 && !target.isBPF()) ||
     module.getDataLayout().getPointerSizeInBits(0)!=64)return 0;
 bool candidate=false;
 for(auto &function:module)for(auto &instruction:instructions(function))
  if(auto *call=dyn_cast<CallInst>(&instruction);call && call->isInlineAsm() &&
      call->getType()->isIntegerTy(64) && call->arg_size()==1)
   if(auto *global=dyn_cast<GlobalVariable>(call->getArgOperand(0));global &&
       global->getValueType()->isPointerTy() &&
       (global->getSection().starts_with(".data..percpu") || global->getSection()==".ksyms"))candidate=true;
 if(!candidate)return 0;
 LLVMContext context;
 auto reference=readNativeHelperIR(image,"kernel/trace/bpf_trace.o","bpf_get_current_task_btf",context);
 if(!reference || Triple(reference->getTargetTriple()).getArch()!=Triple::x86_64)return 0;
 auto *helper=reference->getFunction("bpf_get_current_task_btf");
 auto ids=types.image.find(BTF_KIND_FUNC,"bpf_get_current_task_btf");
 if(!helper || helper->isDeclaration() || helper->size()!=1 || helper->arg_size()!=5 ||
     helper->isWeakForLinker() || !helper->getReturnType()->isIntegerTy(64) || ids.size()!=1)return 0;
 auto *prototype=types.image.type(types.image.type(ids.front())->type);
 if(!prototype || !btf_is_func_proto(prototype) || btf_vlen(prototype)!=5 ||
     btf__resolve_size(types.image.data,prototype->type)!=8)return 0;
 for(auto &argument:helper->args())
  if(!argument.getType()->isIntegerTy(64) || !argument.use_empty() ||
      btf__resolve_size(types.image.data,btf_params(prototype)[argument.getArgNo()].type)!=8)return 0;
 SmallVector<Instruction *,4> body;
 for(auto &instruction:instructions(helper))if(!isa<DbgInfoIntrinsic>(instruction))body.push_back(&instruction);
 if(body.size()!=2)return 0;
 auto *read=dyn_cast<CallInst>(body[0]);auto *ret=dyn_cast<ReturnInst>(body[1]);
 if(!read || !ret || ret->getReturnValue()!=read)return 0;
 auto object=[&](GlobalVariable &global)->unsigned {
  if(!global.isDeclaration() || (!global.isDSOLocal() && global.getSection()!=".ksyms") ||
      !global.hasExternalLinkage() || global.hasComdat() || global.isConstant() ||
      global.isThreadLocal() || global.getAddressSpace() ||
      !global.getValueType()->isPointerTy() ||
      !(global.getSection().starts_with(".data..percpu") || global.getSection()==".ksyms"))return 0;
  SmallVector<DIGlobalVariableExpression *,2> descriptions;ebpfos::sourceGlobalDebug(global,descriptions);
  unsigned result=0;
  for(auto *description:descriptions) {
   if(description->getExpression()->getNumElements())return 0;
   unsigned id=objectParameterPointer(types,description->getVariable()->getType());
   if(!id || (result && id!=result))return 0;
   auto *pointer=types.image.type(types.image.strip(id));
   auto targets=types.image.find(BTF_KIND_STRUCT,"task_struct");
   if(!pointer || !btf_is_ptr(pointer) || targets.size()!=1 ||
       types.image.strip(pointer->type)!=targets.front())return 0;
   // Late global binding turns the source slot into .ksyms. Retain the
   // exact native VAR and complete pointer type instead of inferring a
   // per-CPU capability from that generic section spelling.
   if(global.getSection()==".ksyms") {
    auto variables=types.image.find(BTF_KIND_VAR,global.getName());
    if(variables.size()!=1 || types.image.strip(types.image.type(variables.front())->type,false)!=
        types.image.strip(id,false))return 0;
   }
   result=id;
  }
  return result;
 };
 // Copy symbolic MC operands while their MCContext is alive. This retains
 // the actual storage symbol and displacement; no numeric test address is
 // substituted for a source operand.
 auto decode=[](CallInst &call,std::string &meaning)->GlobalVariable * {
  auto *assembly=dyn_cast<InlineAsm>(call.getCalledOperand());
  if(!assembly || !call.getType()->isIntegerTy(64) || call.arg_size()!=1 ||
      call.hasOperandBundles() || call.isMustTailCall() || assembly->canThrow() ||
      assembly->hasSideEffects() || assembly->getDialect()!=InlineAsm::AD_ATT)return nullptr;
  auto *global=dyn_cast<GlobalVariable>(call.getArgOperand(0));if(!global)return nullptr;
  unsigned outputs=0,inputs=0;std::vector<asm_lifter::BoundOperand> operands;
  for(auto constraint:assembly->ParseConstraints()) {
   if(constraint.isMultipleAlternative || constraint.Codes.size()!=1)return nullptr;
   StringRef code=constraint.Codes.front();
   if(constraint.Type==InlineAsm::isClobber) {
    if((!ebpfos::asmPseudoClobber(code) || code == "{memory}"))return nullptr;
    continue;
   }
   asm_lifter::BoundOperand operand;
   if(constraint.Type==InlineAsm::isOutput && !constraint.isIndirect && code=="r" && !outputs++ && !inputs)
    operand.text=operand.reg="%r10";
   else if(constraint.Type==InlineAsm::isInput && !constraint.isIndirect && code=="i" && outputs==1 && !inputs++) {
    operand.text="$"+global->getName().str();operand.address=global->getName().str();
   } else return nullptr;
   operands.push_back(std::move(operand));
  }
  std::string expanded;SmallVector<MCInst,2> instructions;
  std::unique_ptr<MCRegisterInfo> registers;std::unique_ptr<MCInstrInfo> info;
  bool valid=true;unsigned observed=0;raw_string_ostream record(meaning);
  if(outputs!=1 || inputs!=1 || !asm_lifter::expand(assembly->getAsmString(),operands,expanded) ||
      !asm_lifter::parse(expanded,instructions,registers,info,
       [&](const MCInst &instruction,const MCInstrInfo &opcodes,const MCRegisterInfo &,
           MCContext &,const MCSubtargetInfo &,const Target &) {
        ++observed;auto &description=opcodes.get(instruction.getOpcode());
        valid &= description.mayLoad() && !description.mayStore() &&
            !description.isCall() && !description.isBranch() && !description.hasUnmodeledSideEffects();
        record<<opcodes.getName(instruction.getOpcode())<<':'<<instruction.getFlags();
        for(auto &operand:instruction) {
         if(operand.isReg())record<<":r"<<operand.getReg();
         else if(operand.isImm())record<<":i"<<operand.getImm();
         else if(operand.isExpr()){record<<":e";operand.getExpr()->print(record,nullptr);}
         else valid=false;
        }
       }) || instructions.size()!=1 || observed!=1 || !valid)return nullptr;
  return global;
 };
 std::string expected;auto *native=decode(*read,expected);
 // Native DWARF need not describe an extern used by inline assembly. The
 // helper's stock result contract supplies task_struct; the source side
 // must still describe that complete native layout before it can use it.
 // A retained linked module owns the actual slot definition, whereas a
 // per-TU provider describes it as extern. Both bind the same native symbol;
 // source callers still require declarations in object() above.
 if(!native || (!native->isDeclaration() &&
      (!native->hasDefinitiveInitializer() || native->isExternallyInitialized())) ||
     !native->isDSOLocal() || !native->hasExternalLinkage() || native->hasComdat() ||
     native->isConstant() || native->isThreadLocal() || native->getAddressSpace() ||
     !native->getValueType()->isPointerTy() ||
     !native->getSection().starts_with(".data..percpu"))return 0;
 SmallVector<CallInst *,16> selected;
 for(auto &function:module)for(auto &instruction:instructions(function)) {
  auto *call=dyn_cast<CallInst>(&instruction);if(!call || !call->isInlineAsm())continue;
  std::string actual;auto *global=decode(*call,actual);
  if(global && actual==expected && global->getName()==native->getName() &&
      (global->getSection()==native->getSection() || global->getSection()==".ksyms") &&
      object(*global))selected.push_back(call);
 }
 SmallPtrSet<Function *,16> changed;
 for(auto *source:selected) {
  IRBuilder<> builder(source);builder.SetCurrentDebugLocation(source->getDebugLoc());
  auto *signature=FunctionType::get(builder.getPtrTy(),{},false);
  auto *entry=ConstantExpr::getIntToPtr(builder.getInt64(158),builder.getPtrTy());
  auto *replacement=builder.CreateCall(signature,entry);
  replacement->setMemoryEffects(MemoryEffects::readOnly());replacement->setDoesNotThrow();
  replacement->setMetadata("ebpfos.stock.pointer.read",MDNode::get(module.getContext(),{
      MDString::get(module.getContext(),helper->getName())}));
  source->replaceAllUsesWith(builder.CreatePtrToInt(replacement,builder.getInt64Ty()));
  changed.insert(source->getFunction());source->eraseFromParent();
 }
 component_link::invalidateFailureEffects(module,changed);
 return selected.size();
}
} // namespace ebpfos::native_set
