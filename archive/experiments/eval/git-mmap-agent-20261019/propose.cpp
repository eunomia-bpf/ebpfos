// An explicit agent proposal on source-derived LLVM, before ordinary codegen.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Instructions.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic diagnostic;
  auto module=parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],errs());return 3;}
  auto *function=module->getFunction("__x64_sys_mmap");
  if(!function)return 4;
  unsigned changed=0;
  for(auto &block:*function)for(auto &instruction:block) {
    auto *select=dyn_cast<SelectInst>(&instruction);
    if(!select)continue;
    auto *constant=dyn_cast<ConstantInt>(select->getTrueValue());
    auto *both=dyn_cast<BinaryOperator>(select->getCondition());
    auto *flags=select->getFalseValue();
    if(!constant||constant->getZExtValue()!=32769||!both||both->getOpcode()!=Instruction::And)continue;
    for(unsigned i=0;i<2;i++) {
      auto *equal=dyn_cast<ICmpInst>(both->getOperand(i));
      if(!equal||equal->getPredicate()!=ICmpInst::ICMP_EQ)continue;
      auto *one=dyn_cast<ConstantInt>(equal->getOperand(1));
      if(equal->getOperand(0)!=flags||!one||!one->equalsInt(1))continue;
      IRBuilder<> builder(select);
      auto *privateRead=builder.CreateICmpEQ(flags,ConstantInt::get(flags->getType(),2));
      auto *fileKind=builder.CreateOr(equal,privateRead,"agent.file.mapping");
      select->setCondition(builder.CreateAnd(fileKind,both->getOperand(1-i)));
      select->setTrueValue(builder.CreateOr(flags,ConstantInt::get(flags->getType(),32768),"agent.populate"));
      ++changed;break;
    }
  }
  if(changed!=1||verifyModule(*module,&errs())){errs()<<"proposal matches "<<changed<<"\n";return 5;}
  std::error_code error;raw_fd_ostream output(argv[2],error,sys::fs::OF_None);
  if(error)return 6;
  WriteBitcodeToFile(*module,output);outs()<<"one exact shared/private read-only policy extension\n";
}
