// SPDX-License-Identifier: GPL-2.0-only
// Specialize a checked task input; preserve the general body as a control.
#define main earlier_link_main
#include "../../native-abi/sched-typed-set-binding/link.cpp"
#undef main
#include <llvm/IR/IntrinsicInst.h>
#include <llvm/Analysis/ValueTracking.h>
#include <llvm/Transforms/Scalar/SimplifyCFG.h>
#include <llvm/Transforms/InstCombine/InstCombine.h>
#include <llvm/Passes/PassBuilder.h>
static void trusted(Function &f,bool simplify=true){auto &m=*f.getParent();auto &c=m.getContext();DIBuilder d(m,true);auto *sp=f.getSubprogram();SmallVector<Metadata*,8> nodes;DenseMap<DILocalVariable*,DILocalVariable*> changed;
 auto tags=d.getOrCreateArray({MDTuple::get(c,{MDString::get(c,"btf_decl_tag"),MDString::get(c,"arg:trusted")})});
 for(auto *node:sp->getRetainedNodes()){auto *v=dyn_cast<DILocalVariable>(node);if(v&&v->getArg()==1){auto *n=d.createParameterVariable(sp,v->getName(),1,v->getFile(),v->getLine(),v->getType(),false,v->getFlags(),tags);changed[v]=n;nodes.push_back(n);}else nodes.push_back(node);}
 if(changed.empty())report_fatal_error("missing original named pointer argument");sp->replaceRetainedNodes(d.getOrCreateArray(nodes));for(auto &bb:f)for(auto &i:bb){if(auto *v=dyn_cast<DbgVariableIntrinsic>(&i))if(changed.count(v->getVariable()))v->setVariable(changed[v->getVariable()]);for(auto &v:i.getDbgValueRange())if(changed.count(v.getVariable()))v.setVariable(changed[v.getVariable()]);}d.finalize();if(!simplify)return;f.addParamAttr(0,Attribute::NonNull);
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerModuleAnalyses(ma);pb.registerCGSCCAnalyses(ca);pb.registerFunctionAnalyses(fa);pb.registerLoopAnalyses(la);pb.crossRegisterProxies(la,fa,ca,ma);FunctionPassManager passes;passes.addPass(InstCombinePass());passes.addPass(SimplifyCFGPass());passes.run(f,fa);f.removeParamAttr(0,Attribute::NonNull);
}
int main(int argc,char **argv){
 if(argc!=6)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m){e.print(argv[0],errs());return 3;}auto *f=m->getFunction(argv[2]);if(!f||f->isDeclaration())return 4;StringRef mode=argv[3];
 relocate(*m,argv[4]);unsigned offset=0,width=0,count=0;
 for(auto &bb:*f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i)){int64_t delta=0;auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),delta,m->getDataLayout());if(base!=f->getArg(0)||delta<0||!load->getType()->isIntegerTy(32))report_fatal_error("not a single task word read");offset=delta;width=4;count++;}if(count!=1)report_fatal_error("expected one original task word read");
 if(mode=="trusted-guard")trusted(*f,false);else if(mode=="trusted"||mode=="trusted-null")trusted(*f);else if(mode!="base")return 5;
 f->setSection(".text");f->setLinkage(GlobalValue::ExternalLinkage);f->addFnAttr(Attribute::NoInline);
 {
  IRBuilder<> b(c);auto *root=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"root",*m);root->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",root));Value *task=mode=="trusted-null"?static_cast<Value*>(ConstantPointerNull::get(b.getPtrTy())):b.CreateCall(FunctionType::get(b.getPtrTy(),false),ConstantExpr::getIntToPtr(b.getInt64(158),b.getPtrTy()),{});SmallVector<Value*,4> args;for(auto &a:f->args())args.push_back(a.getType()->isPointerTy()?task:ConstantInt::get(a.getType(),0));auto *call=b.CreateCall(f,args);call->setCallingConv(f->getCallingConv());b.CreateRet(b.CreateZExtOrTrunc(call,b.getInt32Ty()));describe(*root);
  auto *license=ConstantDataArray::getString(c,"GPL");auto *g=new GlobalVariable(*m,license->getType(),false,GlobalValue::ExternalLinkage,license,"task_cost_license");g->setSection("license");
  if(auto *units=m->getNamedMetadata("llvm.dbg.cu"))for(auto *node:units->operands())if(auto *cu=dyn_cast<DICompileUnit>(node)){cu->replaceRetainedTypes(nullptr);cu->replaceGlobalVariables(nullptr);cu->replaceImportedEntities(nullptr);cu->replaceEnumTypes(nullptr);cu->replaceMacros(nullptr);}
  ModuleAnalysisManager analysis;GlobalDCEPass().run(*m,analysis);StripDeadDebugInfoPass().run(*m,analysis);if(verifyModule(*m,&errs()))return 6;std::error_code ec;raw_fd_ostream out(argv[5],ec);if(ec)return 7;WriteBitcodeToFile(*m,out);outs()<<"task_read,"<<offset<<','<<width<<'\n';return 0;
 }
}
