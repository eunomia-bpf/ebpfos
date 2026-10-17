// SPDX-License-Identifier: GPL-2.0-only
#include "rematerialize.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=3)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m){e.print(argv[0],errs());return 3;}
 unsigned count=0;outs()<<"function,pairs,cross_block_copies\n";
 for(auto &f:*m)if(!f.isDeclaration()){unsigned plans=divisor_words::find(f).size();unsigned n=divisor_words::run(f);if(n)outs()<<f.getName()<<','<<plans<<','<<n<<'\n';count+=n;}
 if(!count)return 4;if(verifyModule(*m,&errs()))return 5;std::error_code ec;raw_fd_ostream output(argv[2],ec);if(ec)return 6;WriteBitcodeToFile(*m,output);
}
