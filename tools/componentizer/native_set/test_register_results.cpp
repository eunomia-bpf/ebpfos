// SPDX-License-Identifier: GPL-2.0-only
// Family diagnostic: reconstruct the register-call surface seen in the nine
// saved original callers, from the shared C diagnostic's four ordinary calls.
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/LLVMContext.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/raw_ostream.h"
using namespace llvm;
int main(int argc,char **argv) {
 if (argc!=3) return 2;
 LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
 if (!module) {error.print(argv[0],errs());return 1;}
 SmallVector<CallInst *,16> calls;
 for (Function &f:*module) for (Instruction &i:instructions(f))
  if (auto *call=dyn_cast<CallInst>(&i)) calls.push_back(call);
 unsigned count=0;
 for (auto *call:calls) {
  auto *callee=call->getCalledFunction();if (!callee)continue;
  StringRef name=callee->getName();if (!name.consume_front("ebpfos_native_get_user_"))continue;
  unsigned width=0;if(name.getAsInteger(10,width) || (width!=1 && width!=2 && width!=4 && width!=8))return 3;
  auto *pointer=PointerType::get(context,0);auto *value=IntegerType::get(context,width*8);
  auto *tuple=StructType::get(context,{pointer,value});
  auto *signature=FunctionType::get(tuple,{pointer},false);
  auto *source=Function::Create(signature,GlobalValue::ExternalLinkage,"__get_user_"+name.str(),*module);
  source->addFnAttr("ebpfos.asm.register-abi");source->addFnAttr("ebpfos.asm.stack-identity");
  IRBuilder<> builder(call);builder.SetCurrentDebugLocation(call->getDebugLoc());
  auto *result=builder.CreateCall(source,{call->getArgOperand(0)});
  auto *status=builder.CreateTrunc(builder.CreatePtrToInt(builder.CreateExtractValue(result,0),Type::getInt64Ty(context)),Type::getInt32Ty(context));
  builder.CreateStore(builder.CreateExtractValue(result,1),call->getArgOperand(1));
  call->replaceAllUsesWith(status);call->eraseFromParent();++count;
 }
 if(count!=4)return 4;
 std::error_code ec;raw_fd_ostream out(argv[2],ec,sys::fs::OF_None);if(ec)return 5;
 WriteBitcodeToFile(*module,out);outs()<<"four register-call producer shapes retained\n";
}
