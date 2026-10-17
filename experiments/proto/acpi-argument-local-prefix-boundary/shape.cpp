// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../archive/loops/integer-parser-verified-steps/shape.cpp"
#undef main
#include "llvm/ADT/SmallPtrSet.h"
#include "fixture.h"
static void close(Module &m,Function &root) {
 SmallPtrSet<GlobalValue*,32> keep;SmallPtrSet<Constant*,32> seen;SmallVector<GlobalValue*,128> queue;
 auto visit=[&](auto &&self,Value *v)->void {
  if(auto *g=dyn_cast<GlobalValue>(v)){if(keep.insert(g).second)queue.push_back(g);return;}
  if(auto *x=dyn_cast<Constant>(v);x && seen.insert(x).second)for(auto &op:x->operands())self(self,op.get());
 };visit(visit,&root);
 for(unsigned i=0;i<queue.size();i++) {
  auto *g=queue[i];if(auto *v=dyn_cast<GlobalVariable>(g);v && v->hasInitializer())visit(visit,v->getInitializer());
  if(auto *f=dyn_cast<Function>(g))for(auto &bb:*f)for(auto &ins:bb)if(!isa<DbgInfoIntrinsic>(ins))for(auto &op:ins.operands())visit(visit,op.get());
 }
 SmallVector<GlobalValue*,128> erase;for(auto &g:m.global_values())if(!keep.contains(&g))erase.push_back(&g);
 for(auto *g:erase)g->dropAllReferences();for(auto *g:erase)g->eraseFromParent();
 outs()<<"closed_functions,"<<m.size()<<"\nclosed_globals,"<<m.global_size()<<"\n";
}
static void remap(Module &m,bool native) {
 auto &c=m.getContext();GlobalVariable *input=nullptr;
 if(native){input=new GlobalVariable(m,ArrayType::get(Type::getInt8Ty(c),INPUT_BYTES),false,GlobalValue::ExternalLinkage,nullptr,"acpi_input");input->setAlignment(Align(8));}
 for(auto pair:{std::pair<const char*,unsigned>{"acpi_gbl_lowest_stack_pointer",0},{"acpi_gbl_nesting_level",8},{"acpi_gbl_deepest_nesting",12},{"acpi_gbl_short_op_index",SHORT_OFFSET},{"acpi_gbl_long_op_index",LONG_OFFSET},{"acpi_gbl_aml_op_info",INFO_OFFSET}}) {
  if(native && pair.second>=SHORT_OFFSET)continue;
  auto *g=m.getGlobalVariable(pair.first);if(!g)report_fatal_error("Missing source global");
  Constant *pointer=native?ConstantExpr::getGetElementPtr(Type::getInt8Ty(c),input,ConstantInt::get(Type::getInt64Ty(c),pair.second)):ConstantExpr::getIntToPtr(ConstantInt::get(Type::getInt64Ty(c),ADDRESS_BASE+pair.second),PointerType::getUnqual(c));
  g->replaceAllUsesWith(pointer);g->eraseFromParent();
 }
}
static void observe(Module &m,Function &f) {
 auto *u64=Type::getInt64Ty(m.getContext());auto r=m.getOrInsertFunction("probe_read",FunctionType::get(u64,{u64,u64,u64},false));auto w=m.getOrInsertFunction("probe_write",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64},false));
 SmallVector<Instruction*,32> access;for(auto &bb:f)for(auto &i:bb)if(isa<LoadInst>(i)||isa<StoreInst>(i))access.push_back(&i);
 for(auto *i:access){auto *l=dyn_cast<LoadInst>(i);auto *s=dyn_cast<StoreInst>(i);auto *type=l?l->getType():s->getValueOperand()->getType();auto width=m.getDataLayout().getTypeStoreSize(type);IRBuilder<> b(i);auto *address=b.CreatePtrToInt(l?l->getPointerOperand():s->getPointerOperand(),u64);
  if(l){auto *v=b.CreateCall(r,{address,b.getInt64(width),b.getInt64(type->isPointerTy())});l->replaceAllUsesWith(type->isPointerTy()?b.CreateIntToPtr(v,type):b.CreateTruncOrBitCast(v,type));}
  else {
   auto *v=s->getValueOperand();
   if(type->isPointerTy()) {
    auto *constant=dyn_cast<ConstantExpr>(s->getPointerOperand());auto *literal=constant && constant->getOpcode()==Instruction::IntToPtr?dyn_cast<ConstantInt>(constant->getOperand(0)):nullptr;
    if(!literal || literal->getZExtValue()!=ADDRESS_BASE)report_fatal_error("Unknown pointer-store fixture destination");
    // Keep the pointer typed. The source's fixed global slot is backed by the
    // diagnostic map; a PTR_TO_STACK is not a scalar helper argument.
    auto *storage=m.getGlobalVariable("storage");b.CreateStore(v,b.CreateConstGEP1_64(b.getInt8Ty(),storage,sizeof(U64)*512));
   }else b.CreateCall(w,{address,b.getInt64(width),b.CreateZExtOrTrunc(v,u64)});
  }i->eraseFromParent();
 }
 f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
