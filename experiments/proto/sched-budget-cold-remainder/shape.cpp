// SPDX-License-Identifier: GPL-2.0-only
// Peel one iteration and outline the remaining loop. Keep ordinary MAY_GOTO.
#include "tools/componentizer/idioms/checked_loop_backedges.h"
#include "tools/componentizer/component_link/exception_paths.h"
#include "llvm/Analysis/AssumptionCache.h"
#include "llvm/Analysis/TargetLibraryInfo.h"
#include "llvm/Transforms/Utils/LoopPeel.h"
#include "llvm/Transforms/Utils/CodeExtractor.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/Verifier.h"
#include "llvm/IR/DIBuilder.h"
#include "llvm/IR/IntrinsicInst.h"
#include "llvm/IR/DebugInfo.h"
#include "llvm/Support/FileSystem.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/Support/JSON.h"
using namespace llvm;
static void checkedEdges(Function &f) {
 DominatorTree tree(f);LoopInfo loops(tree);SmallVector<std::pair<BasicBlock *,BasicBlock *>,4> edges;
 for(auto *loop:loops.getLoopsInPreorder()){
  SmallVector<BasicBlock *,4> latches;loop->getLoopLatches(latches);
  for(auto *latch:latches)edges.push_back({latch,loop->getHeader()});
 }
 if(edges.size()!=1)report_fatal_error("expected one remaining natural backedge");
 IRBuilder<> builder(BasicBlock::Create(f.getContext(),"budget.exhausted",&f));
 builder.CreateRet(ConstantInt::get(f.getReturnType(),uint64_t(int64_t(-110))));
 auto *failed=builder.GetInsertBlock();
 for(auto [latch,header]:edges){auto *gate=SplitEdge(latch,header);
  auto *normal=BasicBlock::Create(f.getContext(),"budget.continue",&f,header);
  builder.SetInsertPoint(normal);builder.CreateBr(header);header->replacePhiUsesWith(gate,normal);
  auto *old=gate->getTerminator();builder.SetInsertPoint(old);auto *type=FunctionType::get(builder.getVoidTy(),false);
  builder.CreateCallBr(type,InlineAsm::get(type,ebpfos::CheckedLoopBackedges::assembly,"!i",true),normal,{failed});old->eraseFromParent();
 }
}
static void primitiveDebug(Module &module,Function &function,DICompileUnit *unit) {
 stripDebugInfo(function);
 DIBuilder debug(module);auto *file=debug.createFile("outlined-loop","prototype");
 auto *u32=debug.createBasicType("unsigned",32,dwarf::DW_ATE_unsigned);
 auto *u64=debug.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);
 auto describe=[&](Type *t)->DIType *{if(t->isIntegerTy(32))return u32;if(t->isIntegerTy(64))return u64;
  if(t->isPointerTy())return debug.createPointerType(u64,64);report_fatal_error("unsupported extracted value");};
 SmallVector<Metadata *,6> signature{describe(function.getReturnType())};for(auto &arg:function.args())signature.push_back(describe(arg.getType()));
 auto *scope=debug.createFunction(file,function.getName(),function.getName(),file,1,
  debug.createSubroutineType(debug.getOrCreateTypeArray(signature)),1,DINode::FlagPrototyped,
  DISubprogram::SPFlagDefinition|(function.hasLocalLinkage()?DISubprogram::SPFlagLocalToUnit:DISubprogram::SPFlagZero));
 scope->replaceUnit(unit);function.setSubprogram(scope);
 SmallVector<Instruction *,8> obsolete;for(auto &i:instructions(function)){
  if(isa<DbgInfoIntrinsic>(i))obsolete.push_back(&i);else i.setDebugLoc(DILocation::get(module.getContext(),1,0,scope));}
 for(auto *i:obsolete)i->eraseFromParent();SmallVector<Metadata *,5> retained;
 for(auto &arg:function.args()){auto *parameter=debug.createParameterVariable(scope,"arg"+std::to_string(arg.getArgNo()),arg.getArgNo()+1,file,1,describe(arg.getType()),true);
  retained.push_back(parameter);debug.insertDbgValueIntrinsic(&arg,parameter,debug.createExpression(),DILocation::get(module.getContext(),1,0,scope),&*function.getEntryBlock().begin());}
 debug.finalize();scope->replaceRetainedNodes(debug.getOrCreateArray(retained));
}
int main(int argc,char **argv){if(argc!=3)return 2;LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[1],error,context);if(!module)return 3;
 auto *cold=module->getFunction("loop_cold");if(!cold)return 4;
 DominatorTree tree(*cold);LoopInfo loops(tree);if(loops.getTopLevelLoops().size()!=1)return 5;
 AssumptionCache assumptions(*cold);TargetLibraryInfoImpl implementation(Triple(module->getTargetTriple()));TargetLibraryInfo library(implementation);
 ScalarEvolution evolution(*cold,library,assumptions,tree,loops);
 ValueToValueMapTy peeled;
 if(!peelLoop(*loops.begin(),1,&loops,&evolution,tree,&assumptions,true,peeled))return 6;
 // Recompute LoopInfo after peeling, before asking LLVM to extract its region.
 tree.recalculate(*cold);loops.releaseMemory();loops.analyze(tree);if(loops.getTopLevelLoops().size()!=1)return 7;
 CodeExtractorAnalysisCache cache(*cold);CodeExtractor extractor(tree,**loops.begin(),false,nullptr,nullptr,&assumptions,"remainder");
 SetVector<Value *> inputs,outputs;auto *old=extractor.extractCodeRegion(cache,inputs,outputs);
 if(!old||!old->getReturnType()->isVoidTy()||outputs.size()!=1||old->arg_size()>5)return 8;
 // Use a separate status return. The source result stays in the extracted
 // loop's existing scalar output slot and is read only after status==0.
 SmallVector<Type *,5> parameters;for(auto &a:old->args())parameters.push_back(a.getType());
 auto *helper=Function::Create(FunctionType::get(Type::getInt32Ty(context),parameters,false),GlobalValue::InternalLinkage,"loop_remainder",*module);
 helper->setCallingConv(old->getCallingConv());helper->setAttributes(old->getAttributes());
 helper->addFnAttr(Attribute::NoInline);helper->removeFnAttr(Attribute::AlwaysInline);
 ValueToValueMapTy values;auto ai=helper->arg_begin();for(auto &a:old->args())values[&a]=&*ai++;
 SmallVector<ReturnInst *,4> returns;CloneFunctionInto(helper,old,values,CloneFunctionChangeType::LocalChangesOnly,returns);
 for(auto *ret:returns){IRBuilder<> b(ret);b.CreateRet(b.getInt32(0));ret->eraseFromParent();}
 SmallVector<CallInst *,2> calls;for(auto *user:old->users())if(auto *call=dyn_cast<CallInst>(user))calls.push_back(call);else return 9;
 if(calls.size()!=1)return 10;
 for(auto *call:calls){IRBuilder<> b(call);SmallVector<Value *,5> arguments(call->args());
  auto *status=b.CreateCall(helper,arguments,"budget.status");status->setCallingConv(helper->getCallingConv());
  auto *failed=SplitBlockAndInsertIfThen(b.CreateICmpNE(status,b.getInt32(0)),call,true);IRBuilder<> failure(failed);
  failure.CreateRet(ConstantInt::get(cold->getReturnType(),uint64_t(int64_t(-110))));failed->eraseFromParent();call->eraseFromParent();
 }
 old->eraseFromParent();checkedEdges(*helper);checkedEdges(*module->getFunction("loop_checked"));
 auto *unit=cold->getSubprogram()->getUnit();
 primitiveDebug(*module,*helper,unit);
 // Keep the first outlined form as a paired control. The second form sinks
 // its compiler-created, private scalar output store to normal exit.
 ValueToValueMapTy helperMap;auto *sunkHelper=CloneFunction(helper,helperMap);sunkHelper->setName("loop_remainder_sunk");
 auto *output=sunkHelper->getArg(sunkHelper->arg_size()-1);StoreInst *store=nullptr;ReturnInst *success=nullptr;
 for(auto *user:output->users()){
  auto *candidate=dyn_cast<StoreInst>(user);
  if(!candidate||candidate->getPointerOperand()!=output||!candidate->isSimple()||!candidate->getValueOperand()->getType()->isIntegerTy(64)||store)return 13;
  store=candidate;
 }
 for(auto &i:instructions(sunkHelper))if(auto *ret=dyn_cast<ReturnInst>(&i))if(auto *value=dyn_cast<ConstantInt>(ret->getReturnValue());value&&value->isZero()){
  if(success)return 14;success=ret;
 }
 if(!store||!success)return 15;DominatorTree outputTree(*sunkHelper);
 auto *value=dyn_cast<Instruction>(store->getValueOperand());if(!value||!outputTree.dominates(value,success))return 16;
 store->moveBefore(success);
 auto *sunk=module->getFunction("loop_cold_sunk");if(!sunk)return 17;
 sunk->deleteBody();sunk->setAttributes(cold->getAttributes());ValueToValueMapTy callerMap;
 callerMap[cold->getArg(0)]=sunk->getArg(0);callerMap[helper]=sunkHelper;returns.clear();
 CloneFunctionInto(sunk,cold,callerMap,CloneFunctionChangeType::LocalChangesOnly,returns);
 primitiveDebug(*module,*sunkHelper,unit);primitiveDebug(*module,*sunk,unit);
 SmallPtrSet<Function *,8> changed{cold,helper,sunk,sunkHelper,module->getFunction("loop_checked")};component_link::invalidateFailureEffects(*module,changed);
 if(verifyModule(*module,&errs()))return 11;
 std::error_code ec;raw_fd_ostream out(argv[2],ec);if(ec)return 12;WriteBitcodeToFile(*module,out);
 outs()<<json::Value(json::Object{{"peeled_iterations",1},{"loop_inputs",int64_t(inputs.size())},{"loop_outputs",int64_t(outputs.size())},{"helper_arguments",int64_t(helper->arg_size())},{"output_slot_bytes",8},{"failure_status",-110},{"stock_budget_backedges",3},{"sunk_output_stores",1}})<<'\n';return 0;
}
