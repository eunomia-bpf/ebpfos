// SPDX-License-Identifier: GPL-2.0-only
#include "nominal_population.h"
int main(int argc,char **argv) {
 if(argc!=4){llvm::errs()<<"nominal-population SOURCE.bc SOURCE_RECORDS.json OUTPUT.json\n";return 2;}
 try {
  llvm::LLVMContext context;llvm::SMDiagnostic diagnostic;
  auto module=llvm::parseIRFile(argv[1],diagnostic,context);
  if(!module){diagnostic.print(argv[0],llvm::errs());return 1;}
  auto bytes=llvm::MemoryBuffer::getFile(argv[2]);
  if(!bytes)throw std::runtime_error("source records unavailable");
  auto parsed=llvm::json::parse((*bytes)->getBuffer());
  if(!parsed)throw std::runtime_error(llvm::toString(parsed.takeError()));
  auto *input=parsed->getAsObject();if(!input)throw std::runtime_error("source records object required");
  auto result=ebpfos::migrate::analyzeNominal(*module,*input);
  std::error_code error;llvm::raw_fd_ostream out(argv[3],error);
  if(error)throw std::runtime_error(error.message());
  out<<llvm::json::Value(std::move(result))<<'\n';
 }catch(const std::exception &error){llvm::errs()<<error.what()<<'\n';return 2;}
}
