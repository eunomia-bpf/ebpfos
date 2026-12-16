// SPDX-License-Identifier: GPL-2.0-only
// Host diagnostics only: real execution evidence comes from WK/KVM.
#include "asm_inline_lifter.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/InitLLVM.h"
#include <iostream>
using namespace llvm;
using namespace asm_lifter;

static void require(bool yes,const Twine &message) {
  if (!yes) {errs()<<message<<'\n';exit(1);}
}
static void inlineControl(StringRef name,StringRef text,bool accepted) {
  LLVMContext context;SMDiagnostic diagnostic;
  std::string source="target triple=\"x86_64-pc-linux-gnu\"\n"
      "define i64 @body() {\n%v=call i64 asm \""+text.str()+
      "\",\"=r,i,i,~{dirflag},~{fpsr},~{flags}\"(i64 19,i64 8)\nret i64 %v\n}\n";
  auto module=parseAssemblyString(source,diagnostic,context);
  require(bool(module),"invalid inline control");
  auto *call=cast<CallInst>(&module->getFunction("body")->getEntryBlock().front());
  InstructionRefusal refusal;std::string reason;
  bool lifted=liftInlineComputation(call,cast<InlineAsm>(call->getCalledOperand()),
      &reason,nullptr,nullptr,true,&refusal);
  require(lifted==accepted,"unexpected inline result: "+name);
  if (!accepted) {
    require(reason.find("runtime-constant patch")!=std::string::npos,
            "runtime site silently accepted or wrong diagnostic: "+reason);
    require(isa<InlineAsm>(call->getCalledOperand()),"refusal erased source call");
  }
  require(!verifyModule(*module,&errs()),"invalid resulting inline module");
  std::cout<<name.str()<<","<<lifted<<","<<reason<<"\n";
}
static void extentControl(StringRef name,StringRef text,StringRef selected,
                          bool accepted,ObjectDecodePurpose purpose=ObjectDecodePurpose::Execution,
                          const MachineFeatures *features=nullptr) {
  auto assembled=assembleTemplate(text);require(bool(assembled),"invalid object control");
  auto &object=*assembled->getBinary();ObjectDecoder decoder;
  for (auto symbol:object.symbols()) if (cantFail(symbol.getName())==selected) {
    auto instructions=decodeObjectFunction(object,symbol,decoder,features,nullptr,purpose);
    require(bool(instructions)==accepted,"unexpected extent result: "+name);
    std::string reason;
    if (!instructions) reason=toString(instructions.takeError());
    std::cout<<name.str()<<","<<accepted<<","<<reason<<"\n";return;
  }
  require(false,"selected symbol missing");
}
int main(int argc,char **argv) {
  InitLLVM init(argc,argv);
  InitializeAllTargetInfos();InitializeAllTargetMCs();InitializeAllAsmParsers();
  const std::string move="movabsq $1,$0\\0A1:\\0A";
  inlineControl("plain_immediate",move,true);
  inlineControl("plain_placeholder_literal","movabsq $$81985529216486895,$0\\0A",true);
  for (auto group:{"runtime_ptr_alpha","runtime_ptr_beta","runtime_shift_gamma"})
    inlineControl(group,move+".pushsection "+group+",\\22a\\22\\0A.long 1b-8-.\\0A.popsection",false);
  inlineControl("partial_record",move+".pushsection runtime_ptr_alpha,\\22a\\22\\0A.byte 1\\0A.popsection",false);
  inlineControl("unrelated_section",move+".pushsection unrelated,\\22a\\22\\0A.long 1b-8-.\\0A.popsection",true);
  std::string object=".text\n.type patched,@function\npatched:\nmovabsq $19,%rax\n1:\nretq\n.size patched,.-patched\n"
      ".type plain,@function\nplain:\nmovabsq $19,%rax\nretq\n.size plain,.-plain\n"
      ".pushsection runtime_ptr_alpha,\"a\"\n.long 1b-8-.\n.popsection\n";
  extentControl("patched_extent",object,"patched",false);
  extentControl("other_extent",object,"plain",true);
  extentControl("direction_only",object,"patched",true,ObjectDecodePurpose::DirectionFlags);
  std::string shift=".text\n.type patched,@function\npatched:\nshrl $12,%eax\n1:\nretq\n.size patched,.-patched\n"
      ".pushsection runtime_shift_alpha,\"a\"\n.long 1b-1-.\n.popsection\n";
  extentControl("shift_extent",shift,"patched",false);
  const std::string alternative=".text\n.type patched,@function\npatched:\n.Loriginal:\n"
      "movabsq $3,%rax\n.Loriginal_end:\nretq\n.size patched,.-patched\n"
      ".pushsection .altinstr_replacement,\"ax\"\n.Lreplacement:\n"
      "movabsq $19,%rax\n.Lreplacement_end:\n.popsection\n"
      ".pushsection .altinstructions,\"a\"\n.long .Loriginal-.\n.long .Lreplacement-.\n"
      ".word 42\n.word 0\n.byte 10\n.byte 10\n.popsection\n"
      ".pushsection runtime_ptr_alpha,\"a\"\n.long .Lreplacement_end-8-.\n.popsection\n";
  MachineFeatures active{{42,true}},inactive{{42,false}};
  extentControl("active_replacement",alternative,"patched",false,ObjectDecodePurpose::Execution,&active);
  extentControl("inactive_replacement",alternative,"patched",false,ObjectDecodePurpose::Execution,&inactive);
  auto hint=[](std::string replacement) {
    return ".text\n.type hint,@function\nhint:\nprefetcht0 (%r8)\nretq\n.size hint,.-hint\n"
           ".pushsection .altinstr_replacement,\"ax\"\n1:\n"+replacement+"\n2:\n.popsection\n"
           ".pushsection .altinstructions,\"a\"\n.long hint-.\n.long 1b-.\n"
           ".long 200\n.byte 4,2b-1b\n.popsection\n";
  };
  extentControl("same_base",hint("prefetchw (%r8)"),"hint",true);
  extentControl("patched_hint",hint("prefetchw (%r8)")+
                ".pushsection runtime_ptr_alpha,\"a\"\n.long hint-.\n.popsection\n","hint",false);
  extentControl("other_base",hint("prefetchw (%r9)"),"hint",false);
  extentControl("cache_flush",hint("clflush (%r8)"),"hint",false);
  extentControl("extra_effect",hint("prefetchw (%r8)\nstc"),"hint",false);
  extentControl("unreachable_site",".text\n.type patched,@function\npatched:\n"
      "jmp .Lexit\nmovabsq $19,%rax\n1:\n.Lexit:retq\n.size patched,.-patched\n"
      ".pushsection runtime_ptr_alpha,\"a\"\n.long 1b-8-.\n.popsection\n","patched",true);
  if (argc>1) {
    LLVMContext context;SMDiagnostic diagnostic;
    auto module=parseIRFile(argv[1],diagnostic,context);require(bool(module),"actual IR unavailable");
    unsigned observed=0;
    for (Instruction &instruction:instructions(*module->getFunction("_copy_from_user")))
      if (auto *call=dyn_cast<CallInst>(&instruction))
        if (auto *assembly=dyn_cast<InlineAsm>(call->getCalledOperand());assembly &&
            StringRef(assembly->getAsmString()).contains("runtime_")) {
          std::string reason;InstructionRefusal refusal;
          require(!liftInlineComputation(call,assembly,&reason,nullptr,nullptr,true,&refusal),
                  "actual runtime placeholder lifted");
          require(reason.find("captured-value binding")!=std::string::npos,
                  "actual source rejected for wrong reason");
          require(refusal.opcode=="MOV64ri","actual opcode not attributed");
          std::cout<<"actual_user_copy,0,"<<reason<<"\n";++observed;
        }
    require(observed==1,"actual runtime source count changed");
    require(!verifyModule(*module,&errs()),"actual refusal modified invalid IR");
  }
  if (argc>2) {
    auto file=object::ObjectFile::createObjectFile(argv[2]);require(bool(file),"linked control unavailable");
    auto &object=*file->getBinary();ObjectDecoder decoder;unsigned checked=0;
    for (auto symbol:object.symbols()) if (cantFail(symbol.getName())=="patched") {
      auto instructions=decodeObjectFunction(object,symbol,decoder);
      require(!instructions,"merged linked runtime group accepted");
      auto reason=toString(instructions.takeError());
      require(reason.find("captured-value binding")!=std::string::npos,"wrong linked diagnostic");
      std::cout<<"linked_merged_group,0,"<<reason<<"\n";++checked;
    }
    require(checked==1,"linked symbol missing");
  }
}
