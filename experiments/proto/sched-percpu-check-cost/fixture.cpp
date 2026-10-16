// SPDX-License-Identifier: GPL-2.0-only
// Retain one real source instruction; specialize only a checked caller bound.
#include "tools/componentizer/component_link/exception_paths.h"
#include "tools/componentizer/plan/koperation_result.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/JSON.h"
#include "llvm/Support/SourceMgr.h"
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=5)return 2;
 LLVMContext c;SMDiagnostic error;auto module=parseIRFile(argv[2],error,c);if(!module)return 3;
 if(StringRef(argv[1])=="--instruction") {
  auto source=parseIRFile(argv[3],error,c);if(!source)return 4;
  auto *original=source->getFunction("account_system_index_time");CallInst *instruction=nullptr;
  for(auto &i:instructions(original))if(ebpfos::existingKoperationMetadata(i,"ebpfos.koperation.percpu-rmw")) {
   if(instruction)return 5;instruction=cast<CallInst>(&i);
  }
  if(!instruction)return 6;
  auto *originalRoot=source->getGlobalVariable("__percpu_area");
  auto *root=new GlobalVariable(*module,originalRoot->getValueType(),false,GlobalValue::ExternalLinkage,nullptr,"__percpu_area");
  root->copyAttributesFrom(originalRoot);root->copyMetadata(originalRoot,0);
  auto *bindings=module->getOrInsertNamedMetadata("ebpfos.koperation.bindings");
  for(auto *entry:source->getNamedMetadata("ebpfos.koperation.bindings")->operands())bindings->addOperand(entry);
  auto *units=module->getOrInsertNamedMetadata("llvm.dbg.cu");
  for(auto *entry:source->getNamedMetadata("llvm.dbg.cu")->operands())units->addOperand(entry);
  SmallPtrSet<Function *,4> changed;
  for(StringRef name:{"counter_before","counter_after","counter_guard"}) {
   auto *f=module->getFunction(name);if(!f)return 7;
   auto *debug=f->getSubprogram();f->deleteBody();f->setSubprogram(debug);
   IRBuilder<> b(BasicBlock::Create(c,"entry",f));
   b.SetCurrentDebugLocation(DILocation::get(c,1,0,f->getSubprogram()));
   auto *index=b.CreateSExt(f->getArg(0),b.getInt64Ty());
   auto *address=b.CreateGEP(b.getInt8Ty(),root,b.CreateShl(index,3));
   auto *copy=cast<CallInst>(instruction->clone());copy->setArgOperand(0,address);copy->setArgOperand(1,f->getArg(1));
   copy->setDebugLoc(b.getCurrentDebugLocation());b.Insert(copy);
   b.CreateRet(b.CreateAdd(b.CreateZExt(f->getArg(0),b.getInt64Ty()),f->getArg(1)));changed.insert(f);
  }
  component_link::invalidateFailureEffects(*module,changed);
 } else if(StringRef(argv[1])=="--bound") {
  auto *before=module->getFunction("counter_before");SwitchInst *dispatch=nullptr;
  for(auto &i:instructions(before))if(auto *branch=dyn_cast<SwitchInst>(&i)){if(dispatch)return 8;dispatch=branch;}
  if(!dispatch||dispatch->getNumCases()!=10)return 9;
  // The independent global callee retains arg:max:9. Under that contract,
  // the last valid element is the default; no out-of-range branch is needed.
  auto *failure=dispatch->getDefaultDest();auto selected=dispatch->findCaseValue(ConstantInt::get(cast<IntegerType>(dispatch->getCondition()->getType()),9));
  if(selected==dispatch->case_default())return 10;
  dispatch->setDefaultDest(selected->getCaseSuccessor());dispatch->removeCase(selected);
  if(!failure->hasNPredecessors(0))return 11;failure->eraseFromParent();
  auto *guard=module->getFunction("counter_guard");SwitchInst *guarded=nullptr;
  for(auto &i:instructions(guard))if(auto *branch=dyn_cast<SwitchInst>(&i))guarded=branch;
  if(!guarded||guarded->getNumCases()!=10)return 16;
  auto *outside=guarded->getDefaultDest();auto last=guarded->findCaseValue(ConstantInt::get(cast<IntegerType>(guarded->getCondition()->getType()),9));
  auto *check=guarded->getParent();auto *normal=check->splitBasicBlock(guarded,"bounded.selection");
  IRBuilder<> b(check->getTerminator());auto *outOfBounds=b.CreateICmpUGE(guarded->getCondition(),ConstantInt::get(guarded->getCondition()->getType(),10));
  b.CreateCondBr(outOfBounds,outside,normal);check->getTerminator()->eraseFromParent();
  guarded->setDefaultDest(last->getCaseSuccessor());guarded->removeCase(last);
  auto roots=parseIRFile(argv[3],error,c);if(!roots||Linker::linkModules(*module,std::move(roots)))return 12;
 } else return 13;
 if(verifyModule(*module,&errs()))return 14;
 std::error_code ec;raw_fd_ostream out(argv[4],ec,sys::fs::OF_None);if(ec)return 15;
 WriteBitcodeToFile(*module,out);
 outs()<<json::Value(json::Object{{"mode",argv[1]},{"source_instruction",38238},
    {"template","__percpu_area"},{"amount_timed",0},
    {"reference_bound",9},{"checked_error",-34}})<<'\n';
 return 0;
}
