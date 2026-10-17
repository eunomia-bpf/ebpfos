// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
#include "llvm/IR/InlineAsm.h"
#include "fixture.h"

#include "llvm/Passes/PassBuilder.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/InstCombine/InstCombine.h"
#include "llvm/Transforms/Scalar/SimplifyCFG.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
static void inlineClosure(Function &root) {
 unsigned calls=0;
 for(;;){CallBase *selected=nullptr;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *f=call->getCalledFunction();f && !f->isDeclaration())selected=call;
 if(!selected)break;InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Cannot inline actual trace-event length");calls++;}
 clearDebug(root);
 SmallVector<Instruction*,16> dead;for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<IntrinsicInst>(&i);call && (call->getIntrinsicID()==Intrinsic::lifetime_start || call->getIntrinsicID()==Intrinsic::lifetime_end))dead.push_back(call);
 for(auto *i:dead)i->eraseFromParent();
 LoopAnalysisManager lam;FunctionAnalysisManager fam;CGSCCAnalysisManager cg;ModuleAnalysisManager mam;PassBuilder pb;pb.registerModuleAnalyses(mam);pb.registerCGSCCAnalyses(cg);pb.registerFunctionAnalyses(fam);pb.registerLoopAnalyses(lam);pb.crossRegisterProxies(lam,fam,cg,mam);
 FunctionPassManager passes;passes.addPass(InstCombinePass());passes.addPass(SimplifyCFGPass());passes.run(root,fam);
 SmallVector<AllocaInst*,16> promotable;for(auto &i:root.getEntryBlock())if(auto *a=dyn_cast<AllocaInst>(&i);a && isAllocaPromotable(a))promotable.push_back(a);DominatorTree dom(root);PromoteMemToReg(promotable,dom);
 outs()<<"actual_inlined_calls,"<<calls<<"\n";
}
static void edges(Module &m,Function &f,bool native) {
 DominatorTree dom(f);LoopInfo loops(dom);auto &c=m.getContext();auto *u64=Type::getInt64Ty(c);auto marker=m.getOrInsertFunction(native?"native_edge":"probe_edge",FunctionType::get(Type::getVoidTy(c),{u64},false));
 SmallVector<std::tuple<BasicBlock*,BasicBlock*,unsigned>,64> cuts;unsigned phase=0;
 for(auto *loop:loops.getLoopsInPreorder()){phase++;SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)cuts.push_back({latch,loop->getHeader(),phase});}
 for(auto [latch,header,n]:cuts){outs()<<"original_edge,"<<n<<","<<latch->getName()<<","<<header->getName()<<"\n";auto *split=SplitEdge(latch,header);split->setName(("source.edge."+Twine(n)).str());IRBuilder<> b(split->getTerminator());b.CreateCall(marker,{b.getInt64(n)});}
 if(phase>64)report_fatal_error("Fixture phase counters too small");outs()<<"source_phases,"<<phase<<"\n";
}

