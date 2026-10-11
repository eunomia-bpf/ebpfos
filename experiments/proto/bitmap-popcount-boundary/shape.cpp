// SPDX-License-Identifier: GPL-2.0-only
// Diagnostic LLVM outline: two ctpop sites share one noinline scalar body.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
using namespace llvm;

static void makeLocal(Module &m, Function &f) {
 f.setLinkage(GlobalValue::InternalLinkage);
 auto *sp=f.getSubprogram();
 auto *local=DISubprogram::getDistinct(m.getContext(),sp->getScope(),sp->getName(),sp->getLinkageName(),
  sp->getFile(),sp->getLine(),sp->getType(),sp->getScopeLine(),sp->getContainingType(),
  sp->getVirtualIndex(),sp->getThisAdjustment(),sp->getFlags(),
  sp->getSPFlags()|DISubprogram::SPFlagLocalToUnit,sp->getUnit(),sp->getTemplateParams(),
  sp->getDeclaration(),nullptr,sp->getThrownTypes(),sp->getAnnotations(),sp->getTargetFuncName());
 ValueToValueMapTy map; map.MD()[sp].reset(local);
 for(auto *unit:m.getNamedMetadata("llvm.dbg.cu")->operands())map.MD()[unit].reset(unit);
 local->replaceRetainedNodes(cast<MDTuple>(MapMetadata(sp->getRetainedNodes().get(),map,RF_IgnoreMissingLocals)));
 RemapFunction(f,map,RF_IgnoreMissingLocals); f.setSubprogram(local);
}

int main(int argc,char **argv) {
 if(argc!=6)return 2;
 LLVMContext c; SMDiagnostic diagnostic;
 auto m=parseIRFile(argv[1],diagnostic,c);
 if(!m){diagnostic.print(argv[0],errs());return 3;}
 auto *root=m->getFunction("__bitmap_weight");if(!root || root->arg_size()!=2)return 4;
 StringRef shape(argv[2]),linkage(argv[3]),bound(argv[4]);
 if(shape!="inline" && shape!="global_helper" && shape!="static_helper")return 5;
 if(linkage!="native" && linkage!="static" && linkage!="global")return 6;
 SmallVector<CallInst*,4> sites;
 for(auto &bb:*root)for(auto &i:bb)
  if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction() &&
     call->getCalledFunction()->getIntrinsicID()==Intrinsic::ctpop)sites.push_back(call);
 if(sites.size()!=2)return 7;
 Function *helper=nullptr;
 if(shape!="inline") {
  helper=Function::Create(FunctionType::get(Type::getInt64Ty(c),{Type::getInt64Ty(c)},false),
   shape=="global_helper"?GlobalValue::ExternalLinkage:GlobalValue::InternalLinkage,"word_popcount",*m);
  helper->addFnAttr(Attribute::NoInline); helper->addFnAttr(Attribute::NoUnwind);
  helper->addFnAttr(Attribute::WillReturn); helper->addFnAttr(Attribute::NoFree);
  helper->addFnAttr(Attribute::NoSync); helper->addFnAttr(Attribute::NoRecurse);
  helper->setMemoryEffects(MemoryEffects::none());
  DIBuilder debug(*m);
  auto *file=debug.createFile("popcount-boundary", ".");
  debug.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM outline prototype",false,"",0);
  auto *u64=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
  auto *type=debug.createSubroutineType(debug.getOrCreateTypeArray({u64,u64}));
  auto flags=DISubprogram::SPFlagDefinition;
  if(shape=="static_helper")flags|=DISubprogram::SPFlagLocalToUnit;
  auto *sp=debug.createFunction(file,"word_popcount","word_popcount",file,1,type,1,
                                DINode::FlagPrototyped,flags);
  helper->setSubprogram(sp);
  helper->getArg(0)->setName("word");
  debug.createParameterVariable(sp,"word",1,file,1,u64,true);
  IRBuilder<> b(BasicBlock::Create(c,"entry",helper));
  b.SetCurrentDebugLocation(DILocation::get(c,1,1,sp));
  auto *pop=Intrinsic::getDeclaration(m.get(),Intrinsic::ctpop,{b.getInt64Ty()});
  b.CreateRet(b.CreateCall(pop,{helper->getArg(0)}));debug.finalize();
  for(auto *site:sites) {
   IRBuilder<> at(site);at.SetCurrentDebugLocation(site->getDebugLoc());
   auto *call=at.CreateCall(helper,{site->getArgOperand(0)});
   call->copyMetadata(*site);site->replaceAllUsesWith(call);site->eraseFromParent();
  }
 }
 if(linkage=="native") {
  std::string prefix=shape=="inline"?"native_bitmap_inline":"native_bitmap_outlined";
  for(auto &f:*m)if(!f.isDeclaration())
   f.setName(&f==root?prefix:prefix+"_"+f.getName().str());
 } else {
  if(linkage=="static")makeLocal(*m,*root);
  auto *entry=m->getFunction("__wk_load_test");if(!entry)return 8;
  unsigned calls=0;uint64_t maximum=0;
  if(bound!="unbounded" && (bound.getAsInteger(10,maximum) || maximum>=UINT32_MAX))return 9;
  for(auto &bb:*entry)for(auto &i:bb)
   if(auto *call=dyn_cast<CallInst>(&i);call && call->getCalledFunction()==root) {
    calls++;
    if(bound!="unbounded") {
     IRBuilder<> b(call);b.SetCurrentDebugLocation(call->getDebugLoc());
     call->setArgOperand(0,b.CreateURem(call->getArgOperand(0),b.getInt32(maximum+1),"caller.bits"));
    }
   }
  if(calls!=1)return 10;
 }
 if(verifyModule(*m,&errs()))return 11;
 outs()<<"shape,root_linkage,caller_max_bits,popcount_sites,helper_parameters\n"
       <<shape<<','<<linkage<<','<<bound<<",2,"<<(helper?1:0)<<'\n';
 std::error_code ec;raw_fd_ostream out(argv[5],ec);if(ec)return 12;
 WriteBitcodeToFile(*m,out);
}
