// SPDX-License-Identifier: GPL-2.0-only
// Inspect the MC requirements of selected WK failures, without lowering them.
#include "../../tools/componentizer/plan/asm_inline_requirements.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
static void csv(StringRef value){outs()<<'"';for(char c:value){if(c=='"')outs()<<'"';outs()<<c;}outs()<<'"';}
int main(int argc,char **argv){
 if(argc!=2){errs()<<"usage: diagnose-sites SELECTED.ll-or-bc\n";return 2;}
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],errs());return 2;}
 std::string before;raw_string_ostream snapshot(before);module->print(snapshot,nullptr);snapshot.flush();
 outs()<<"function,site,requirement\n";
 for(auto &function:*module){unsigned site=0;for(auto &instruction:instructions(function)){
  auto *call=dyn_cast<CallBase>(&instruction);auto *assembly=call?dyn_cast<InlineAsm>(call->getCalledOperand()):nullptr;
  if(!assembly || assembly->getAsmString().empty())continue;
  csv(function.getName());outs()<<','<<site++<<',';
  csv(asm_lifter::inlineAssemblyRequirement(*call,*assembly));outs()<<'\n';
 }}
 std::string after;raw_string_ostream final(after);module->print(final,nullptr);final.flush();
 if(before!=after){errs()<<"requirement query changed the source IR\n";return 1;}
 return 0;
}
