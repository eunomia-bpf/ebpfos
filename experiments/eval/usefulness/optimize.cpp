// SPDX-License-Identifier: GPL-2.0-only
// Apply the already checked arithmetic recognizer to the actual linked component.
// No source-call fixture, relocation, new contract or body substitution is added.
#define EBPFOS_DIVIDE_TEST
#include "../../proto/archive/performance/sched-cputime-body-cost/shape.cpp"
int main(int argc,char **argv) {
 if(argc!=4&&argc!=5)return 2;LLVMContext context;SMDiagnostic diagnostic;
 auto module=parseIRFile(argv[1],diagnostic,context);
 if(!module){diagnostic.print(argv[0],errs());return 3;}
 auto *function=module->getFunction(argv[2]);if(!function)return 4;
 if(argc==5&&StringRef(argv[4])=="invalid") {
  IRBuilder<> builder(&*function->getEntryBlock().getFirstInsertionPt());
  auto *address=ConstantExpr::getIntToPtr(builder.getInt64(0x12345678),builder.getPtrTy());
  builder.CreateLoad(builder.getInt32Ty(),address)->setVolatile(true);
 }else if(argc==4)divide_fast(*function,false);else return 7;
 if(verifyModule(*module,&errs()))return 5;
 std::error_code error;raw_fd_ostream output(argv[3],error,sys::fs::OF_None);
 if(error)return 6;WriteBitcodeToFile(*module,output);return 0;
}
