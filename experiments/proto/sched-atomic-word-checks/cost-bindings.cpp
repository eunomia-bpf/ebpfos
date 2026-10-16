// SPDX-License-Identifier: GPL-2.0-only
// Carry the matching image's existing instruction bindings into a fixture.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/IR/Module.h"
using namespace llvm;
int main(int argc,char **argv){
 if(argc!=4)return 2;LLVMContext c;SMDiagnostic error;
 auto fixture=parseIRFile(argv[1],error,c),source=parseIRFile(argv[2],error,c);if(!fixture||!source)return 3;
 auto *records=source->getNamedMetadata("ebpfos.koperation.bindings");if(!records)return 4;
 auto *out=fixture->getOrInsertNamedMetadata("ebpfos.koperation.bindings");for(auto *record:records->operands())out->addOperand(record);
 std::error_code ec;raw_fd_ostream file(argv[3],ec,sys::fs::OF_None);WriteBitcodeToFile(*fixture,file);return bool(ec);
}
