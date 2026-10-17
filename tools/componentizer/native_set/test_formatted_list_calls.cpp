// SPDX-License-Identifier: GPL-2.0-only
// Family driver only: normal product imports subsequently check the image ABI.
#include "formatted_list_calls.h"
#include "string_contract_calls.h"
#include "null_formal_calls.h"
#include "../btf_debug_types.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=5 && (argc!=6 || (StringRef(argv[5])!="compose" && StringRef(argv[5])!="project")))return 2;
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
  // The tiny family input has no Clang declaration scope. Model the normal
  // importer's BTF declaration recovery; this is not a source admission check.
  DIBuilder debug(*module,true);auto *file=debug.createFile("family", ".");
  for(Function &f:*module)if(f.isDeclaration() && !f.isIntrinsic() && !f.getSubprogram()) {
    auto ids=types.image.find(BTF_KIND_FUNC,f.getName());if(ids.size()!=1)continue;
    auto *p=types.image.type(types.image.type(ids[0])->type);if(!p || !btf_is_func_proto(p) || !match(types,f,p))continue;
    ebpfos::DebugTypes imported(types,debug,file,true);SmallVector<Metadata *,8> sig{imported.get(p->type)};
    for(unsigned i=0;i<btf_vlen(p);++i)sig.push_back(imported.get(btf_params(p)[i].type));
    if(!imported.supported)continue;auto *description=debug.createSubroutineType(debug.getOrCreateTypeArray(sig));
    f.setSubprogram(DISubprogram::get(context,file,f.getName(),f.getName(),file,1,description,1,nullptr,0,0,DINode::FlagPrototyped,DISubprogram::SPFlagZero,nullptr));
  }
  debug.finalize();
  if(argc==6) {
    ebpfos::native_set::bindStringContractCalls(*module,list,types,match);
    ebpfos::native_set::bindNullFormalCalls(*module,list,types,match);
  }
  unsigned count=argc==6 && StringRef(argv[5])=="project"?0:
      ebpfos::native_set::bindFormattedListCalls(*module,list,types,match);
  for(Function &f:*module)if(f.isDeclaration() && f.getName().contains(".source-")) {
    auto found=list.sources.find(f.getName().str());if(found!=list.sources.end())f.setName(found->second);
  }
  if(verifyModule(*module,&errs()))return 3;
  std::error_code io;raw_fd_ostream out(argv[4],io);if(io)return 4;WriteBitcodeToFile(*module,out);
  outs()<<"bound_calls="<<count<<'\n';
}
