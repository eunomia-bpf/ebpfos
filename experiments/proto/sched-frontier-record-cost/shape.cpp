// SPDX-License-Identifier: GPL-2.0-only
// Inline complete checked readers of an existing bounded formal argument.
#pragma push_macro("main")
#undef main
#define main prior_shape_main
#include "../sched-cpu-query-cost/shape.cpp"
#undef main
#pragma pop_macro("main")
#include <bpf/btf.h>
#include <bpf/libbpf.h>
static uint64_t extent(Argument &a,btf *types){
 for(auto key:{"ebpfos.record.writer.extent","ebpfos.enclosing.writer.extent"}){auto attr=a.getParent()->getAttributes().getParamAttr(a.getArgNo(),key);uint64_t n=0;if(attr.isStringAttribute()&&!attr.getValueAsString().getAsInteger(10,n)&&n)return n;}
 auto id=a.getParent()->getAttributes().getParamAttr(a.getArgNo(),"ebpfos.btf.pointee");uint32_t n=0;if(!a.getParent()->getAttributes().hasParamAttr(a.getArgNo(),"ebpfos.typed.object")||!id.isStringAttribute()||id.getValueAsString().getAsInteger(10,n)||!n)return 0;auto size=btf__resolve_size(types,n);return size>0?size:0;
}
static SmallVector<CallInst*,32> candidates(Module &m,btf *types){
 SmallVector<CallInst*,32> result;
 for(auto &f:m)for(auto &i:instructions(f))if(auto *call=dyn_cast<CallInst>(&i)){
  auto *callee=call->getCalledFunction();if(!callee||callee->isDeclaration()||!callee->hasFnAttribute("ebpfos.checked.read")||call->isMustTailCall()||call->hasOperandBundles()||call->arg_size()!=5)continue;
  int64_t offset=0;auto *arg=dyn_cast<Argument>(GetPointerBaseWithConstantOffset(call->getArgOperand(0),offset,m.getDataLayout()));if(!arg||arg->getParent()!=&f||offset<0)continue;
  uint64_t bytes=0;bool valid=true;unsigned loads=0;
  for(auto &j:instructions(callee)){
   if(auto *load=dyn_cast<LoadInst>(&j)){auto size=m.getDataLayout().getTypeStoreSize(load->getType());if(load->getPointerOperand()!=callee->getArg(0)||load->isAtomic()||load->isVolatile()||size.isScalable())valid=false;else bytes=size.getFixedValue();loads++;}
   else if(j.mayWriteToMemory()&&!isa<DbgInfoIntrinsic>(j)){auto *trap=dyn_cast<CallInst>(&j);if(!trap||!trap->isInlineAsm()||!trap->getMetadata("ebpfos.koperation.func")||!isa<UnreachableInst>(trap->getParent()->getTerminator()))valid=false;}
  }
  uint64_t bound=extent(*arg,types);if(valid&&loads==1&&bytes&&uint64_t(offset)<=bound&&bytes<=bound-uint64_t(offset))result.push_back(call);
 }return result;
}
int main(int argc,char **argv){
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m)return 3;auto *b=btf__parse(argv[2],nullptr);if(libbpf_get_error(b))return 4;StringRef mode=argv[3];if(mode!="clean"&&mode!="inline")return 5;auto calls=candidates(*m,b);btf__free(b);if(calls.empty())return 6;
 SmallPtrSet<Function*,32> changed;outs()<<"function,reader,argument,offset\n";
 for(auto *call:calls){int64_t off=0;auto *a=cast<Argument>(GetPointerBaseWithConstantOffset(call->getArgOperand(0),off,m->getDataLayout()));outs()<<call->getFunction()->getName()<<','<<call->getCalledFunction()->getName()<<','<<a->getArgNo()<<','<<off<<'\n';changed.insert(call->getFunction());}
 if(mode=="inline")for(auto *call:calls){InlineFunctionInfo info;auto r=InlineFunction(*call,info);if(!r.isSuccess()){errs()<<r.getFailureReason()<<'\n';return 7;}}
 PassBuilder pb;LoopAnalysisManager la;FunctionAnalysisManager fa;CGSCCAnalysisManager ca;ModuleAnalysisManager ma;pb.registerLoopAnalyses(la);pb.registerFunctionAnalyses(fa);pb.registerCGSCCAnalyses(ca);pb.registerModuleAnalyses(ma);pb.crossRegisterProxies(la,fa,ca,ma);
 for(auto *f:changed){FunctionPassManager pm;pm.addPass(InstCombinePass());pm.addPass(SimplifyCFGPass());pm.run(*f,fa);}
 if(verifyModule(*m,&errs()))return 8;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 9;WriteBitcodeToFile(*m,out);return 0;
}
