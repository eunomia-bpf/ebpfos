// SPDX-License-Identifier: GPL-2.0-only
#define main old_cut_main
#include "../../loops/integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/IR/InlineAsm.h"
#include "llvm/Linker/Linker.h"
#include "llvm/Analysis/ValueTracking.h"
#include "llvm/Transforms/Utils/BasicBlockUtils.h"
#include "llvm/Transforms/Utils/ModuleUtils.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/Support/raw_ostream.h"
static const char *names[]={"hex_to_bin","_bin2bcd","_bcd2bin","int_pow","prandom_u32_state","kstrtobool","lcm","lcm_not_zero","intlog10","strlen","strnlen","strcmp","strncmp","strchr","strrchr","strncasecmp","skip_spaces","strspn","strcspn","strnchr","strpbrk"};
static constexpr unsigned TEXT=160*8,SECOND=TEXT+256,TRIAL_WORDS=160+64+7;
static Value *field(IRBuilder<> &b,Value *s,unsigned n){return b.CreateConstGEP1_64(b.getInt64Ty(),s,n);}
static Value *byteAt(IRBuilder<> &b,Value *s,unsigned n){return b.CreateConstGEP1_64(b.getInt8Ty(),s,n);}
static void localFrame(Module &m,Function &f){
 DIBuilder d(m);auto *file=d.createFile("admitted-call-cost", ".");
 d.createCompileUnit(dwarf::DW_LANG_C,file,"Prototype private frame",false,"",0);
 auto *u64=d.createBasicType("unsigned long long",64,dwarf::DW_ATE_unsigned);SmallVector<Metadata*,256> fields;
 for(unsigned i=0;i<TRIAL_WORDS;i++)fields.push_back(d.createMemberType(file,("cell"+Twine(i)).str(),file,1,64,64,i*64,DINode::FlagZero,u64));
 auto *frame=d.createStructType(file,"cost_frame",file,1,TRIAL_WORDS*64,64,DINode::FlagZero,nullptr,d.getOrCreateArray(fields));
 auto *ptr=d.createPointerType(frame,64);auto *type=d.createSubroutineType(d.getOrCreateTypeArray({u64,ptr}));
 auto *sp=d.createFunction(file,f.getName(),f.getName(),file,1,type,1,DINode::FlagPrototyped,DISubprogram::SPFlagDefinition|DISubprogram::SPFlagLocalToUnit);
 f.setSubprogram(sp);f.getArg(0)->setName("state");d.createParameterVariable(sp,"state",1,file,1,ptr,true);d.finalize();
 for(auto &bb:f)for(auto &i:bb)i.setDebugLoc(DILocation::get(m.getContext(),1,1,sp));
}
static void escape(IRBuilder<> &b,BasicBlock *normal,BasicBlock *bad){
 auto *ty=FunctionType::get(b.getVoidTy(),false);
 auto *a=InlineAsm::get(ty,"1:.byte 0xe5; .byte 0; .long ((${0:l} - 1b - 8) / 8) & 0xffff; .short 0","!i",true);
 b.CreateCallBr(ty,a,normal,{bad});
}
static void budget(Module &m,Function &f){
 DominatorTree dom(f);LoopInfo loops(dom);SmallVector<std::pair<BasicBlock*,BasicBlock*>,8> edges;
 for(auto *loop:loops.getLoopsInPreorder()){SmallVector<BasicBlock*,4> latches;loop->getLoopLatches(latches);for(auto *l:latches)edges.push_back({l,loop->getHeader()});}
 if(edges.empty())return;
 auto &c=m.getContext();auto *bad=BasicBlock::Create(c,"budget.error",&f);IRBuilder<> b(bad);b.CreateStore(b.getInt64(1),field(b,f.getArg(0),160+64+4));b.CreateRet(b.getInt64(-110));
 for(auto [l,h]:edges){auto *gate=SplitEdge(l,h);auto *normal=BasicBlock::Create(c,"budget.normal",&f,h);b.SetInsertPoint(normal);b.CreateBr(h);h->replacePhiUsesWith(gate,normal);auto *term=gate->getTerminator();b.SetInsertPoint(term);escape(b,normal,bad);term->eraseFromParent();}
 outs()<<"budget,"<<f.getName()<<","<<edges.size()<<"\n";
}
static Function *body(Module &m,unsigned id,bool native,StringRef variant){
 auto &c=m.getContext();auto *src=m.getFunction(names[id]);if(!src||src->isDeclaration())report_fatal_error("Selected source definition missing");
 auto *decl=m.getFunction(("body_"+Twine(id)).str());if(!decl)report_fatal_error("Wrapper body declaration missing");
 auto *f=decl;IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
 for(unsigned n=0;n<src->arg_size();n++){
  auto *t=src->getArg(n)->getType();Value *v=nullptr;
  if(t->isPointerTy()){
   if(!native&&id>=9)v=ConstantExpr::getIntToPtr(b.getInt64(n==0?0x1000:0x2000),b.getPtrTy());
   else v=byteAt(b,f->getArg(0),id==5&&n==1?TEXT+192:n==0?TEXT:SECOND);
  }
  else {
   unsigned slot=n;
   if(id==10&&n==1)slot=1;
   if((id==13||id==14)&&n==1)slot=2;
   if(id==19&&n==2)slot=2;
   v=b.CreateLoad(b.getInt64Ty(),field(b,f->getArg(0),slot));
   v=b.CreateTruncOrBitCast(v,t);
  }
  map[src->getArg(n)]=v;
 }
 SmallVector<ReturnInst*,8> returns;CloneFunctionInto(f,src,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&src->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());
 for(auto *ret:returns){IRBuilder<> at(ret);auto *v=ret->getReturnValue();Value *wide;
  if(v->getType()->isPointerTy())wide=at.CreateSelect(at.CreateICmpEQ(v,ConstantPointerNull::get(at.getPtrTy())),at.getInt64(-1),at.CreateSub(at.CreatePtrToInt(v,at.getInt64Ty()),(!native&&id>=9?static_cast<Value*>(at.getInt64(0x1000)):at.CreatePtrToInt(byteAt(at,f->getArg(0),TEXT),at.getInt64Ty()))));
  else wide=at.CreateZExtOrBitCast(v,at.getInt64Ty());
  ret->setOperand(0,wide);
 }
 if(native){f->setLinkage(GlobalValue::InternalLinkage);f->addFnAttr(Attribute::NoInline);return f;}
 // Real source calls keep scalar argument/return prototypes at the boundary.
 SmallVector<CallInst*,8> calls;for(auto &bb:*f)for(auto &i:bb)if(auto *call=dyn_cast<CallInst>(&i))if(auto *callee=call->getCalledFunction();callee&&(callee->getName()=="gcd"||callee->getName()=="intlog2"))calls.push_back(call);
 for(auto *call:calls){auto *callee=call->getCalledFunction();auto replacement=m.getOrInsertFunction(("call_native_"+callee->getName()).str(),callee->getFunctionType());call->setCalledFunction(replacement);call->setAttributes(AttributeList());}
 if(id>=9){
  // Encoded fixture positions are integers carried in pointer-shaped SSA.
  // Do not retain allocation promises from the original native pointers.
  for(auto &bb:*f)for(auto &i:bb)if(auto *g=dyn_cast<GetElementPtrInst>(&i))g->setIsInBounds(false);
  SmallVector<LoadInst*,8> loads;for(auto &bb:*f)for(auto &i:bb)if(auto *l=dyn_cast<LoadInst>(&i))if(l->getType()->isIntegerTy(8)&&!isa<GlobalVariable>(getUnderlyingObject(l->getPointerOperand())))loads.push_back(l);
  for(auto *l:loads){IRBuilder<> at(l);auto *v=at.CreateCall(m.getFunction("read_byte"),{at.CreatePtrToInt(l->getPointerOperand(),at.getInt64Ty())});l->replaceAllUsesWith(at.CreateTrunc(v,l->getType()));l->eraseFromParent();}
 }
 if(id>=17&&variant!="unsplit"){
  SmallVector<Use*,8> oldUses;for(auto &u:f->uses())oldUses.push_back(&u);
  f->setName("step_"+Twine(id));unsigned slots=cut(m,*f);describe(m,*f,TRIAL_WORDS);
  auto *step=f;auto *selected=variant=="group16"?group(m,*step,16,TRIAL_WORDS):step;
  if(selected!=step)describe(m,*selected,TRIAL_WORDS);
  f=Function::Create(step->getFunctionType(),GlobalValue::InternalLinkage,"body_"+Twine(id),m);
  for(auto *u:oldUses)u->set(f);
  auto *entry=BasicBlock::Create(c,"entry",f),*loop=BasicBlock::Create(c,"resume",f),*done=BasicBlock::Create(c,"done",f),*again=BasicBlock::Create(c,"again",f),*bad=BasicBlock::Create(c,"driver.budget",f);
  b.SetInsertPoint(entry);b.CreateBr(loop);b.SetInsertPoint(loop);auto *status=b.CreateCall(selected,{f->getArg(0)});b.CreateCondBr(b.CreateICmpEQ(status,b.getInt64(1)),done,again);
  b.SetInsertPoint(done);b.CreateRet(b.CreateLoad(b.getInt64Ty(),field(b,f->getArg(0),5)));
  b.SetInsertPoint(again);auto *counter=field(b,f->getArg(0),160+64+5);b.CreateStore(b.CreateAdd(b.CreateLoad(b.getInt64Ty(),counter),b.getInt64(1)),counter);escape(b,loop,bad);
  b.SetInsertPoint(bad);b.CreateStore(b.getInt64(1),field(b,f->getArg(0),160+64+4));b.CreateRet(b.getInt64(-110));
  outs()<<"state,"<<id<<","<<slots*8<<","<<(variant=="group16"?16:1)<<"\n";
 } else if(id==3||id>=9)budget(m,*f);
 if(id==4||id==5){
  if(variant!="plain"){
   auto *first=&f->getEntryBlock(),*guard=BasicBlock::Create(c,"inserted.null",f,first),*bad=BasicBlock::Create(c,"null.error",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,first);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(-14));f->setLinkage(GlobalValue::ExternalLinkage);describe(m,*f,TRIAL_WORDS);
  }else f->setLinkage(GlobalValue::InternalLinkage);
 }else if(id<17)f->setLinkage(GlobalValue::InternalLinkage);
 f->addFnAttr(Attribute::NoInline);if(!f->getSubprogram())localFrame(m,*f);return f;
}
int main(int argc,char **argv){
 if(argc<7)return 2;LLVMContext c;SMDiagnostic e;auto m=parseIRFile(argv[1],e,c);if(!m){e.print(argv[0],errs());return 3;}
 bool native=StringRef(argv[2])=="native";unsigned id=std::stoul(argv[3]);StringRef variant(argv[4]);
 for(auto &f:*m){clearDebug(f);f.setAttributes(AttributeList());}
 if(native){
  Linker linker(*m);for(int n=6;n<argc;n++){auto root=parseIRFile(argv[n],e,c);if(!root||linker.linkInModule(std::move(root)))return 4;}
  for(unsigned i=0;i<21;i++)body(*m,i,true,variant);
 }else{
  auto root=parseIRFile(argv[6],e,c);if(!root)return 4;Linker linker(*m);if(linker.linkInModule(std::move(root)))return 4;body(*m,id,false,variant);for(const char *n:{"call_native_gcd","call_native_intlog2"})if(auto *f=m->getFunction(n))f->setLinkage(GlobalValue::InternalLinkage);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");m->setModuleInlineAsm("");
 }
 for(const char *name:names)if(auto *f=m->getFunction(name)){f->setLinkage(GlobalValue::InternalLinkage);}
 if(verifyModule(*m,&errs()))return 5;
 std::error_code ec;raw_fd_ostream out(argv[5],ec);if(ec)return 6;WriteBitcodeToFile(*m,out);return 0;
}
