// SPDX-License-Identifier: GPL-2.0-only
// Compare normalization on retained compiler units without regenerating them.
#include "native_scalar_results.h"
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Support/SourceMgr.h>
#include <llvm/Support/SHA256.h>
#include <llvm/ADT/StringExtras.h>
#include <fstream>
#include <zlib.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=2)return 2;std::ifstream file(argv[1]);std::string line;
 outs()<<"id,function,normalized,output_SHA256\n";
 while(std::getline(file,line)) {
  auto [index,rest]=StringRef(line).split('\t');auto [name,path]=rest.split('\t');
  gzFile input=gzopen(path.str().c_str(),"rb");if(!input)return 3;
  std::string data;char buffer[65536];int size;
  while((size=gzread(input,buffer,sizeof(buffer)))>0)data.append(buffer,size);
  if(gzclose(input)!=Z_OK || size<0)return 4;
  LLVMContext context;SMDiagnostic error;auto memory=MemoryBuffer::getMemBufferCopy(data);
  auto module=parseIR(memory->getMemBufferRef(),error,context);if(!module)return 5;
  auto count=ebpfos::normalizeNarrowScalarResults(*module);
  if(verifyModule(*module,&errs()) || ebpfos::normalizeNarrowScalarResults(*module))return 6;
  SmallVector<char,0> out;raw_svector_ostream stream(out);WriteBitcodeToFile(*module,stream,true);
  outs()<<index<<','<<name<<','<<count<<','<<toHex(SHA256::hash(ArrayRef(reinterpret_cast<const uint8_t *>(out.data()),out.size())),true)<<'\n';outs().flush();
 }
 return file.eof()?0:7;
}
