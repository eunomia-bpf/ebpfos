// SPDX-License-Identifier: GPL-2.0-only
// Family driver only: normal product imports subsequently check the image ABI.
#include "string_contract_calls.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=5)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);if(!module)return 2;
  ebpfos::ImageTypes types(argv[2],module->getDataLayout());auto list=ebpfos::native_set::read(argv[3]);
  auto match=[](ebpfos::ImageTypes &types,Function &f,const btf_type *p) {
    if(f.isVarArg() || f.arg_size()!=btf_vlen(p))return false;
    auto scalar=[&](Type *type,unsigned id) {
      if(!id)return type->isVoidTy();auto *t=types.image.type(types.image.strip(id));
      return t && ((btf_is_ptr(t) && type->isPointerTy()) || ((btf_is_int(t) || btf_is_enum(t)) && type->isIntegerTy(t->size*8)));
    };
    if(!scalar(f.getReturnType(),p->type))return false;
    for(Argument &a:f.args())if(!scalar(a.getType(),btf_params(p)[a.getArgNo()].type))return false;
    return true;
  };
  unsigned count=ebpfos::native_set::bindStringContractCalls(*module,list,types,match);
  for(Function &f:*module)if(f.isDeclaration() && f.getName().ends_with(".source-string")) {
    auto found=list.sources.find(f.getName().str());if(found!=list.sources.end())f.setName(found->second);
  }
  if(verifyModule(*module,&errs()))return 3;
  std::error_code io;raw_fd_ostream out(argv[4],io);if(io)return 4;WriteBitcodeToFile(*module,out);
  outs()<<"bound_calls="<<count<<'\n';
}
