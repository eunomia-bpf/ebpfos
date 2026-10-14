#include "tools/componentizer/idioms/typed_scalar_store_widths.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
using namespace llvm;
int main(int argc,char**argv){if(argc!=4)return 1;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 2;ebpfos::ImageTypes types(argv[2],m->getDataLayout());outs()<<"WIDTHS "<<ebpfos::preserveTypedScalarStoreWidths(*m,types)<<"\n";if(verifyModule(*m,&errs()))return 3;std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 4;WriteBitcodeToFile(*m,out);}
