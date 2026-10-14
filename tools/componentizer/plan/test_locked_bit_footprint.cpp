// SPDX-License-Identifier: GPL-2.0-only
#include "asm_lifter.h"
#include "mc_locked_bit_update.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include <set>
using namespace llvm;
static std::string printed(Module &module) {
  std::string text;raw_string_ostream output(text);module.print(output,nullptr);return text;
}
int main(int argc,char **argv) {
  if(argc!=3)return 1;LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);if(!module)return 2;
  bool query=StringRef(argv[2])=="--query";unsigned accepted=0,refused=0;
  std::set<std::string> positive{"locked_set","locked_clear","locked_toggle","locked_register"};
  std::set<std::string> negative{"locked_outside","locked_dynamic"};
  for(Function &function:*module)for(Instruction &instruction:make_early_inc_range(instructions(function))) {
    auto *call=dyn_cast<CallInst>(&instruction);
    auto *assembly=call ? dyn_cast<InlineAsm>(call->getCalledOperand()) : nullptr;
    if(!assembly)continue;
    if(query) {
      auto before=printed(*module);asm_lifter::LockedBitWriteFootprint footprint{};
      bool actual=asm_lifter::liftLockedMemoryBitUpdate(call,assembly,&footprint);
      if(before!=printed(*module) || actual!=positive.count(function.getName().str()) ||
          (!actual && !negative.count(function.getName().str())))return 3;
      if(actual && (!footprint.memory || (footprint.bytes!=4 && footprint.bytes!=8)))return 4;
      actual ? ++accepted : ++refused;
    } else accepted+=asm_lifter::liftLockedMemoryBitUpdate(call,assembly);
  }
  if(verifyModule(*module,&errs()))return 5;
  if(query) {
    if(accepted!=4 || refused!=2)return 6;
    outs()<<"LOCKED_BIT_FOOTPRINT accepted=4 refused=2 source_ir_unchanged=1\n";
  } else {
    if(accepted!=1)return 7;
    std::error_code error;raw_fd_ostream output(argv[2],error);if(error)return 8;
    WriteBitcodeToFile(*module,output);
    outs()<<"LOCKED_BIT_DEFAULT lowered=1\n";
  }
}
