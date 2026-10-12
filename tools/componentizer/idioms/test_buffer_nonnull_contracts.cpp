// SPDX-License-Identifier: GPL-2.0-only
// Apply U's actual image analysis to the existing generic copy control.
#include "buffer_size_arguments.h"
#include "image_nonnull_contracts.h"
#include "image_nonnull_assembly.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;
  auto module=parseIRFile(argv[1],error,context);
  if(!module){error.print(argv[0],errs());return 3;}
  auto *copy=module->getFunction("copy_fixed_width");if(!copy)return 4;
  unsigned before=0;for(auto &instruction:instructions(*copy))before+=!isa<DbgInfoIntrinsic>(instruction);
  ebpfos::ImageNonnullOptions options;options.completeImage=true;
  auto assembly=ebpfos::collectImageNonnullAssembly(*module);
  options.openCallers=[&](const Function &function){return assembly.opens(function);};
  auto facts=ebpfos::inferImageNonnullArguments(*module,options);
  ebpfos::describeImageNonnullArguments(*module,true);
  ebpfos::describeBufferSizeArguments(*module);
  bool expected=StringRef(argv[3])=="nonnull";
  for(unsigned index:{0U,1U}) {
    if(ebpfos::checkedNonnullArgument(*copy->getArg(index))!=expected)return 5;
    if(ebpfos::bufferSizeArguments(*copy).lookup(index)!=2)return 6;
    if(copy->getArg(index)->hasNonNullAttr())return 7;
  }
  unsigned after=0;for(auto &instruction:instructions(*copy))after+=!isa<DbgInfoIntrinsic>(instruction);
  if(before!=after || verifyModule(*module,&errs()))return 8;
  std::error_code failure;raw_fd_ostream output(argv[2],failure);if(failure)return 9;
  WriteBitcodeToFile(*module,output);
  outs()<<"COPY_NONNULL source_analysis="<<facts.inferred<<" buffers_nonnull="
        <<(expected?2:0)<<" byte_pairs=2 instructions_preserved=1 llvm_nonnull=0\n";
}
