// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "register_results.h"
#include "../plan/asm_inline_constraints.h"
#include "../plan/asm_object_assembler.h"
#include "../plan/asm_register_results.h"

namespace ebpfos::native_set {
// Import the complete checked Linux register-call macro, not an instruction.
// MC binds the original relocation and rejects added code/allocated sidecars.
inline unsigned bindUserWriteResults(llvm::Module &module,const List &list) {
 using namespace llvm;
 using namespace asm_lifter;
 SmallVector<CallInst *,16> calls;
 for (Function &caller:module) for (Instruction &i:instructions(caller))
  if (auto *call=dyn_cast<CallInst>(&i)) calls.push_back(call);
 unsigned count=0;SmallVector<CallInst *,16> stackIdentities;
 for (auto *call:calls) {
  // The file-assembly pass may already have projected the same checked
  // CX/AX entry to (user address, scalar value) -> status. Its source ABI
  // and stack-identity attributes are required, as for the read boundary.
  if (auto *source=call->getCalledFunction()) {
   if (!source->hasFnAttribute("ebpfos.asm.register-abi") ||
       !source->hasFnAttribute("ebpfos.asm.stack-identity") || source->isVarArg() ||
       call->isMustTailCall() || call->getNumOperandBundles() ||
       call->getCallingConv()!=CallingConv::C || call->arg_size()!=2 ||
       !call->getType()->isPointerTy() || call->getType()->getPointerAddressSpace()!=0 ||
       !call->getArgOperand(0)->getType()->isPointerTy() ||
       call->getArgOperand(0)->getType()->getPointerAddressSpace()!=0 ||
       !status32Consumers(*call)) continue;
   StringRef name=source->getName();
   if (name.consume_front("__ebpfos_asm_role_") && !name.consume_back("_u_s_")) continue;
   if (!name.consume_front("__put_user_")) continue;
   unsigned width=0;
   if (name.getAsInteger(10,width) || (width!=1 && width!=2 && width!=4 && width!=8) ||
       !call->getArgOperand(1)->getType()->isIntegerTy(width*8)) continue;
   std::string native="ebpfos_native_put_user_"+std::to_string(width);
   auto entry=list.sources.find(native);
   if (entry==list.sources.end() || entry->second!=native) continue;
   auto *signature=FunctionType::get(Type::getInt32Ty(module.getContext()),
       {call->getArgOperand(1)->getType(),call->getArgOperand(0)->getType()},false);
   auto *target=module.getFunction(native);
   if (target && (target->getFunctionType()!=signature || !target->isDeclaration()))
    report_fatal_error(Twine("native user-write boundary has an incompatible ABI: ")+native);
   if (!target) target=Function::Create(signature,GlobalValue::ExternalLinkage,native,module);
   IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
   auto *status=builder.CreateCall(target,{call->getArgOperand(1),call->getArgOperand(0)},"user.write.status");
   // The projected register call already proved its complete returning stack
   // identity. Keep that fact while its aggregate transports are still live.
   status->addFnAttr(Attribute::get(module.getContext(),"ebpfos.asm.stack-identity"));
   stackIdentities.push_back(status);
   status->copyMetadata(*call);status->setMetadata("srcloc",nullptr);
   auto *result=builder.CreateIntToPtr(builder.CreateZExt(status,builder.getInt64Ty()),call->getType());
   call->replaceAllUsesWith(result);call->eraseFromParent();++count;continue;
  }
  if (!call->isInlineAsm()) continue;
  auto *assembly=cast<InlineAsm>(call->getCalledOperand());
  auto *tuple=dyn_cast<StructType>(call->getType());
  if (!tuple || tuple->isPacked() || tuple->getNumElements()!=2 ||
      !tuple->getElementType(0)->isPointerTy() ||
      tuple->getElementType(0)->getPointerAddressSpace()!=0 ||
      !tuple->getElementType(1)->isIntegerTy(64) || call->arg_size()!=4 ||
      call->getCallingConv()!=CallingConv::C || call->isMustTailCall() ||
      call->getNumOperandBundles() || assembly->canThrow() ||
      assembly->getDialect()!=InlineAsm::AD_ATT || !assembly->hasSideEffects() ||
      !call->getArgOperand(0)->getType()->isPointerTy() ||
      call->getArgOperand(0)->getType()->getPointerAddressSpace()!=0 ||
      !call->getArgOperand(1)->getType()->isIntegerTy() ||
      !call->getArgOperand(3)->getType()->isIntegerTy(64) ||
      !isStackRegisterIntrinsic(call->getArgOperand(3),Intrinsic::read_register) ||
      !registerStatus32(*call)) continue;
  auto *size=dyn_cast<ConstantInt>(call->getArgOperand(2));
  if (!size || size->getValue().getActiveBits()>4) continue;
  unsigned width=size->getZExtValue();
  if ((width!=1 && width!=2 && width!=4 && width!=8) ||
      !call->getArgOperand(1)->getType()->isIntegerTy(width*8)) continue;
  std::string native="ebpfos_native_put_user_"+std::to_string(width);
  auto entry=list.sources.find(native);
  if (entry==list.sources.end() || entry->second!=native) continue;
  bool constraints=true;
  for (auto &constraint:assembly->ParseConstraints()) {
   if (constraint.isIndirect || constraint.isMultipleAlternative ||
       constraint.isEarlyClobber || constraint.isCommutative || constraint.Codes.size()!=1) {
    constraints=false;break;
   }
   if (constraint.Type!=InlineAsm::isClobber) continue;
   StringRef code=constraint.Codes.front();
   if (code!="{ebx}" && code!="{rbx}" && code!="{memory}" &&
       code!="{flags}" && code!="{cc}" && code!="{dirflag}" && code!="{fpsr}") {
    constraints=false;break;
   }
  }
  InlineBindings binding;
  if (!constraints || !binding.bind(*call,*assembly) || binding.abi.outputs!=
      std::vector<std::string>({"RCX","RSP"}) || binding.abi.inputs!=
      std::vector<std::string>({"RCX",width==8?"RAX":width==4?"EAX":width==2?"AX":"AL","RSP"}) ||
      binding.arguments.size()!=3 || binding.arguments[0]!=call->getArgOperand(0) ||
      binding.arguments[1]!=call->getArgOperand(1) || binding.arguments[2]!=call->getArgOperand(3)) continue;
  std::string expanded;
  if (!expand(assembly->getAsmString(),binding.operands,expanded,true)) continue;
  InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllAsmParsers();
  auto object=assembleTemplate(".text\n.type __user_write_frame,@function\n__user_write_frame:\n"+
      expanded+"\nretq\n.size __user_write_frame,.-__user_write_frame\n");
  if (!object) {consumeError(object.takeError());continue;}
  auto &file=*object->getBinary();bool ancillary=false;
  for (auto section:file.sections()) if (section.getSize() &&
      (object::ELFSectionRef(section).getFlags()&ELF::SHF_ALLOC) &&
      (cantFail(section.getName())!=".text" || section.getSize()!=6)) ancillary=true;
  std::optional<object::SymbolRef> symbol;
  for (auto candidate:file.symbols())
   if (cantFail(candidate.getName())=="__user_write_frame") symbol=candidate;
  if (ancillary || !symbol || object::ELFSymbolRef(*symbol).getSize()!=6) continue;
  ObjectDecoder decoder;auto decoded=decodeObjectFunction(file,*symbol,decoder);
  if (!decoded) {consumeError(decoded.takeError());continue;}
  if (decoded->size()!=2) continue;
  const auto &first=decoded->front(), &last=decoded->back();
  if (first.offset || first.size!=5 || first.inst.getFlags() ||
      decoder.opcodes->getName(first.inst.getOpcode())!="CALL64pcrel32" ||
      first.externalFunction!="__put_user_"+std::to_string(width) ||
      first.recovery || first.branch || last.offset!=5 || last.size!=1 ||
      last.inst.getFlags() || decoder.opcodes->getName(last.inst.getOpcode())!="RET64") continue;
  auto &context=module.getContext();auto *signature=FunctionType::get(Type::getInt32Ty(context),
      {Type::getIntNTy(context,width*8),PointerType::get(context,0)},false);
  auto *target=module.getFunction(native);
  if (target && (target->getFunctionType()!=signature || !target->isDeclaration()))
   report_fatal_error(Twine("native user-write boundary has an incompatible ABI: ")+native);
  if (!target) target=Function::Create(signature,GlobalValue::ExternalLinkage,native,module);
  // Clang's stack hint is an identity of the original returning macro. Keep
  // merged transports for the existing CFG/SSA identity proof, never pass RSP.
  RegisterResultProjection projection;projection.aggregate=true;
  projection.inputs={-1,3};projection.constants={nullptr,nullptr};
  auto stack=projectedStackIdentity(*call,projection);
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto *status=builder.CreateCall(target,{call->getArgOperand(1),call->getArgOperand(0)},"user.write.status");
  // This full MC-checked macro already supplied the transient identity list.
  // Retain that per-site fact when a different branch lowers in a later pass.
  status->addFnAttr(Attribute::get(module.getContext(),"ebpfos.asm.stack-identity"));
  stackIdentities.push_back(status);
  status->copyMetadata(*call);status->setMetadata("srcloc",nullptr);
  auto *address=builder.CreateIntToPtr(builder.CreateZExt(status,builder.getInt64Ty()),tuple->getElementType(0));
  Value *result=builder.CreateInsertValue(PoisonValue::get(tuple),address,0);
  result=builder.CreateInsertValue(result,call->getArgOperand(3),1);
  call->replaceAllUsesWith(result);call->eraseFromParent();
  if (stack.first) {
   stack.second->eraseFromParent();
   // The now-dead aggregate/extract transport still uses this read. Ordinary
   // DCE removes it after the source stack write is closed.
  }
  ++count;
 }
 if (count) for (Function &caller:module) if (!caller.isDeclaration()) closeMergedStackIdentities(caller,stackIdentities);
 return count;
}
} // namespace ebpfos::native_set
