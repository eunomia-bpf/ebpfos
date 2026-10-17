// SPDX-License-Identifier: GPL-2.0-only
// Retain the same pointee description used on source pointer loads. It selects
// ordinary inlining and grants no pointer fact to this private frame fixture.
#include "../../../tools/componentizer/btf_image.h"
#include <llvm/IRReader/IRReader.h>
#include <llvm/IR/InstIterator.h>
#include <llvm/IR/Instructions.h>
#include <llvm/IR/Constants.h>
#include <llvm/IR/Verifier.h>
#include <llvm/Bitcode/BitcodeWriter.h>
#include <llvm/Support/FileSystem.h>
#include <llvm/Support/SourceMgr.h>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;LLVMContext context;SMDiagnostic error;auto m=parseIRFile(argv[1],error,context);if(!m)return 3;
 ebpfos::BTF image(argv[2]);auto ids=image.find(BTF_KIND_STRUCT,"timespec64");if(ids.size()!=1 || image.type(ids[0])->size!=16)return 4;
 auto number=[&](uint64_t n){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),n));};unsigned count=0;
 for(Function &f:*m)for(Instruction &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i);load && load->getType()->isPointerTy()) {
  load->setMetadata("ebpfos.btf.pointee",MDNode::get(context,{number(ids[0]),number(0)}));++count;
 }
 if(count!=1 || verifyModule(*m,&errs()))return 5;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 6;WriteBitcodeToFile(*m,out);outs()<<"described_pointer_loads="<<count<<" source_pointee="<<ids[0]<<'\n';return 0;
}
