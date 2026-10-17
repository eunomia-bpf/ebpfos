// SPDX-License-Identifier: GPL-2.0-only
// Change only the diagnostic caller. The selected Linux definitions stay intact.
#include "tools/componentizer/btf_debug_types.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Bitcode/BitcodeWriter.h"
#include "llvm/IR/IRBuilder.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
static unsigned member(ebpfos::BTF &btf,unsigned id,StringRef name,unsigned *target=nullptr) {
 auto *t=btf.type(btf.strip(id));assert(t && btf_is_struct(t));
 for(unsigned n=0;n<btf_vlen(t);++n)if(name==btf__name_by_offset(btf.data,btf_members(t)[n].name_off)) {
  assert(!btf_member_bitfield_size(t,n) && btf_member_bit_offset(t,n)%8==0);
  if(target)*target=btf_members(t)[n].type;return btf_member_bit_offset(t,n)/8;
 } llvm_unreachable("missing member");
}
int main(int argc,char **argv) {
 assert(argc==6);LLVMContext c;SMDiagnostic error;auto m=parseIRFile(argv[1],error,c);assert(m);
 ebpfos::ImageTypes image(argv[2],m->getDataLayout());std::string name=argv[3];bool typed=std::string(argv[4])=="typed";
 auto *entry=m->getFunction("__wk_load_test"),*source=m->getFunction(name);assert(entry&&source);auto *entryScope=entry->getSubprogram();entry->deleteBody();entry->setSubprogram(entryScope);
 DIBuilder debug(*m,true);auto *file=debug.createFile("checked-context.c","/");auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"checked context",true,"",0);
 ebpfos::DebugTypes descriptions(image,debug,file,true);
 auto global=[&](StringRef symbol) {
  auto ids=image.image.find(BTF_KIND_VAR,symbol);assert(ids.size()==1);unsigned type=image.image.type(ids[0])->type;
  auto *old=m->getNamedGlobal(symbol);if(old){old->replaceAllUsesWith(PoisonValue::get(old->getType()));old->eraseFromParent();}
  auto *g=new GlobalVariable(*m,ArrayType::get(Type::getInt8Ty(c),btf__resolve_size(image.image.data,type)),false,
      GlobalValue::ExternalLinkage,typed?nullptr:ConstantAggregateZero::get(ArrayType::get(Type::getInt8Ty(c),btf__resolve_size(image.image.data,type))),symbol);
  if(typed){g->setSection(".ksyms");g->addDebugInfo(debug.createGlobalVariableExpression(unit,symbol,symbol,file,1,descriptions.get(type),false,false));}
  return std::pair<GlobalVariable *,unsigned>{g,type};
 };
 auto *recordType=ArrayType::get(Type::getInt64Ty(c),12);
 auto *record=new GlobalVariable(*m,recordType,false,GlobalValue::ExternalLinkage,ConstantAggregateZero::get(recordType),"context_record");record->setSection(".bss.context");record->setAlignment(Align(8));
 auto *word=debug.createBasicType("word",64,dwarf::DW_ATE_unsigned);
 record->addDebugInfo(debug.createGlobalVariableExpression(unit,"context_record","context_record",file,1,
    debug.createArrayType(768,64,word,debug.getOrCreateArray({debug.getOrCreateSubrange(0,12)})),false));
 IRBuilder<> b(BasicBlock::Create(c,"entry",entry));b.SetCurrentDebugLocation(DILocation::get(c,1,0,entry->getSubprogram()));
 auto ptr=[&](Value *v,unsigned off){return b.CreateGEP(b.getInt8Ty(),v,b.getInt64(off));};
 auto cell=[&](unsigned i){return b.CreateConstGEP2_64(recordType,record,0,i);};
 auto load=[&](Value *p){auto *v=b.CreateLoad(b.getInt64Ty(),p);v->setVolatile(true);v->setAlignment(Align(8));return v;};
 auto *index=load(cell(0));b.CreateStore(b.CreateAdd(index,b.getInt64(1)),cell(0));
 b.CreateStore(b.getInt64(0x123456789abcdef0ULL),cell(1));b.CreateStore(b.getInt64(0xfedcba9876543210ULL),cell(11));
 for(unsigned n=2;n<11;++n)b.CreateStore(b.getInt64(0),cell(n));
 if(name=="ptrace_may_access") {
  auto task=global("init_task");Value *mode;
  // READ|REALCREDS (17) and READ|ATTACH|REALCREDS (19).
  mode=b.CreateOr(b.getInt32(17),b.CreateShl(b.CreateTrunc(b.CreateAnd(index,b.getInt64(1)),b.getInt32Ty()),1));
  auto *call=b.CreateCall(source,{task.first,mode});b.CreateStore(b.CreateZExt(call,b.getInt64Ty()),cell(2));b.CreateStore(b.CreateZExt(mode,b.getInt64Ty()),cell(3));
 } else if(name=="cputime_adjust") {
  auto task=global("init_task");unsigned prevType;unsigned off=member(image.image,task.second,"prev_cputime",&prevType);
  auto *prev=ptr(task.first,off);unsigned ut=member(image.image,prevType,"utime"),st=member(image.image,prevType,"stime");
  auto *beforeU=load(ptr(prev,ut)),*beforeS=load(ptr(prev,st));
  // Original source's rtime==0 filter leaves this existing snapshot unchanged.
  auto *input=new GlobalVariable(*m,ArrayType::get(b.getInt64Ty(),3),false,GlobalValue::InternalLinkage,ConstantAggregateZero::get(ArrayType::get(b.getInt64Ty(),3)),"context_input");
  b.CreateStore(index,input);b.CreateStore(b.CreateMul(index,b.getInt64(13)),ptr(input,8));b.CreateStore(b.getInt64(0),ptr(input,16));
  b.CreateCall(source,{input,prev,cell(4),cell(5)});
  auto *afterU=load(ptr(prev,ut)),*afterS=load(ptr(prev,st));
  b.CreateStore(b.CreateSub(load(cell(4)),beforeU),cell(4));b.CreateStore(b.CreateSub(load(cell(5)),beforeS),cell(5));
  b.CreateStore(b.CreateSub(afterU,beforeU),cell(2));b.CreateStore(b.CreateSub(afterS,beforeS),cell(3));
 } else if(name=="swake_up_one") {
  auto usage=global("rcu_state");unsigned queue,list;
  unsigned off=member(image.image,usage.second,"expedited_wq",&queue);auto *q=ptr(usage.first,off);
  auto *head=ptr(q,member(image.image,queue,"task_list",&list));
  auto *next=ptr(head,member(image.image,list,"next")),*prev=ptr(head,member(image.image,list,"prev"));
  auto pointerLoad=[&](Value *p){auto *v=b.CreateLoad(b.getPtrTy(),p);v->setVolatile(true);return v;};
  auto *ready=b.CreateAnd(b.CreateICmpEQ(pointerLoad(next),head),b.CreateICmpEQ(pointerLoad(prev),head));
  auto *invoke=BasicBlock::Create(c,"empty.queue",entry),*refuse=BasicBlock::Create(c,"occupied.queue",entry);b.CreateCondBr(ready,invoke,refuse);
  b.SetInsertPoint(refuse);b.CreateRet(b.getInt32(2));b.SetInsertPoint(invoke);b.CreateCall(source,{q});
  b.CreateStore(b.CreateZExt(b.CreateICmpEQ(pointerLoad(next),head),b.getInt64Ty()),cell(2));
  b.CreateStore(b.CreateZExt(b.CreateICmpEQ(pointerLoad(prev),head),b.getInt64Ty()),cell(3));
 } else llvm_unreachable("selection");
 b.CreateRet(b.getInt32(0));debug.finalize();assert(descriptions.supported);assert(!verifyModule(*m,&errs()));
 std::error_code ec;raw_fd_ostream out(argv[5],ec);assert(!ec);WriteBitcodeToFile(*m,out);
}
