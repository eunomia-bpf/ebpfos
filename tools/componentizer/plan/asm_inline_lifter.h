// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "asm_inline_constraints.h"
#include "asm_object_assembler.h"

namespace asm_lifter {
// Bind the source's LLVM constraints, assemble with MC, and reuse the same
// register/flags translator as file assembly. Effect instructions are left
// for the effect lowerings; this path admits pure computation only.
inline bool liftInlineComputation(CallBase *call,InlineAsm *assembly,
                                  std::string *diagnostic=nullptr,
                                  const MachineFeatures *features=nullptr) {
  auto fail=[&](Twine why) {if (diagnostic) *diagnostic=why.str();return false;};
  if (!isa<CallInst>(call) || assembly->getDialect()!=InlineAsm::AD_ATT)
    return fail("control-flow/dialect binding required");
  InlineBindings binding;
  if (!binding.bind(*call,*assembly)) return fail(binding.failure);
  std::string expanded;
  if (!expand(assembly->getAsmString(),binding.operands,expanded,true)) return fail("template expansion required");
  // This helper exists only as IR and is inlined by the ordinary O2 pipeline.
  std::string text=".text\n.type __inline_mc_body,@function\n__inline_mc_body:\n"+expanded+
      "\nretq\n.size __inline_mc_body,.-__inline_mc_body\n";
  InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllAsmParsers();
  auto assembled=assembleTemplate(text);if (!assembled) return fail(toString(assembled.takeError()));
  auto &object=*assembled->getBinary();ObjectDecoder decoder;
  std::optional<object::SymbolRef> symbol;
  for (auto candidate:object.symbols()) if (cantFail(candidate.getName())=="__inline_mc_body") symbol=candidate;
  if (!symbol) return fail("MC function extent missing");
  auto decoded=decodeObjectFunction(object,*symbol,decoder,features);
  if (!decoded) return fail(toString(decoded.takeError()));
  for (const auto &item:*decoded) {
    const auto &desc=decoder.opcodes->get(item.inst.getOpcode());
    StringRef opcode=decoder.opcodes->getName(item.inst.getOpcode());
    if (opcode=="RET64" && &item==&decoded->back()) continue;
    if (desc.mayLoad() || desc.mayStore() || desc.isCall() ||
        (desc.hasUnmodeledSideEffects() && opcode!="RET64") ||
        opcode=="RET64")
      return fail(Twine("effect instruction requires its lowering: ")+opcode);
  }
  SmallVector<Type *> types;
  for (auto *argument:binding.arguments) types.push_back(argument->getType());
  auto *signature=FunctionType::get(call->getType(),types,false);
  auto *helper=Function::Create(signature,GlobalValue::PrivateLinkage,"p.inline.mc",call->getModule());
  FunctionEmitter emitter(*helper,decoder,object);std::string failure;
  if (!emitter.emit(*decoded,binding.abi,failure)) {helper->eraseFromParent();return fail(failure);}
  helper->addFnAttr(Attribute::AlwaysInline);
  if (binding.memoryClobber) {
    // A register calculation can have a compiler memory clobber. Retain the
    // source barrier in place; this is ordering metadata, with no native code.
    IRBuilder<> builder(call);
    builder.CreateCall(InlineAsm::get(FunctionType::get(builder.getVoidTy(),false),"","~{memory}",true));
  }
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto *replacement=builder.CreateCall(helper,binding.arguments);
  call->replaceAllUsesWith(replacement);call->eraseFromParent();return true;
}
} // namespace asm_lifter
