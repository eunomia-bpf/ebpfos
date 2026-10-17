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
static bool bindings(Module &module,const char *path) {
 SMDiagnostic error;auto source=parseIRFile(path,error,module.getContext());if(!source)return false;
 auto *table=source->getNamedMetadata("ebpfos.koperation.bindings");if(!table)return false;
 auto *out=module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
 for(MDNode *row:table->operands())out->addOperand(row);
 return true;
}
int main(int argc,char **argv) {
 if(argc==3 && llvm::StringRef(argv[1])=="--task-size") {ebpfos::BTF image(argv[2]);auto ids=image.find(BTF_KIND_STRUCT,"task_struct");if(ids.size()!=1)return 7;outs()<<image.type(ids[0])->size<<'\n';return 0;}
 if(argc==5 && StringRef(argv[1])=="--bindings-only") {
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[2],error,context);
  if(!module || !bindings(*module,argv[3]) || verifyModule(*module,&errs()))return 8;
  std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 9;WriteBitcodeToFile(*module,out);return 0;
 }
 if(argc!=4 && argc!=5)return 2;LLVMContext context;SMDiagnostic error;auto m=parseIRFile(argv[1],error,context);if(!m)return 3;
 ebpfos::BTF image(argv[2]);auto ids=image.find(BTF_KIND_STRUCT,"timespec64");if(ids.size()!=1 || image.type(ids[0])->size!=16)return 4;
 auto number=[&](uint64_t n){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt64Ty(context),n));};unsigned count=0;
 for(Function &f:*m)for(Instruction &i:instructions(f))if(auto *load=dyn_cast<LoadInst>(&i);load && load->getType()->isPointerTy()) {
  load->setMetadata("ebpfos.btf.pointee",MDNode::get(context,{number(ids[0]),number(0)}));++count;
 }
 if(count!=1 || (argc==5 && !bindings(*m,argv[4])) || verifyModule(*m,&errs()))return 5;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 6;WriteBitcodeToFile(*m,out);outs()<<"described_pointer_loads="<<count<<" source_pointee="<<ids[0]<<'\n';return 0;
}
