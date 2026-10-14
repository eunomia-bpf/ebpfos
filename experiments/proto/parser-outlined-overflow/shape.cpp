// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/DebugInfo.h"
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 SmallVector<LoadInst*,8> loads;for(auto &bb:f)for(auto &i:bb)if(auto *load=dyn_cast<LoadInst>(&i))loads.push_back(load);
 for(auto *load:loads){if(!load->getType()->isIntegerTy(8))report_fatal_error("Unexpected parser source read");IRBuilder<> b(load);auto *value=b.CreateCall(reader,{b.CreatePtrToInt(load->getPointerOperand(),u64),b.getInt64(1),b.getInt64(0)});load->replaceAllUsesWith(b.CreateTrunc(value,b.getInt8Ty()));load->eraseFromParent();}
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
static void helperDebug(Module &m,Function &f) {
 DIBuilder d(m);auto *file=d.createFile("parser-outlined-overflow", ".");d.createCompileUnit(dwarf::DW_LANG_C,file,"LLVM scalar arithmetic block",false,"",0);
 SmallVector<Metadata*,8> types;auto scalar=[&](Type *t){return d.createBasicType("u"+Twine(t->getIntegerBitWidth()).str(),t->getIntegerBitWidth(),dwarf::DW_ATE_unsigned);};
 types.push_back(scalar(f.getReturnType()));for(auto &arg:f.args())types.push_back(scalar(arg.getType()));
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,d.createSubroutineType(d.getOrCreateTypeArray(types)),1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition);f.setSubprogram(sp);
 unsigned n=0;for(auto &arg:f.args()){arg.setName("input"+Twine(n));n++;d.createParameterVariable(sp,arg.getName(),n,file,1,cast<DIType>(types[n]),true);}d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
