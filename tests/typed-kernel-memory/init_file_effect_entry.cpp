// SPDX-License-Identifier: GPL-2.0-only
// Fixture only: inline the retained Linux body into private input buffers.
// This is not native entry binding or a typed-kernel-pointer capability test.
#include "../../tools/componentizer/idioms/source_argument_storage.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context);if(!module){error.print(argv[0],errs());return 3;}
 bool bpf=StringRef(argv[4])=="bpf";ebpfos::BTF image(argv[2]);if(!image.data)return 4;
 auto *source=module->getFunction("init_file");if(!source||source->arg_size()!=3)return 7;
 ebpfos::ImageTypes types(argv[2],module->getDataLayout());
 unsigned file=ebpfos::sourceArgumentStorage(*source->getArg(0),types,true);
 unsigned cred=ebpfos::sourceArgumentStorage(*source->getArg(2),types,true);
 if(!file||!cred||image.type(file)->size>240||image.type(cred)->size>256)return 5;
 unsigned field=~0U;auto *record=image.type(file);
 for(unsigned i=0;i<btf_vlen(record);++i)
  if(StringRef(btf__name_by_offset(image.data,btf_members(record)[i].name_off))=="f_cred")field=btf_member_bit_offset(record,i)/8;
 if(field==~0U)return 6;
 if(!source||source->isDeclaration()||source->arg_size()!=3||!source->getReturnType()->isVoidTy()||
    !source->getArg(0)->getType()->isPointerTy()||!source->getArg(1)->getType()->isIntegerTy(32)||
    !source->getArg(2)->getType()->isPointerTy())return 7;
 auto *array=ArrayType::get(Type::getInt8Ty(context),512);
 auto *storage=new GlobalVariable(*module,array,false,GlobalValue::ExternalLinkage,
                                 ConstantAggregateZero::get(array),"fixture_storage");
 storage->setAlignment(Align(8));
 auto *type=FunctionType::get(Type::getInt32Ty(context),{PointerType::get(context,0)},false);
 auto *entry=Function::Create(type,GlobalValue::ExternalLinkage,"fixture_run",*module);
 if(bpf)entry->setSection("syscall");
 IRBuilder<> builder(BasicBlock::Create(context,"entry",entry));
 auto address=[&](unsigned offset){return builder.CreateGEP(builder.getInt8Ty(),storage,builder.getInt64(offset));};
 auto *flags=builder.CreateLoad(builder.getInt32Ty(),address(0));
 auto *mode=builder.CreateLoad(builder.getInt32Ty(),address(4));
 auto *credential=builder.CreateSelect(builder.CreateICmpEQ(builder.CreateAnd(mode,builder.getInt32(1)),builder.getInt32(0)),
      address(256),ConstantPointerNull::get(builder.getPtrTy()));
 auto *call=builder.CreateCall(source,{address(16),flags,credential});call->setCallingConv(source->getCallingConv());
 auto *result=builder.CreateLoad(builder.getPtrTy(),address(16+field));
 builder.CreateStore(builder.CreateZExt(builder.CreateICmpEQ(result,credential),builder.getInt64Ty()),address(8));
 // Pointer values differ between native and compiled buffers. Check the
 // actual relation, then normalize only this output slot in both fixtures.
 builder.CreateStore(ConstantPointerNull::get(builder.getPtrTy()),address(16+field));
 builder.CreateRet(builder.getInt32(0));
 InlineFunctionInfo information;auto inlined=InlineFunction(*call,information);
 if(!inlined.isSuccess()){errs()<<inlined.getFailureReason()<<'\n';return 8;}
 if(!source->use_empty())return 9;source->eraseFromParent();
 if(bpf) {
  module->setTargetTriple("bpf");
  auto *license=new GlobalVariable(*module,ArrayType::get(builder.getInt8Ty(),4),false,
      GlobalValue::ExternalLinkage,ConstantDataArray::getString(context,"GPL"),"fixture_license");
  license->setSection("license");
 }
 if(verifyModule(*module,&errs()))return 10;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 11;WriteBitcodeToFile(*module,out);
 outs()<<"INIT_FILE_EFFECT_ENTRY mode="<<argv[4]<<" file="<<image.type(file)->size
       <<" cred="<<image.type(cred)->size<<" pointer_slot="<<field<<'\n';
}