int main(int argc,char **argv) {
 if(argc!=5)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m)return 3;auto *source=m->getFunction("acpi_ps_get_arg");if(!source)return 4;
 StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="close"){clearDebug(*source);close(*m,*source);}
 else {
  for(auto &f:*m)if(!f.isDeclaration() && f.getName()!="probe_read" && f.getName()!="probe_write" && f.getName()!="event"){clearDebug(f);f.removeFnAttr("fentry-call");unsigned n=0;for(auto &bb:f)bb.setName((f.getName()+".bb."+Twine(n++)).str());}
  auto *obj=StructType::getTypeByName(c,"struct.acpi_parse_obj_common"),*info=StructType::getTypeByName(c,"struct.acpi_opcode_info");if(!obj || !info)return 4;
  auto *ol=m->getDataLayout().getStructLayout(obj),*il=m->getDataLayout().getStructLayout(info);
  if(ol->getSizeInBytes()!=80 || ol->getElementOffset(3)!=10 || ol->getElementOffset(5)!=24 || ol->getElementOffset(7)!=40 || il->getSizeInBytes()!=24 || il->getElementOffset(3)!=16 || il->getElementOffset(5)!=19)report_fatal_error("Source layout changed");
  if(mode=="native"){remap(*m,true);source->setName("acpi_argument_native");source->setCallingConv(CallingConv::C);source->setLinkage(GlobalValue::ExternalLinkage);source->setVisibility(GlobalValue::DefaultVisibility);}
  else if(mode=="bpf") {
   remap(*m,false);observe(*m,*source);auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,"acpi_argument_step",*m);
   IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;map[source->getArg(0)]=b.CreateIntToPtr(b.CreateLoad(b.getInt64Ty(),f->getArg(0)),b.getPtrTy());map[source->getArg(1)]=b.CreateTrunc(b.CreateLoad(b.getInt64Ty(),b.CreateConstGEP1_64(b.getInt64Ty(),f->getArg(0),1)),b.getInt32Ty());
   SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);f->setAttributes(AttributeList());f->setCallingConv(CallingConv::C);f->setVisibility(GlobalValue::DefaultVisibility);f->setLinkage(GlobalValue::ExternalLinkage);f->addFnAttr(Attribute::NoInline);
   for(auto *ret:returns){IRBuilder<> at(ret);ret->setOperand(0,at.CreatePtrToInt(ret->getReturnValue(),at.getInt64Ty()));}
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"guard",f,first),*invalid=BasicBlock::Create(c,"invalid",f);b.SetInsertPoint(guard);b.CreateCondBr(b.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(b.getPtrTy())),invalid,first);b.SetInsertPoint(invalid);b.CreateRet(b.getInt64(2));
   SmallVector<AllocaInst*,2> locals;for(auto &bb:*f)for(auto &i:bb)if(auto *a=dyn_cast<AllocaInst>(&i))locals.push_back(a);
   for(auto *a:locals)a->moveBefore(guard->getTerminator());
   DominatorTree dom(*f);LoopInfo loops(dom);unsigned ended=0;for(auto &bb:*f)for(auto &i:bb)if(auto *x=dyn_cast<IntrinsicInst>(&i);x && x->getIntrinsicID()==Intrinsic::lifetime_end)for(auto *loop:loops.getLoopsInPreorder())ended+=dom.dominates(x,&*loop->getHeader()->getFirstInsertionPt());
   outs()<<"source_local_allocas,"<<locals.size()<<"\nlifetime_end_before_loop,"<<ended<<"\nsource_loops,"<<loops.getLoopsInPreorder().size()<<"\n";outs().flush();
   if(q)cut(*m,*f); // Unchanged cut; an original address-valued local is not an SSA spill.
   else {
    describe(*m,*f,6);auto *storage=m->getGlobalVariable("storage");auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"acpi_argument_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(f,{storage}),b.getInt32Ty()));scalarDebug(*m,*entry,true);
   }
   source->dropAllReferences();source->eraseFromParent();SmallVector<GlobalVariable*,128> erase;for(auto &g:m->globals())if(g.use_empty())erase.push_back(&g);for(auto *g:erase)g->eraseFromParent();m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
  }else return 6;
 }
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream out(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,out);return 0;
}
