// SPDX-License-Identifier: GPL-2.0-only
#include "../btf_type_pass.cpp"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
int main(int argc,char **argv) {
  if(argc!=4)return 2;
  LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
  if(!module)return 3;
  ImageTypes types(argv[2],module->getDataLayout());if(!types.image.data)return 3;
  std::error_code ec;raw_fd_ostream output(argv[3],ec);if(ec)return 3;
  output<<"function,object_layout,use_walk,publication,writer\n";
  for(auto &function:*module) {
    if(function.isDeclaration() || function.arg_size()!=1 ||
        !function.getArg(0)->getType()->isPointerTy() || !function.getSubprogram())continue;
    auto ids=types.image.find(BTF_KIND_FUNC,function.getName());if(ids.size()!=1)return 4;
    auto *proto=types.image.type(types.image.type(ids[0])->type);
    auto descriptions=function.getSubprogram()->getType()->getTypeArray();
    if(!proto || !btf_is_func_proto(proto) || btf_vlen(proto)!=1 || descriptions.size()!=2)return 4;
    unsigned pointer=btf_params(proto)[0].type;auto *source=dyn_cast_or_null<DIType>(descriptions[1]);
    bool publication=false,writer=false;
    bool layout=ebpfos::objectParameterLayout(types,pointer,source);
    bool uses=objectParameterUses(types,*function.getArg(0),pointer,source,publication,writer);
    output<<function.getName()<<','<<layout<<','<<uses<<','<<publication<<','<<writer<<'\n';
  }
  return 0;
}
