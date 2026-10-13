// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "fixture.h"
#include "llvm/Transforms/Utils/PromoteMemToReg.h"
#include "llvm/IR/DebugInfo.h"

static void inlineClosure(Function &root) {
 unsigned calls=0;
 for (;;) {
  CallBase *selected=nullptr;
  for(auto &bb:root)for(auto &i:bb)if(auto *call=dyn_cast<CallBase>(&i))if(auto *callee=call->getCalledFunction();callee && !callee->isDeclaration())selected=call;
  if(!selected)break;
  InlineFunctionInfo info;if(!InlineFunction(*selected,info).isSuccess())report_fatal_error("Real helper cannot inline");calls++;
 }
 clearDebug(root);SmallVector<AllocaInst*,8> allocas;
 for(auto &i:root.getEntryBlock())if(auto *a=dyn_cast<AllocaInst>(&i);a && isAllocaPromotable(a))allocas.push_back(a);
 DominatorTree dom(root);PromoteMemToReg(allocas,dom);
 for(auto &bb:root)for(auto &i:bb)if(isa<AllocaInst>(i))report_fatal_error("Source external store or unpromoted local remains");
 outs()<<"inlined_calls,"<<calls<<"\npromoted_locals,"<<allocas.size()<<"\n";
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());
 auto reader=m.getOrInsertFunction(native?"native_read":"probe_read",FunctionType::get(u64,{u64,u64,u64},false));
 auto writer=m.getOrInsertFunction(native?"native_write":"probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64},false));
 SmallVector<Instruction*,16> accesses;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))accesses.push_back(&i);
 for(auto *i:accesses) {
  auto *load=dyn_cast<LoadInst>(i);auto *store=dyn_cast<StoreInst>(i);auto *type=load?load->getType():store->getValueOperand()->getType();
  unsigned width=m.getDataLayout().getTypeStoreSize(type),kind=type->isPointerTy();
  if(width!=8 || (store && !type->isIntegerTy(64)))report_fatal_error("Unexpected mount iterator access");
  if(load)for(User *user:load->users()) {
   if(auto *mask=dyn_cast<BinaryOperator>(user);mask && mask->getOpcode()==Instruction::And) {
    auto *constant=dyn_cast<ConstantInt>(mask->getOperand(1));if(constant && constant->getSExtValue()==-4)for(User *masked:mask->users())if(isa<IntToPtrInst>(masked))kind=2;
   }
   if(auto *compare=dyn_cast<ICmpInst>(user))for(unsigned j=0;j<2;j++)if(isa<PtrToIntInst>(compare->getOperand(j)))kind=2;
  }
  IRBuilder<> b(i);auto *address=b.CreatePtrToInt(load?load->getPointerOperand():store->getPointerOperand(),u64);
  if(load){auto *value=b.CreateCall(reader,{address,b.getInt64(width),b.getInt64(kind)});load->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(value,type):b.CreateTruncOrBitCast(value,type));}
  else b.CreateCall(writer,{address,b.getInt64(width),store->getValueOperand()});
  i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}
 // Assembly emitted for other translation units is outside this selected leaf.
 m->setModuleInlineAsm("");
 auto *source=m->getFunction("m_next");if(!source || source->arg_size()!=3 || !source->getReturnType()->isPointerTy())return 4;
 StringRef mode(argv[2]);
 if(mode=="source") {
 DebugInfoFinder debug;debug.processModule(*m);
 auto layout=[&](StringRef name,unsigned bytes,std::initializer_list<std::pair<StringRef,unsigned>> fields) {
  DICompositeType *found=nullptr;
  for(auto *type:debug.types())if(auto *record=dyn_cast<DICompositeType>(type);record && record->getName()==name && record->getSizeInBits()==bytes*8 && !record->getElements().empty())found=record;
  if(!found)report_fatal_error("Missing complete fixture layout");
  for(auto [field,offset]:fields) {
   bool seen=false;for(auto *entry:found->getElements())if(auto *member=dyn_cast<DIDerivedType>(entry);member && member->getName()==field && member->getOffsetInBits()==offset*8)seen=true;
   if(!seen)report_fatal_error("Unexpected fixture field offset");
  }
  outs()<<"layout,"<<name<<","<<bytes<<"\n";
 };
 DICompositeType *mount=nullptr;
 for(auto *type:debug.types())if(auto *record=dyn_cast<DICompositeType>(type);record && record->getName()=="mount" && !record->getElements().empty())mount=record;
 if(!mount || mount->getSizeInBits()>MOUNT_STRIDE*8)report_fatal_error("Missing or oversized mount layout");
 auto field=[&](StringRef wanted) {
  uint64_t result=UINT64_MAX;
  auto walk=[&](auto &&self,DICompositeType *record,uint64_t base)->void {
   for(auto *entry:record->getElements())if(auto *member=dyn_cast<DIDerivedType>(entry);member && member->getTag()==dwarf::DW_TAG_member) {
    uint64_t off=base+member->getOffsetInBits()/8;
    if(member->getName()==wanted)result=off;
    if(member->getName().empty())if(auto *nested=dyn_cast_or_null<DICompositeType>(member->getBaseType()))self(self,nested,off);
   }
  };walk(walk,mount,0);return result;
 };
 outs()<<"layout,mount,"<<mount->getSizeInBits()/8<<"\nfield,mnt_node,"<<field("mnt_node")<<"\nfield,mnt_id_unique,"<<field("mnt_id_unique")<<"\n";
 if(field("mnt_node")!=RB_OFFSET || field("mnt_id_unique")!=ID_OFFSET)report_fatal_error("Configured mount field changed");
 layout("rb_node",24,{{"__rb_parent_color",0},{"rb_right",8},{"rb_left",16}});

 }
 for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="probe_write" && f.getName()!="event"){
  clearDebug(f);f.removeFnAttr("fentry-call");unsigned n=0;
  // Labels connect measured cut positions to their source function only.
  for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());
 }
 unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="source") {
  StripDebugInfo(*m);
  SmallVector<Function*,64> unused;
  for(auto &f:*m)if(&f!=source && f.use_empty())unused.push_back(&f);
  for(auto *f:unused)f->eraseFromParent();
  source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="native" || mode=="traced") {
  source->setName(mode=="native"?"mount_next_native":"mount_next_traced");
  if(mode=="traced"){inlineClosure(*source);observe(*m,*source,true);}
  source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);source->setCallingConv(CallingConv::C);source->setMetadata("ebpfos.source.value-abi",nullptr);
 }else if(mode=="bpf") {
  if(q!=0 && q!=1 && q!=16)return 5;
  inlineClosure(*source);observe(*m,*source,false);
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"mount_next_step",*m);
  IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;
  map[source->getArg(0)]=ConstantPointerNull::get(b.getPtrTy());
  for(unsigned i=1;i<3;i++)map[source->getArg(i)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),i-1)),b.getPtrTy());
  SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);
  f->setCallingConv(CallingConv::C);f->setAttributes(AttributeList());f->setMetadata("ebpfos.source.value-abi",nullptr);
  for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}
  outs()<<"PRE_CUT_BEGIN\n";f->print(outs());outs()<<"PRE_CUT_END\n";
  unsigned slots=6;
  if(q)slots=cut(*m,*f);
  else {
   for(auto *ret:returns){IRBuilder<> at(ret);at.CreateStore(ret->getReturnValue(),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),5));at.CreateStore(at.getInt64(3),at.CreateConstGEP1_64(at.getInt64Ty(),f->getArg(0),4));ret->setOperand(0,at.getInt64(1));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*bad=BasicBlock::Create(c,"invalid",f),*dispatch=BasicBlock::Create(c,"dispatch",f),*done=BasicBlock::Create(c,"done",f);
   b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),bad,dispatch);b.SetInsertPoint(bad);b.CreateRet(b.getInt64(2));b.SetInsertPoint(done);b.CreateRet(b.getInt64(1));b.SetInsertPoint(dispatch);
   auto *phase=b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),4));auto *sw=b.CreateSwitch(phase,bad,2);sw->addCase(b.getInt64(0),first);sw->addCase(b.getInt64(3),done);describe(*m,*f,6);
   DominatorTree dom(*f);LoopInfo loops(dom);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,"<<loops.getLoopsInPreorder().size()<<","<<loops.getLoopsInPreorder().size()<<",0,0\n";
  }
  f->setLinkage(GlobalValue::ExternalLinkage);f->setVisibility(GlobalValue::DefaultVisibility);if(slots>512)report_fatal_error("Diagnostic frame too small");
  SmallVector<Function*,8> erase;
  for(auto &body:*m)if(!body.isDeclaration() && (&body==source))erase.push_back(&body);
  for(auto *body:erase)body->dropAllReferences();for(auto *body:erase)body->eraseFromParent();
  auto *selected=q==16?group(*m,*f,16,slots):f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;
  auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"mount_next_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
  m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
