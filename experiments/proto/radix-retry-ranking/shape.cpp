// SPDX-License-Identifier: GPL-2.0-only
// Prototype: native observation hooks, static linkage, or partial inner unroll.
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/DebugInfoMetadata.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/Dominators.h"
#include "llvm/Analysis/LoopInfo.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/ScalarEvolution.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/Analysis/TargetTransformInfo.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Transforms/Utils/ValueMapper.h"
#include "llvm/Transforms/Utils/UnrollLoop.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=4)return 2;
 LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);
 if(!m){err.print(argv[0],errs());return 3;}
 auto *f=m->getFunction("__radix_tree_lookup");if(!f || f->arg_size()!=4)return 4;
 const auto &dl=m->getDataLayout();
 auto *root=StructType::getTypeByName(c,"struct.xarray"),*node=StructType::getTypeByName(c,"struct.xa_node");
 if(!root || !node)return 5;
 outs()<<"root_bytes,head_offset,node_bytes,slots_offset,shift_offset\n"
  <<dl.getTypeAllocSize(root)<<','<<dl.getStructLayout(root)->getElementOffset(2)<<','
  <<dl.getTypeAllocSize(node)<<','<<dl.getStructLayout(node)->getElementOffset(7)<<','
  <<dl.getStructLayout(node)->getElementOffset(0)<<'\n';
 StringRef mode(argv[2]);
 if(mode=="native" || mode=="observe") {
  f->setName(mode=="native"?"saved_lookup":"observed_lookup");
  if(mode=="observe") {
   auto hook=m->getOrInsertFunction("observed_load",FunctionType::get(PointerType::getUnqual(c),{PointerType::getUnqual(c)},false));
   SmallVector<LoadInst*,8> loads;
   for(auto &bb:*f)for(auto &i:bb)
    if(auto *l=dyn_cast<LoadInst>(&i);l && l->isVolatile() && l->getType()->isPointerTy())loads.push_back(l);
   if(loads.size()!=3)return 6;
   for(auto *l:loads){IRBuilder<> b(l);auto *call=b.CreateCall(hook,{l->getPointerOperand()});l->replaceAllUsesWith(call);l->eraseFromParent();}
   outs()<<"observed_volatile_pointer_load_sites,"<<loads.size()<<'\n';
  }
 } else if(mode=="static") {
  f->setLinkage(GlobalValue::InternalLinkage);auto *sp=f->getSubprogram();if(!sp)return 7;
  auto *local=DISubprogram::getDistinct(c,sp->getScope(),sp->getName(),sp->getLinkageName(),sp->getFile(),sp->getLine(),sp->getType(),sp->getScopeLine(),sp->getContainingType(),sp->getVirtualIndex(),sp->getThisAdjustment(),sp->getFlags(),sp->getSPFlags()|DISubprogram::SPFlagLocalToUnit,sp->getUnit(),sp->getTemplateParams(),sp->getDeclaration(),nullptr,sp->getThrownTypes(),sp->getAnnotations(),sp->getTargetFuncName());
  ValueToValueMapTy map;map.MD()[sp].reset(local);
  for(auto *unit:m->getNamedMetadata("llvm.dbg.cu")->operands())map.MD()[unit].reset(unit);
  local->replaceRetainedNodes(cast<MDTuple>(MapMetadata(sp->getRetainedNodes().get(),map,RF_IgnoreMissingLocals)));
  RemapFunction(*f,map,RF_IgnoreMissingLocals);f->setSubprogram(local);
 } else if(mode=="unroll4") {
  DominatorTree dt(*f);LoopInfo li(dt);AssumptionCache ac(*f);
  TargetLibraryInfoImpl impl;TargetLibraryInfo tli(impl);ScalarEvolution se(*f,tli,ac,dt,li);
  TargetTransformInfo tti(dl);
  if(std::distance(li.begin(),li.end())!=1)return 8;
  auto *outer=*li.begin();if(outer->getSubLoops().size()!=1)return 9;
  auto *inner=outer->getSubLoops()[0];
  auto result=UnrollLoop(inner,{4,true,false,false,false,false},&li,&se,&dt,&ac,&tti,nullptr,true);
  outs()<<"partial_unroll_result,"<<static_cast<int>(result)<<'\n';
  if(result!=LoopUnrollResult::PartiallyUnrolled)return 10;
 } else if(mode!="global")return 11;
 if(verifyModule(*m,&errs()))return 12;
 std::error_code ec;raw_fd_ostream out(argv[3],ec);if(ec)return 13;WriteBitcodeToFile(*m,out);
}
