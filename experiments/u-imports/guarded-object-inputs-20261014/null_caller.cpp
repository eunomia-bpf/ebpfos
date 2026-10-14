#include "llvm/IR/Constants.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/InstIterator.h"
#include "llvm/IR/Instructions.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int c,char**v){if(c!=4)return 1;LLVMContext x;SMDiagnostic e;auto m=parseIRFile(v[1],e,x);if(!m)return 2;auto*f=m->getFunction("__wk_load_test"),*root=m->getFunction(v[2]);if(!f||!root)return 3;unsigned found=0;for(auto&i:instructions(f))if(auto*call=dyn_cast<CallInst>(&i))if(call->getCalledFunction()==root){if(!call->getArgOperand(0)->getType()->isPointerTy())return 4;call->setArgOperand(0,ConstantPointerNull::get(cast<PointerType>(call->getArgOperand(0)->getType())));found++;}if(found!=1)return 5;std::error_code err;raw_fd_ostream out(v[3],err);if(err)return 6;WriteBitcodeToFile(*m,out);return 0;}
