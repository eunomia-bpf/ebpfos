// SPDX-License-Identifier: GPL-2.0-only
#include "tools/componentizer/btf_debug_types.h"
#include "tools/componentizer/native_set/forwarded_trusted_arguments.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 1;
 LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);
 if(!m){error.print(argv[0],errs());return 2;}
 ebpfos::ImageTypes types(argv[2],m->getDataLayout());
 for(Function &f:*m)if(auto *md=f.getMetadata("ebpfos.native.entry")) {
  outs()<<"NATIVE "<<f.getName()<<' ';md->print(outs());outs()<<'\n';
  auto ids=types.image.find(BTF_KIND_FUNC,f.getName());
  for(unsigned id:ids) {
   outs()<<"IMAGE "<<id<<' '<<types.image.type(id)->type;
   for(auto [flag,index,name]:types.image.storageDeclTags[id])outs()<<" TAG="<<flag<<','<<index<<','<<name;
   outs()<<'\n';
   auto *proto=types.image.type(types.image.type(id)->type);
   for(unsigned i=0;i<btf_vlen(proto);++i) {
    unsigned raw=btf_params(proto)[i].type;
    outs()<<"FORMAL "<<i<<" type="<<raw<<'\n';
    while(raw) {auto *t=types.image.type(raw);outs()<<"TYPE "<<raw<<' '<<btf_kind(t)<<' '<<types.image.name(raw)<<'\n';if(btf_is_ptr(t)||btf_is_mod(t)||btf_is_typedef(t))raw=t->type;else break;}
   }
  }
 }
 for(Function &f:*m)if(!f.isDeclaration() && f.getSubprogram()) {
  auto sig=f.getSubprogram()->getType()->getTypeArray();
  auto ids=types.image.find(BTF_KIND_FUNC,f.getName());if(ids.size()!=1)continue;
  auto *proto=types.image.type(types.image.type(ids[0])->type);
  for(unsigned i=0;i<f.arg_size() && i<btf_vlen(proto);++i) {
   auto *di=dyn_cast_or_null<DIType>(sig[i+1]);
   outs()<<"ROOT "<<f.getName()<<' '<<i<<" from="<<types.fromDebug(di)<<" layout="<<ebpfos::objectParameterLayout(types,btf_params(proto)[i].type,di)<<' ';
   if(di)di->print(outs());outs()<<'\n';
  }
 }
 DIBuilder debug(*m,true);auto *file=debug.createFile("forwarding.c","/");
 ebpfos::DebugTypes descriptions(types,debug,file,true);
 unsigned count=ebpfos::native_set::describeForwardedTrustedArguments(*m,types,
    [&](unsigned id)->DIType *{auto *type=descriptions.get(id);return descriptions.supported?type:nullptr;});
 debug.finalize();outs()<<"FORWARDED "<<count<<'\n';
 if(verifyModule(*m,&errs()))return 3;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 4;
 WriteBitcodeToFile(*m,out);
}