static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64,u64,u64},false));
 SmallVector<Instruction*,32> access;
 for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))access.push_back(&i);
 for(auto *i:access) {
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();unsigned width=m.getDataLayout().getTypeStoreSize(type);
  if(width!=1 && width!=2 && width!=4 && width!=8)report_fatal_error("Unexpected trace-event length access");
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(type->isPointerTy()),b.getInt64(load->isVolatile())});load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else {auto *value=store->getValueOperand();b.CreateCall(writer,{address,b.getInt64(width),type->isPointerTy()?b.CreatePtrToInt(value,u64):b.CreateZExtOrTrunc(value,u64),b.getInt64(type->isPointerTy()),b.getInt64(store->isVolatile())});}
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
static void expandConstants(Instruction &instruction) {
 if(auto *phi=dyn_cast<PHINode>(&instruction)){for(unsigned i=0;i<phi->getNumIncomingValues();i++)if(auto *expr=dyn_cast<ConstantExpr>(phi->getIncomingValue(i))){auto *value=expr->getAsInstruction();value->insertBefore(phi->getIncomingBlock(i)->getTerminator());expandConstants(*value);phi->setIncomingValue(i,value);}return;}
 for(unsigned i=0;i<instruction.getNumOperands();i++)if(auto *expr=dyn_cast<ConstantExpr>(instruction.getOperand(i))){auto *value=expr->getAsInstruction();value->insertBefore(&instruction);expandConstants(*value);instruction.setOperand(i,value);}
}
static void bindClear(Module &m,Function &f,bool native) {
 auto *clear=m.getGlobalVariable("clear_seq",true);if(!clear || m.getDataLayout().getTypeAllocSize(clear->getValueType())!=24)report_fatal_error("Expected actual latched-sequence layout");
 Value *address;
 if(native){auto *store=m.getGlobalVariable("native_store");if(!store)store=new GlobalVariable(m,ArrayType::get(Type::getInt8Ty(m.getContext()),sizeof(Store)),false,GlobalValue::ExternalLinkage,nullptr,"native_store");address=ConstantExpr::getGetElementPtr(Type::getInt8Ty(m.getContext()),store,ConstantInt::get(Type::getInt64Ty(m.getContext()),__builtin_offsetof(Store,input)+CLEAR_BASE));}
 else address=ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(m.getContext()),ADDRESS_BASE+CLEAR_BASE),PointerType::getUnqual(m.getContext()));
 SmallVector<Instruction*,64> all;for(auto &bb:f)for(auto &i:bb)all.push_back(&i);for(auto *i:all)expandConstants(*i);
 for(auto &bb:f)for(auto &i:bb)for(auto &op:i.operands())if(op.get()==clear)op.set(address);
}
static void validationPoint(Module &m,Function &f,bool original,bool native) {
 auto *clear=m.getGlobalVariable("clear_seq",true);SmallVector<LoadInst*,4> reads;
 for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i);load && load->isVolatile() && load->getType()->isIntegerTy(32) && load->getPointerOperand()==clear)reads.push_back(load);
 if(reads.size()!=2)report_fatal_error("Expected separate sample and validation counter loads");IRBuilder<> at(reads[1]);
 if(original)at.CreateCall(InlineAsm::get(FunctionType::get(at.getVoidTy(),false),".globl seek_data_check_site\nseek_data_check_site:\n","~{memory}",true));
 else at.CreateCall(m.getOrInsertFunction(native?"native_before_check":"probe_before_check",FunctionType::get(at.getVoidTy(),false)),{});
 outs()<<"validation_load_sites,"<<reads.size()<<"\n";
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 m->setModuleInlineAsm("");auto *source=m->getFunction("devkmsg_llseek");if(!source || source->arg_size()!=3 || !source->getReturnType()->isIntegerTy(64))return 4;
 auto helper=[](StringRef n){return n=="probe_read" || n=="probe_write" || n=="byte_read" || n=="byte_write" || n=="probe_edge" || n=="event" || n=="probe_before_check" || n=="load32" || n=="load64" || n=="store32" || n=="store64" || n=="actor_write";};
 for(auto &f:*m)if(!f.isDeclaration() && !helper(f.getName())){clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());}
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="source") {
  for(StringRef name:{"struct.file","struct.devkmsg_user","struct.latched_seq"})if(auto *type=StructType::getTypeByName(c,name)){auto *layout=m->getDataLayout().getStructLayout(type);outs()<<"layout,"<<name<<","<<layout->getSizeInBytes()<<"\n";for(unsigned i=0;i<type->getNumElements();i++)outs()<<"field,"<<name<<","<<i<<","<<layout->getElementOffset(i)<<"\n";}
  source->print(outs());
  StripDebugInfo(*m);SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);for(auto *f:unused)f->eraseFromParent();
 }else if(mode=="scope") {source->getArg(2)->replaceAllUsesWith(ConstantInt::get(Type::getInt32Ty(c),3));inlineClosure(*source);for(auto &g:m->globals())if(g.hasInitializer() && g.use_empty() && !g.getName().starts_with("llvm.")){outs()<<"unused_scoped_global,"<<g.getName()<<"\n";g.setLinkage(GlobalValue::InternalLinkage);g.setVisibility(GlobalValue::DefaultVisibility);}source->print(outs());outs()<<"specialized_whence,3\n";
 }else if(mode=="native") {
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("seek_data_traced");inlineClosure(*traced);validationPoint(*m,*traced,false,true);bindClear(*m,*traced,true);edges(*m,*traced,true);observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  validationPoint(*m,*source,true,true);bindClear(*m,*source,true);source->setName("seek_data_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
  if(auto *strlen=m->getFunction("strlen")){strlen->setName("seek_data_linux_strlen");strlen->setLinkage(GlobalValue::InternalLinkage);strlen->setMetadata("ebpfos.source.value-abi",nullptr);}
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;inlineClosure(*source);validationPoint(*m,*source,false,false);bindClear(*m,*source,false);edges(*m,*source,false);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"seek_data_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;for(unsigned i=0;i<3;i++){auto *v=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i));map[source->getArg(i)]=i==0?b.CreateIntToPtr(v,b.getPtrTy()):i==1?v:b.CreateTrunc(v,b.getInt32Ty());}
  SmallVector<ReturnInst*,4> oldReturns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,oldReturns);SmallVector<ReturnInst*,4> returns;for(auto *r:oldReturns){IRBuilder<> at(r);auto *value=at.CreateZExt(r->getReturnValue(),at.getInt64Ty());returns.push_back(at.CreateRet(value));r->eraseFromParent();}b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);
  for(auto &bb:*f){unsigned n=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(n)).str());n++;}}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";unsigned slots=6;
  if(q)slots=cut(*m,*f);else {for(auto *r:returns){IRBuilder<> at(r);at.CreateStore(r->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));r->setOperand(0,at.getInt64(1));}auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(2),done);describe(*m,*f,6);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";}
  if(slots>FRAME_WORDS)report_fatal_error("Diagnostic frame too small");f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);
  SmallVector<Function*,8> erase;for(auto &body:*m)if(!body.isDeclaration() && &body!=f && !helper(body.getName()))erase.push_back(&body);for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();auto *selected=q==16?group(*m,*f,16,slots):f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"seek_data_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
