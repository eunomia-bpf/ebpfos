// SPDX-License-Identifier: GPL-2.0-only
#include "typed_memory_fields.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 llvm::LLVMContext context;llvm::SMDiagnostic error;
 auto module=llvm::parseIRFile(argv[1],error,context);
 if(!module){error.print(argv[0],llvm::errs());return 2;}
 ebpfos::ImageTypes types(argv[2],module->getDataLayout());llvm::json::Array counts;
 for(auto &function:*module)if(!function.isDeclaration()) {
  auto count=ebpfos::lowerFieldMemoryCopies(function,types,[&](llvm::Value *pointer)->std::optional<ebpfos::Address> {
   int64_t offset=0;auto *base=llvm::GetPointerBaseWithConstantOffset(pointer,offset,types.layout);
   auto *argument=llvm::dyn_cast<llvm::Argument>(base);if(!argument)return {};
   auto tag=function.getAttributes().getParamAttr(argument->getArgNo(),"test.record");
   if(!tag.isStringAttribute())return {};
   auto ids=types.image.find(BTF_KIND_STRUCT,tag.getValueAsString());
   if(ids.size()!=1)return {};
   return ebpfos::Address{ids.front(),offset};
  });counts.push_back(llvm::json::Object{{"function",function.getName()},{"lowered",count}});
 }
 if(llvm::verifyModule(*module,&llvm::errs()))return 3;
 std::error_code failure;llvm::raw_fd_ostream output(argv[3],failure);
 if(failure)return 4;llvm::WriteBitcodeToFile(*module,output);
 llvm::outs()<<llvm::json::Value(std::move(counts))<<'\n';
}
