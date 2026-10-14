#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;int main(int c,char**v){if(c!=3)return 1;LLVMContext x;SMDiagnostic d;auto m=parseIRFile(v[1],d,x);if(!m)return 2;if(auto*f=m->getFunction("__wk_load_test")){if(!f->use_empty())return 3;f->eraseFromParent();}std::error_code e;raw_fd_ostream out(v[2],e);if(e)return 4;WriteBitcodeToFile(*m,out);}
