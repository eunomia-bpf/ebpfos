// SPDX-License-Identifier: GPL-2.0-only
#include "checked_exports.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/MemoryBuffer.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4 && argc!=6) {
    errs()<<"usage: native-function-catalog NATIVE_IR SOURCE_BTF OUTPUT_BC [REQUESTS_JSON OUTPUT_DEF]\n";
    return 2;
  }
  LLVMContext c;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,c);
  if(!module){diagnostic.print(argv[0],errs());return 1;}
  ebpfos::ImageTypes source(argv[2],module->getDataLayout());
  auto [accepted,refused]=ebpfos::CheckedDispatch::nativeCatalog(*module,source);
  json::Object report{{"callable",accepted},{"refused",refused}};
  if(argc==6) {
    auto buffer=MemoryBuffer::getFile(argv[4]);if(!buffer)return 1;
    auto parsed=json::parse((*buffer)->getBuffer());
    if(!parsed){errs()<<toString(parsed.takeError());return 1;}
    auto *requests=parsed->getAsObject();if(!requests)return 1;
    std::error_code ec;raw_fd_ostream definitions(argv[5],ec);if(ec)return 1;
    report["exports"]=ebpfos::checkedExports(*module,source,*requests,definitions);
  }
  if(verifyModule(*module,&errs()))return 1;
  std::error_code error;raw_fd_ostream output(argv[3],error);if(error)return 1;WriteBitcodeToFile(*module,output);
  outs()<<formatv("{0:2}\n",json::Value(std::move(report)));
}
