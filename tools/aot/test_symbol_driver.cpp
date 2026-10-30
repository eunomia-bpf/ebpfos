// SPDX-License-Identifier: GPL-2.0-only
#include "../componentizer/idioms/finite_symbol_results.h"
#include "../componentizer/idioms/cursor_result_offsets.h"
#include "../componentizer/idioms/scalar_shift_counts.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 if(argc!=3 && argc!=4)return 2;
 llvm::LLVMContext context;llvm::SMDiagnostic error;
 auto module=llvm::parseIRFile(argv[1],error,context);
 if(!module)return 2;
 module->setTargetTriple("bpf");
 bool native=argc==4 && llvm::StringRef(argv[3])=="--native-pointer-results";
 if(native)ebpfos::useNativePointerResults(*module);
 unsigned symbols=ebpfos::lowerFiniteSymbolResults(*module,true);
 if((native ? symbols!=0 || ebpfos::lowerCursorResultOffsets(*module)!=0 : symbols==0) ||
     llvm::verifyModule(*module,&llvm::errs()))return 1;
 if(argc==4 && !native) {
  llvm::ModuleAnalysisManager analyses;
  ebpfos::ScalarComputations().run(*module,analyses);
  if(llvm::verifyModule(*module,&llvm::errs()))return 1;
 }
 std::error_code ec;llvm::raw_fd_ostream output(argv[2],ec);
 if(ec)return 2;
 llvm::WriteBitcodeToFile(*module,output);
}
