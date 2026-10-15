// SPDX-License-Identifier: GPL-2.0-only
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
using namespace llvm;
static void privateFunction(Function &f){
 f.setLinkage(GlobalValue::InternalLinkage);f.setSection("");
 f.removeFnAttr("fentry-call");f.removeFnAttr("target-cpu");f.removeFnAttr("target-features");f.removeFnAttr("tune-cpu");
 // Private helpers verify in the actual caller context, with accurate linkage.
 stripDebugInfo(f);DIBuilder d(*f.getParent());auto *file=d.createFile("bound-entry-cost",".");
 d.createCompileUnit(dwarf::DW_LANG_C,file,"Prototype private helper",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 auto describe=[&](Type *t)->DIType*{if(t->isVoidTy())return nullptr;if(t->isPointerTy())return d.createPointerType(u64,64);unsigned bits=t->getIntegerBitWidth();return bits==64?u64:d.createBasicType(("unsigned_"+Twine(bits)).str(),bits,dwarf::DW_ATE_unsigned);};
 SmallVector<Metadata*,8> types;types.push_back(describe(f.getReturnType()));
 for(auto &arg:f.args())types.push_back(describe(arg.getType()));
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray(types)),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
 f.setSubprogram(sp);unsigned index=1;for(auto &arg:f.args()){arg.setName("arg"+Twine(index));d.createParameterVariable(sp,arg.getName(),index,file,1,describe(arg.getType()),true);index++;}d.finalize();for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(f.getContext(),1,1,sp));
}
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic e;
 auto m=parseIRFile(argv[1],e,c),s=parseIRFile(argv[2],e,c);if(!m||!s){e.print(argv[0],errs());return 3;}
 unsigned mode=std::stoul(argv[3]);
 m->setDataLayout(s->getDataLayout());m->setTargetTriple("bpf");
 if(mode==1){
  auto *src=s->getFunction("randomize_page"),*dst=m->getFunction("arithmetic");ValueToValueMapTy map;
  for(unsigned i=0;i<2;i++)map[src->getArg(i)]=dst->getArg(i);
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(dst,src,map,CloneFunctionChangeType::DifferentModule,returns);
  SmallVector<CallInst*,2> calls;for(auto &b:*dst)for(auto &i:b)if(auto *call=dyn_cast<CallInst>(&i))if(auto *f=call->getCalledFunction();f&&f->getName()=="get_random_u64")calls.push_back(call);
  for(auto *call:calls){call->replaceAllUsesWith(dst->getArg(2));call->eraseFromParent();}
  dst->setAttributes(AttributeList());dst->addFnAttr(Attribute::NoInline);privateFunction(*dst);
  IRBuilder<> keep(&*dst->getEntryBlock().getFirstInsertionPt());keep.CreateCall(InlineAsm::get(FunctionType::get(keep.getVoidTy(),false),"","~{memory}",true));
 }else if(mode==3||mode==4){
  // Full frozen RT module is supplied for mode 4; original source for mode 3.
  if(auto *used=s->getGlobalVariable("llvm.used"))used->eraseFromParent();
  if(auto *used=s->getGlobalVariable("llvm.compiler.used"))used->eraseFromParent();
  if(auto *license=s->getGlobalVariable("random_link_license"))license->eraseFromParent();
  StringRef root=mode==3?"randomize_page":"rt_random_link";
  for(auto &f:*s)if(!f.isDeclaration()&&f.getName()!=root)privateFunction(f);
  if(Linker::linkModules(*m,std::move(s)))return 4;
  privateFunction(*m->getFunction(root));
  m->getFunction(root)->addFnAttr(Attribute::NoInline);
  if(mode==4){
   // Reset only diagnostic sample capacity, before the outer clock bracket.
   auto *samples=m->getGlobalVariable("random_samples",true);
   IRBuilder<> reset(&*m->getFunction("measure")->getEntryBlock().getFirstInsertionPt());reset.CreateStore(reset.getInt64(0),samples);
   // Keep the read calls, but give each statically distinct pointer use its
   // own instruction. The verifier cannot attach two different pointer
   // descriptions to the same shared load instruction in this caller form.
   auto *read=m->getFunction("__ebpfos_read_64_a8");SmallVector<CallInst*,8> sites;
   for(auto &u:read->uses())if(auto *call=dyn_cast<CallInst>(u.getUser()))sites.push_back(call);
   unsigned index=0;for(auto *call:sites){ValueToValueMapTy map;auto *copy=CloneFunction(read,map);copy->setName("read_at_site_"+Twine(index++));privateFunction(*copy);copy->addFnAttr(Attribute::NoInline);call->setCalledFunction(copy);}
  }
 }
 std::error_code ec;raw_fd_ostream out(argv[4],ec,sys::fs::OF_None);if(ec)return 5;WriteBitcodeToFile(*m,out);return 0;
}
