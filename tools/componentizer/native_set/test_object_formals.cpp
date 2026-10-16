// SPDX-License-Identifier: GPL-2.0-only
// User-space family driver: resolve checked aliases to their native C entries.
#include "object_formal_calls.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/ModRef.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char**argv){if(argc==3 && StringRef(argv[1])=="--audit") {LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[2],e,c);if(!m)return 2;unsigned n=0;for(auto&f:*m)if(f.getName().starts_with("__ebpfos_native_object_")){if(!isModSet(f.getMemoryEffects().getModRef(IRMemLocation::Other)))return 7;++n;}outs()<<"global_effects="<<n<<'\n';return !n;}if(argc!=5)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 2;ebpfos::ImageTypes types(argv[2],m->getDataLayout());auto list=ebpfos::native_set::read(argv[3]);auto match=[](ebpfos::ImageTypes&t,Type*v,unsigned id){if(!id)return v->isVoidTy();auto*n=t.image.type(t.image.strip(id));return n&&((btf_is_ptr(n)&&v->isPointerTy()&&!v->getPointerAddressSpace())||((btf_is_int(n)||btf_is_enum(n)||btf_is_enum64(n))&&(v->isIntegerTy(n->size*8)||(btf_is_int(n)&&(btf_int_encoding(n)&BTF_INT_BOOL)&&v->isIntegerTy(1)))));};
unsigned n=ebpfos::native_set::bindObjectFormalCalls(*m,list,types,match);
for(auto&f:*m)if(f.isDeclaration()){auto it=list.sources.find(f.getName().str());if(it!=list.sources.end() && f.getName().ends_with(".source-object")){f.setCallingConv(CallingConv::C);for(User *u:f.users()){auto *call=dyn_cast<CallInst>(u);if(!call || call->getCalledFunction()!=&f)return 5;call->setCallingConv(CallingConv::C);}f.setName(it->second);}}for(auto&g:m->globals())if(g.getName()=="fixed" && g.hasInitializer())g.setLinkage(GlobalValue::AvailableExternallyLinkage);if(verifyModule(*m,&errs()))return 3;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 4;WriteBitcodeToFile(*m,out);outs()<<"restored_calls="<<n<<'\n';}