// Outline the complete finite integer block containing the sole unsigned
// division. Every source predicate stays in its caller at the same position.
static void outlineDivisionBlock(Module &m,Function &f) {
 BasicBlock *region=nullptr;for(auto &bb:f)for(auto &i:bb)if(i.getOpcode()==Instruction::UDiv){if(region)report_fatal_error("Need one division block");region=&bb;}
 if(!region || !isa<BranchInst>(region->getTerminator()) || !cast<BranchInst>(region->getTerminator())->isUnconditional())report_fatal_error("Division region has a conditional exit");
 SmallVector<Instruction*,8> body;SmallVector<Value*,8> inputs;Instruction *output=nullptr;
 for(auto &i:*region)if(!i.isTerminator()){
  if(!(isa<BinaryOperator>(i) || isa<ICmpInst>(i) || isa<SelectInst>(i)) || !i.getType()->isIntegerTy() || i.mayReadOrWriteMemory() || i.mayHaveSideEffects())report_fatal_error("Not a finite scalar block");body.push_back(&i);
  for(auto &op:i.operands())if(!isa<Constant>(op)){
   auto *local=dyn_cast<Instruction>(op);if(local && local->getParent()==region)continue;
   if(!op->getType()->isIntegerTy() || op->getType()->getIntegerBitWidth()>64)report_fatal_error("Not a scalar live-in");if(!llvm::is_contained(inputs,op.get()))inputs.push_back(op);
  }
  for(auto *user:i.users())if(auto *use=dyn_cast<Instruction>(user);!use || use->getParent()!=region){if(output && output!=&i)report_fatal_error("More than one live-out");output=&i;}
 }
 if(!output || inputs.empty() || inputs.size()>5)report_fatal_error("Scalar block ABI does not fit");
 SmallVector<Type*,8> types;for(auto *v:inputs)types.push_back(v->getType());
 auto *helper=Function::Create(FunctionType::get(output->getType(),types,false),GlobalValue::ExternalLinkage,"parser_overflow_count",m);helper->setVisibility(GlobalValue::DefaultVisibility);helper->setCallingConv(CallingConv::C);helper->addFnAttr(Attribute::NoInline);
 auto *entry=BasicBlock::Create(m.getContext(),"arithmetic",helper);ValueToValueMapTy map;unsigned n=0;
 for(auto *v:inputs){map[v]=helper->getArg(n);outs()<<"outline_input,"<<n++<<","<<v->getName()<<","<<v->getType()->getIntegerBitWidth()<<"\n";}
 for(auto *i:body){auto *copy=i->clone();copy->setName(i->getName());copy->insertInto(entry,entry->end());map[i]=copy;RemapInstruction(copy,map,RF_NoModuleLevelChanges|RF_IgnoreMissingLocals);outs()<<"outline_operation,"<<i->getName()<<","<<i->getOpcodeName()<<"\n";}
 ReturnInst::Create(m.getContext(),map[output],entry);
 IRBuilder<> b(region->getTerminator());auto *call=b.CreateCall(helper,inputs,"outlined.overflow");
 SmallVector<Use*,4> uses;for(auto &use:output->uses())if(cast<Instruction>(use.getUser())->getParent()!=region)uses.push_back(&use);for(auto *use:uses)use->set(call);
 outs()<<"outlined_block,"<<region->getName()<<",operations,"<<body.size()<<",inputs,"<<inputs.size()<<",output,"<<output->getName()<<",output_bits,"<<output->getType()->getIntegerBitWidth()<<"\n";
 for(auto *i:llvm::reverse(body)){if(!i->use_empty())report_fatal_error("Outlined source value remains used");i->eraseFromParent();}
 helperDebug(m,*helper);if(verifyFunction(*helper,&errs()) || verifyFunction(f,&errs()))report_fatal_error("Invalid scalar outlining");
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}m->setModuleInlineAsm("");
 auto *source=m->getFunction("_parse_integer_limit");if(!source || source->arg_size()!=4 || !source->getReturnType()->isIntegerTy(32))return 4;
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="event"){clearDebug(f);f.setAttributes(AttributeList());unsigned n=0;for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());}
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="source") {StripDebugInfo(*m);source->setMetadata("ebpfos.source.value-abi",nullptr);SmallVector<Function*,64> unused;for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);for(auto *f:unused)f->eraseFromParent();}
 else if(mode=="native"){
  ValueToValueMapTy map;auto *traced=CloneFunction(source,map);traced->setName("parser_traced");observe(*m,*traced,true);traced->setLinkage(GlobalValue::ExternalLinkage);traced->setVisibility(GlobalValue::DefaultVisibility);traced->setCallingConv(CallingConv::C);
  source->setName("parser_native");source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf"){
  if(q>2)return 5;observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"parser_step",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());map[source->getArg(1)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getInt32Ty());map[source->getArg(3)]=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),2));
  auto *output=new GlobalVariable(*m,b.getInt64Ty(),false,GlobalValue::ExternalLinkage,nullptr,"parsed_output");map[source->getArg(2)]=output;
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreateZExt(ret->getReturnValue(),at.getInt64Ty()));}
  DominatorTree dom(*f);LoopInfo loops(dom);for(auto *loop:loops.getLoopsInPreorder()){SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *latch:latches)outs()<<"source_edge,"<<latch->getName()<<","<<loop->getHeader()->getName()<<"\n";}
  for(auto &bb:*f){unsigned n=0;for(auto &i:bb){if(!i.getType()->isVoidTy())i.setName((bb.getName()+".v"+Twine(n)).str());n++;}}
  outs()<<"SOURCE_BEGIN\n";f->print(outs());outs()<<"SOURCE_END\n";if(q==2)outlineDivisionBlock(*m,*f);
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else{
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(2),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock(),*guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(2),done);describe(*m,*f,6);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  SmallVector<Use*,4> outUses;for(auto &use:output->uses())outUses.push_back(&use);for(auto *use:outUses){auto *i=cast<Instruction>(use->getUser());IRBuilder<> at(i);use->set(at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),3));}output->eraseFromParent();
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>128)report_fatal_error("Frame too small");source->eraseFromParent();
  auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"parser_entry",*m);entry->setSection("syscall");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(f,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
