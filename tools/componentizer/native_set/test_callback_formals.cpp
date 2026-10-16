// SPDX-License-Identifier: GPL-2.0-only
#include "callback_formal_calls.h"
#include "compiler_imports.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic error;auto module=parseIRFile(argv[1],error,c);
 if(!module)return 3;ebpfos::ImageTypes types(argv[2],module->getDataLayout());
 auto list=ebpfos::native_set::read(argv[3]);
 auto match=[](ebpfos::ImageTypes &t,Function &f,const btf_type *p) {
  auto scalar=[&](Type *value,unsigned id) {
   if(!id)return value->isVoidTy();auto *type=t.image.type(t.image.strip(id));
   if(!type)return false;if(btf_is_ptr(type))return value->isPointerTy()&&!value->getPointerAddressSpace();
   return (btf_is_int(type)||btf_is_enum(type)||btf_is_enum64(type)) &&
    (value->isIntegerTy(type->size*8) || (value->isIntegerTy(1)&&btf_is_int(type)&&(btf_int_encoding(type)&BTF_INT_BOOL)));
  };
  if(!p || !btf_is_func_proto(p) || f.isVarArg() || btf_vlen(p)!=f.arg_size() || !scalar(f.getReturnType(),p->type))return false;
  for(auto &a:f.args())if(!scalar(a.getType(),btf_params(p)[a.getArgNo()].type))return false;
  return true;
 };
 unsigned changed=ebpfos::native_set::bindCallbackFormalCalls(*module,list,types,match);
 for(auto &[alias,target]:list.sources)if(StringRef(alias).ends_with(".source-callback"))
  if(auto *source=module->getFunction(alias);source&&source->isDeclaration()&&!source->use_empty()) {
   auto ids=types.image.find(BTF_KIND_FUNC,target);
   auto *body=module->getFunction(target);
   if(ids.size()!=1 || !body || body->getFunctionType()!=source->getFunctionType() ||
       !match(types,*source,types.image.type(types.image.type(ids[0])->type)) ||
       !types.describesParameter(types.image.type(ids[0])->type,source->getSubprogram()->getType()))return 4;
   source->replaceAllUsesWith(body);source->eraseFromParent();
  }
 if(verifyModule(*module,&errs()))return 5;
 std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 6;WriteBitcodeToFile(*module,output);
 outs()<<changed<<"\n";
}
