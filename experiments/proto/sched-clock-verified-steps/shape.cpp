// SPDX-License-Identifier: GPL-2.0-only
#define main unused_parser_main
#include "../integer-parser-verified-steps/shape.cpp"
#undef main
#include "instruction.h"
#include "llvm/IR/InlineAsm.h"
#include "llvm/IR/Operator.h"
#include "llvm/ADT/MapVector.h"
static Value *byteOffset(Module &m,IRBuilder<> &b,Value *p,GlobalVariable *origin) {
 if(p==origin)return b.getInt64(0);auto *gep=dyn_cast<GEPOperator>(p);if(!gep)report_fatal_error("Unknown per-CPU pointer origin");
 MapVector<Value*,APInt> variables;APInt constant(64,0);if(!gep->collectOffset(m.getDataLayout(),64,variables,constant))report_fatal_error("Cannot recover GEP displacement");
 Value *offset=b.CreateAdd(byteOffset(m,b,gep->getPointerOperand(),origin),ConstantInt::get(b.getInt64Ty(),constant));for(auto &v:variables)offset=b.CreateAdd(offset,b.CreateMul(b.CreateSExtOrTrunc(v.first,b.getInt64Ty()),ConstantInt::get(b.getInt64Ty(),v.second)));return offset;
}
static void observe(Module &m,Function &f,bool native) {
 auto *u64=Type::getInt64Ty(m.getContext());auto *origin=m.getGlobalVariable("cyc2ns");auto global=m.getOrInsertFunction("probe_global",FunctionType::get(u64,{u64,u64,u64},false));auto read=m.getOrInsertFunction("probe_read",FunctionType::get(u64,{u64,u64},false));auto tsc=m.getOrInsertFunction("probe_tsc",FunctionType::get(u64,{},false));
 auto before=m.getOrInsertFunction("native_before",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64},false));auto event=m.getOrInsertFunction("native_event",FunctionType::get(Type::getVoidTy(m.getContext()),{u64,u64,u64},false));
 SmallVector<LoadInst*,4> globals;SmallVector<CallInst*,8> assembly;
 for(auto &bb:f)for(auto &i:bb){if(auto *l=dyn_cast<LoadInst>(&i))globals.push_back(l);if(auto *call=dyn_cast<CallInst>(&i);call && call->isInlineAsm())assembly.push_back(call);}
 if(globals.size()!=2 || assembly.size()!=6)report_fatal_error("Unexpected source primitive count");
 for(auto *l:globals) {
  auto *g=dyn_cast<GlobalVariable>(l->getPointerOperand());if(!g || (g->getName()!="__use_tsc" && g->getName()!="jiffies_64"))report_fatal_error("Unknown clock global");
  unsigned tag=g->getName()=="__use_tsc"?64:72,width=m.getDataLayout().getTypeStoreSize(l->getType());
  if(native){IRBuilder<> b(l->getNextNode());b.CreateCall(event,{b.getInt64(tag),b.getInt64(width|(l->isVolatile()?512:0)),b.CreateZExtOrBitCast(l,u64)});}
  else {IRBuilder<> b(l);auto *v=b.CreateCall(global,{b.getInt64(tag),b.getInt64(width),b.getInt64(l->isVolatile())});l->replaceAllUsesWith(b.CreateTruncOrBitCast(v,l->getType()));l->eraseFromParent();}
 }
 unsigned counters=0;
 for(auto *call:assembly) {
  if(call->arg_empty()) {
   if(!call->getType()->isStructTy() || call->getType()->getStructNumElements()!=2)report_fatal_error("Unexpected counter ABI");counters++;
   if(native){IRBuilder<> b(call->getNextNode());auto *v=b.CreateOr(b.CreateExtractValue(call,0),b.CreateShl(b.CreateExtractValue(call,1),b.getInt64(32)));b.CreateCall(event,{b.getInt64(128),b.getInt64(1032),v});}
   else {IRBuilder<> b(call);auto *v=b.CreateCall(tsc);auto *low=b.CreateAnd(v,b.getInt64(0xffffffff)),*high=b.CreateLShr(v,b.getInt64(32));SmallVector<ExtractValueInst*,4> extracts;for(auto *u:call->users()){auto *e=dyn_cast<ExtractValueInst>(u);if(!e || e->getNumIndices()!=1)report_fatal_error("Counter has non-scalar uses");extracts.push_back(e);}for(auto *e:extracts){e->replaceAllUsesWith(e->getIndices()[0]?high:low);e->eraseFromParent();}call->eraseFromParent();}
  }else {
   if(call->arg_size()!=1 || !call->getArgOperand(0)->getType()->isPointerTy() || !call->getType()->isIntegerTy())report_fatal_error("Unexpected GS load ABI");unsigned width=m.getDataLayout().getTypeStoreSize(call->getType());if(width!=4 && width!=8)report_fatal_error("Unsupported GS load width");IRBuilder<> b(call);auto *offset=byteOffset(m,b,call->getArgOperand(0),origin);
   if(native){b.CreateCall(before,{offset,b.getInt64(width)});b.SetInsertPoint(call->getNextNode());b.CreateCall(event,{offset,b.getInt64(width|256),b.CreateZExtOrBitCast(call,u64)});}
   else {auto *address=call->getArgOperand(0);auto *v=b.CreateCall(read,{offset,b.getInt64(width)});call->replaceAllUsesWith(b.CreateTruncOrBitCast(v,call->getType()));call->eraseFromParent();if(auto *i=dyn_cast<Instruction>(address))RecursivelyDeleteTriviallyDeadInstructions(i);}
  }
 }
 if(counters!=1)report_fatal_error("Expected one pre-loop counter sample");f.setAttributes(AttributeList());f.setMetadata("ebpfos.source.value-abi",nullptr);
}
// Low 64 bits of a shifted unsigned 64-by-32 product, without i128 operations.
static void lowerWide(Module &m,Function &f) {
 SmallVector<TruncInst*,4> tails;for(auto &bb:f)for(auto &i:bb)if(auto *t=dyn_cast<TruncInst>(&i);t && t->getType()->isIntegerTy(64) && t->getOperand(0)->getType()->isIntegerTy(128))tails.push_back(t);unsigned changed=0;
 for(auto *tail:tails) {
  auto *shift=dyn_cast<BinaryOperator>(tail->getOperand(0));if(!shift || shift->getOpcode()!=Instruction::LShr)report_fatal_error("Unknown wide conversion tail");auto *mul=dyn_cast<BinaryOperator>(shift->getOperand(0));auto *amount=dyn_cast<ZExtInst>(shift->getOperand(1));if(!mul || mul->getOpcode()!=Instruction::Mul || !amount || !amount->getSrcTy()->isIntegerTy(32))report_fatal_error("Unknown wide shift pattern");
  auto *x=dyn_cast<ZExtInst>(mul->getOperand(0)),*y=dyn_cast<ZExtInst>(mul->getOperand(1));if(!x || !y)report_fatal_error("Wide product lacks unsigned extensions");if(x->getSrcTy()->isIntegerTy(32))std::swap(x,y);if(!x->getSrcTy()->isIntegerTy(64) || !y->getSrcTy()->isIntegerTy(32))report_fatal_error("Unknown multiplier widths");
  IRBuilder<> b(tail);auto *a=x->getOperand(0),*mult=b.CreateZExt(y->getOperand(0),b.getInt64Ty()),*s=b.CreateZExt(amount->getOperand(0),b.getInt64Ty());auto *p0=b.CreateMul(b.CreateAnd(a,b.getInt64(0xffffffff)),mult),*p1=b.CreateMul(b.CreateLShr(a,b.getInt64(32)),mult);auto *lo=b.CreateAdd(p0,b.CreateShl(p1,b.getInt64(32))),*hi=b.CreateAdd(b.CreateLShr(p1,b.getInt64(32)),b.CreateZExt(b.CreateICmpULT(lo,p0),b.getInt64Ty()));
  auto *small=b.CreateOr(b.CreateLShr(lo,s),b.CreateShl(hi,b.CreateSub(b.getInt64(64),s))),*large=b.CreateLShr(hi,b.CreateSub(s,b.getInt64(64)));auto *answer=b.CreateSelect(b.CreateICmpEQ(s,b.getInt64(0)),lo,b.CreateSelect(b.CreateICmpULT(s,b.getInt64(64)),small,large));tail->replaceAllUsesWith(answer);RecursivelyDeleteTriviallyDeadInstructions(tail);changed++;
 }
 if(changed!=1)report_fatal_error("Expected one wide multiply/shift conversion");outs()<<"wide_pattern,operand_bits,multiplier_bits,shift_bits,result_bits\nunsigned_product,64,32,32,64\n";
}
int main(int argc,char **argv) {
 if(argc!=6)return 2;LLVMContext c;SMDiagnostic err;auto m=parseIRFile(argv[1],err,c);if(!m){err.print(argv[0],errs());return 3;}decodeInstructions(argv[5]);auto *source=m->getFunction("native_sched_clock");auto *area=m->getGlobalVariable("cyc2ns");if(!source || !area || source->arg_size() || !source->getReturnType()->isIntegerTy(64))return 4;
 auto *type=StructType::getTypeByName(c,"struct.cyc2ns_data");if(!type || m->getDataLayout().getTypeAllocSize(type)!=16 || m->getDataLayout().getTypeAllocSize(area->getValueType())!=40)report_fatal_error("Source per-CPU fixture layout changed");outs()<<"field,offset,bytes\ncyc2ns,0,40\ndata0,0,16\ndata1,16,16\nsequence,32,4\n";clearDebug(*source);StringRef mode(argv[2]);unsigned q;if(StringRef(argv[3]).getAsInteger(10,q))return 5;
 if(mode=="native") {
  ValueToValueMapTy map;auto *clone=CloneFunction(source,map);clone->setName("clock_observed");clone->setLinkage(GlobalValue::ExternalLinkage);clone->setVisibility(GlobalValue::DefaultVisibility);clearDebug(*clone);observe(*m,*clone,true);source->setName("clock_native");source->setVisibility(GlobalValue::DefaultVisibility);source->setLinkage(GlobalValue::ExternalLinkage);for(auto &g:m->globals()){g.setVisibility(GlobalValue::DefaultVisibility);g.setLinkage(GlobalValue::ExternalLinkage);}
 }else if(mode=="bpf") {
  auto *f=Function::Create(FunctionType::get(Type::getInt64Ty(c),{PointerType::getUnqual(c)},false),GlobalValue::ExternalLinkage,q?"clock_step":"clock_original",*m);IRBuilder<> b(BasicBlock::Create(c,"capture",f));ValueToValueMapTy map;SmallVector<ReturnInst*,4> returns;CloneFunctionInto(f,source,map,CloneFunctionChangeType::LocalChangesOnly,returns);b.CreateBr(cast<BasicBlock>(map[&source->getEntryBlock()]));clearDebug(*f);observe(*m,*f,false);lowerWide(*m,*f);unsigned slots=6;
  if(q)slots=cut(*m,*f);else {
   auto *first=&f->getEntryBlock();auto *guard=BasicBlock::Create(c,"record.guard",f,first),*bad=BasicBlock::Create(c,"null.record",f);IRBuilder<> at(guard);at.CreateCondBr(at.CreateICmpEQ(f->getArg(0),ConstantPointerNull::get(at.getPtrTy())),bad,first);at.SetInsertPoint(bad);at.CreateRet(at.getInt64(2));for(auto *ret:returns){IRBuilder<> r(ret);r.CreateStore(ret->getReturnValue(),r.CreateConstGEP1_64(r.getInt64Ty(),f->getArg(0),5));ret->setOperand(0,r.getInt64(1));}describe(*m,*f,slots);outs()<<"slots,bytes,source_loops,step_loops,cuts,spill_values\n6,48,1,1,0,0\n";
  }
  if(slots>128)report_fatal_error("Fixture record too small");f->setSection("");f->setVisibility(GlobalValue::DefaultVisibility);f->setLinkage(GlobalValue::ExternalLinkage);source->eraseFromParent();SmallVector<GlobalVariable*,4> remove;for(auto &g:m->globals())if(g.getName()=="cyc2ns" || g.getName()=="__use_tsc" || g.getName()=="jiffies_64")remove.push_back(&g);for(auto *g:remove){g->removeDeadConstantUsers();if(!g->use_empty())report_fatal_error("Unresolved source global");g->eraseFromParent();}auto *selected=q>1?group(*m,*f,q,slots):f;auto *storage=m->getGlobalVariable("storage");if(!storage)return 6;auto *entry=Function::Create(FunctionType::get(b.getInt32Ty(),{b.getPtrTy()},false),GlobalValue::ExternalLinkage,"clock_entry",*m);entry->setSection("tc");b.SetInsertPoint(BasicBlock::Create(c,"entry",entry));b.CreateRet(b.CreateTrunc(b.CreateCall(selected,{b.CreateConstGEP1_64(b.getInt64Ty(),storage,0)}),b.getInt32Ty()));scalarDebug(*m,*entry,true);m->setTargetTriple("bpf");m->setDataLayout("e-m:e-p:64:64-i64:64-i128:128-n32:64-S128");
 }else return 6;
 if(verifyModule(*m,&errs()))return 7;std::error_code ec;raw_fd_ostream output(argv[4],ec);if(ec)return 8;WriteBitcodeToFile(*m,output);return 0;
}
