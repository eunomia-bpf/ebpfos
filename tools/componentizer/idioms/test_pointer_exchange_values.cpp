// SPDX-License-Identifier: GPL-2.0-only
// Test input adapter: express Clang's full-width exchanges as LLVM pointer
// XCHG, the form emitted by the instruction lifter. No product lowering here.
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=3)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 2;}
  SmallVector<AtomicRMWInst *,16> exchanges;
  for(Function &function:*module)for(Instruction &instruction:instructions(function))
    if(auto *exchange=dyn_cast<AtomicRMWInst>(&instruction))
      if(exchange->getOperation()==AtomicRMWInst::Xchg && exchange->getType()->isIntegerTy(64))exchanges.push_back(exchange);
  for(auto *exchange:exchanges) {
    IRBuilder<> builder(exchange);Value *value=exchange->getValOperand();
    if(auto *conversion=dyn_cast<PtrToIntInst>(value))value=conversion->getPointerOperand();
    else value=builder.CreateIntToPtr(value,PointerType::get(context,0));
    auto *next=builder.CreateAtomicRMW(AtomicRMWInst::Xchg,exchange->getPointerOperand(),value,
        exchange->getAlign(),exchange->getOrdering(),exchange->getSyncScopeID());
    next->setVolatile(exchange->isVolatile());next->copyMetadata(*exchange);
    exchange->replaceAllUsesWith(builder.CreatePtrToInt(next,builder.getInt64Ty()));
    exchange->eraseFromParent();
  }
  if(verifyModule(*module,&errs()))return 2;
  std::error_code ec;raw_fd_ostream output(argv[2],ec,sys::fs::OF_None);
  if(ec)return 2;WriteBitcodeToFile(*module,output);return 0;
}
