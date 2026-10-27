// SPDX-License-Identifier: GPL-2.0-only
#pragma once
#include "../plan/asm_inline_constraints.h"
#include "../plan/asm_object_assembler.h"
#include <llvm/MC/MCParser/AsmLexer.h>
#include <set>
#include <string>

namespace ebpfos::native_set {
// Native instructions stay intact. This only checks whether an instruction
// template needs symbols beyond its typed LLVM operands. Register allocation
// can affect assembler conditionals, which remain unresolved. Fixed section
// records retain normal native module assembly and relocation handling.
inline llvm::Error nativeAssemblyImports(llvm::CallBase &call,llvm::InlineAsm &assembly,
 const std::set<std::string> &exportedFunctions,std::set<std::string> &imports) {
 using namespace llvm;
 auto fail=[](const Twine &why){return createStringError(inconvertibleErrorCode(),why);};
 if(Triple(call.getModule()->getTargetTriple()).getArch()!=Triple::x86_64 ||
    assembly.getDialect()!=InlineAsm::AD_ATT || assembly.canThrow())
  return fail("native assembly target/dialect needs binding");
 asm_lifter::InlineBindings binding;
 if(!binding.bind(call,assembly))return fail("native assembly constraints: "+binding.failure);
 if(binding.labels)return fail("native assembly successors need binding");
 for(auto &operand:binding.operands)
  if(operand.value&&isa<Constant>(operand.value)&&!isa<ConstantInt>(operand.value)&&operand.reg.empty())
   return fail("native assembly symbolic immediate needs binding");
 std::string expanded;
 if(!asm_lifter::expand(assembly.getAsmString(),binding.operands,expanded,true))
  return fail("native assembly template needs binding");
 InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllAsmParsers();
 Triple targetTriple("x86_64-pc-linux-gnu");std::string error;MCTargetOptions options;
 auto *target=TargetRegistry::lookupTarget(targetTriple.str(),error);
 if(!target)return fail(error);
 std::unique_ptr<MCRegisterInfo> registers(target->createMCRegInfo(targetTriple.str()));
 std::unique_ptr<MCAsmInfo> info(target->createMCAsmInfo(*registers,targetTriple.str(),options));
 AsmLexer lexer(*info);lexer.setBuffer(expanded);
 // Fixed emitting directives expose every relocation in the MC object.
 // Conditional assembly, macros and source inclusion could hide another
 // dependency for a different register allocation; leave them unresolved.
 const std::set<std::string> fixedDirectives={
  ".text",".data",".section",".pushsection",".popsection",".previous",".subsection",
  ".balign",".p2align",".align",".byte",".short",".word",".long",".int",
  ".4byte",".8byte",".quad",".zero",".space",".skip",".fill",".org",
  ".ascii",".asciz",".string"};
 bool statement=true;
 for(auto token=lexer.Lex();!token.is(AsmToken::Eof);token=lexer.Lex()){
  if(token.is(AsmToken::Error))return fail("native assembly lexical error");
  if(token.is(AsmToken::Equal))return fail("native assembly directives need binding");
  if(token.is(AsmToken::EndOfStatement)){statement=true;continue;}
  if(statement && token.is(AsmToken::Identifier) && token.getString().starts_with(".") &&
     !lexer.peekTok().is(AsmToken::Colon) && !fixedDirectives.count(token.getString().str()))
   return fail("native assembly directives need binding");
  statement=token.is(AsmToken::Colon);
 }
 // No synthetic body/exit symbols: they could hide a real source reference
 // with the same spelling. Local numeric labels resolve in the MC object.
 auto assembled=asm_lifter::assembleTemplate(".text\n"+expanded+"\n");
 if(!assembled)return fail("native assembly MC: "+toString(assembled.takeError()));
 for(auto symbol:assembled->getBinary()->symbols()){
  auto flags=symbol.getFlags();if(!flags)return flags.takeError();
  if(!(*flags&object::SymbolRef::SF_Undefined))continue;
  auto name=symbol.getName();if(!name)return name.takeError();
  if(name->empty())continue;
  // The unchanged native template retains its own register/stack convention.
  // An existing exported function resolves through the ordinary module linker;
  // this grants no C prototype, data binding or eBPF assembly permission.
  if(!exportedFunctions.count(name->str()))return fail("native assembly external symbol: "+*name);
  imports.insert(name->str());
 }
 return Error::success();
}
} // namespace ebpfos::native_set
