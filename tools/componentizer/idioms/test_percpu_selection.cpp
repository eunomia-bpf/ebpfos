// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_sources.h"
#include "bitmap_scan_bounds.h"
#include "../native_set/kernel_percpu_storage.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  unsigned checks=0;
  auto expect=[&](bool value){++checks;if(!value)std::abort();};
  // Each control starts with the complete source use graph.
  for (unsigned control=0;control<11;++control) {
    LLVMContext context;Module module("CPU selection",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *word=Type::getInt32Ty(context);auto *wide=Type::getInt64Ty(context);
    auto *source=new GlobalVariable(module,word,false,GlobalValue::ExternalLinkage,
        ConstantInt::get(word,17),"state");
    source->setAlignment(Align(64));source->setSection(".data..percpu");
    auto *array=ArrayType::get(wide,8);
    auto *table=new GlobalVariable(module,array,false,GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array),"__per_cpu_offset");
    auto *function=Function::Create(FunctionType::get(word,{wide},false),
        GlobalValue::ExternalLinkage,"access",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    auto *index=&*function->arg_begin();
    auto *slot=builder.CreateGEP(array,table,{builder.getInt32(0),index});
    auto *offset=builder.CreateLoad(wide,slot);
    auto *base=ConstantExpr::getPtrToInt(source,wide);
    auto *sum=builder.CreateAdd(offset,base);
    auto *selected=cast<IntToPtrInst>(builder.CreateIntToPtr(sum,builder.getPtrTy()));
    builder.CreateStore(builder.getInt32(23),selected);
    auto *read=builder.CreateLoad(word,selected);
    auto *asmType=FunctionType::get(word,{builder.getPtrTy()},false);
    auto *gs=builder.CreateCall(asmType,InlineAsm::get(asmType,"movl %gs:$1,$0","=r,*m",true),{source});
    gs->addParamAttr(0,Attribute::get(context,Attribute::ElementType,word));
    builder.CreateRet(builder.CreateAdd(read,gs));
    if(control==1) offset->setVolatile(true);
    if(control==2) offset->setAtomic(AtomicOrdering::Monotonic);
    if(control==3) table->setName("unknown_offset");
    if(control==4) cast<Instruction>(sum)->setOperand(0,index);
    if(control==5) {
      IRBuilder<> extra(gs);extra.CreatePtrToInt(selected,wide); // escape/serialization
    }
    if(control==6) {
      IRBuilder<> extra(gs);extra.CreateLoad(word,source); // ordinary template alias
    }
    if(control==7) {
      IRBuilder<> extra(gs);
      auto *callee=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false),
          GlobalValue::ExternalLinkage,"escape",module);
      extra.CreateCall(callee,{selected});
    }
    if(control==8) {
      IRBuilder<> extra(gs);
      auto *wrong=extra.CreateCall(asmType,InlineAsm::get(asmType,"movl %gs:$1,$0","=r,*m",true),{selected});
      wrong->addParamAttr(0,Attribute::get(context,Attribute::ElementType,word));
    }
    if(control==9 || control==10) {
      IRBuilder<> extra(read);
      auto *displacement = control==9 ? static_cast<Value *>(extra.getInt64(4)) : index;
      read->setOperand(0,extra.CreateGEP(extra.getInt8Ty(),selected,displacement));
    }
    x86_effects::analyzeCpuStorage(module);
    expect(!module.getGlobalVariable("__ebpfos_percpu_state"));
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    IRBuilder<> effect(gs);
    expect(!x86_effects::cpuStorageAddress(effect,source,32,x86_effects::CpuAccess::Read));
    expect(offset->getParent() && selected->getParent());
    expect(function->getArg(0)->getType()->isIntegerTy(64));
    x86_effects::analyzeCpuStorage(module);
    expect(!module.getGlobalVariable("__ebpfos_percpu_state"));
    expect(!verifyModule(module,&errs()));
  }
  // Only cttz + 1 advances past the selected CPU. Toggling the low
  // bit can revisit the same CPU and must not introduce an exit.
  // Reloaded masks, higher bits and a visible cursor keep their scan.
  for (unsigned mode=0;mode<5;++mode) {
    bool toggle=mode==1;
    LLVMContext ctx;Module m("CPU mask",ctx);
    IRBuilder<> b(ctx);
    auto *f=Function::Create(FunctionType::get(b.getInt64Ty(),{b.getInt64Ty()},false),
                             GlobalValue::ExternalLinkage,"visit",m);
    auto *entry=BasicBlock::Create(ctx,"entry",f),*head=BasicBlock::Create(ctx,"head",f);
    auto *step=BasicBlock::Create(ctx,"step",f),*exit=BasicBlock::Create(ctx,"exit",f);
    b.SetInsertPoint(entry);b.CreateBr(head);
    b.SetInsertPoint(head);
    auto *cpu=b.CreatePHI(b.getInt64Ty(),2);
    auto *sum=b.CreatePHI(b.getInt64Ty(),2);
    cpu->addIncoming(b.getInt64(0),entry);
    sum->addIncoming(b.getInt64(0),entry);
    Value *word=f->getArg(0);
    if (mode==2) {
      auto *slot=new GlobalVariable(m,b.getInt64Ty(),false,GlobalValue::ExternalLinkage,nullptr,"mask");
      word=b.CreateLoad(b.getInt64Ty(),slot,true);
    }
    auto *bits=b.CreateAnd(b.CreateShl(b.getInt64(-1),cpu),word);
    if (mode!=3)bits=b.CreateAnd(bits,255);
    b.CreateCondBr(b.CreateIsNull(bits),exit,step);
    b.SetInsertPoint(step);
    Value *bit=b.CreateBinaryIntrinsic(Intrinsic::cttz,bits,b.getFalse());
    auto *next=toggle ? b.CreateXor(bit,1) : b.CreateAdd(bit,b.getInt64(1));
    auto *total=b.CreateAdd(sum,mode==4?cpu:bit);
    sum->addIncoming(total,step);
    cpu->addIncoming(next,step);
    b.CreateCondBr(b.CreateICmpULT(next,b.getInt64(8)),head,exit);
    b.SetInsertPoint(exit);
    auto *result=b.CreatePHI(b.getInt64Ty(),2);
    result->addIncoming(sum,head);result->addIncoming(total,step);
    b.CreateRet(result);
    expect(ebpfos::boundBitmapScans(*f)==unsigned(!toggle));
    expect((cpu->getIncomingBlock(1)!=step)==(mode==0));
    if (mode==0) {
      auto *carry=cast<PHINode>(sum->getIncomingValue(1));
      expect(carry->getIncomingValueForBlock(head)==sum && carry->getIncomingValueForBlock(step)==total);
    }
    expect(!verifyModule(m,&errs()));
  }
  // Separate predecessors extend the same signed index after code motion.
  // A different index or an arbitrary wide value must retain its own edge.
  LLVMContext context;Module module("joined CPU index",context);
  auto *word=Type::getInt32Ty(context),*wide=Type::getInt64Ty(context);
  auto *array=ArrayType::get(wide,8);
  auto *table=new GlobalVariable(module,array,false,GlobalValue::ExternalLinkage,
      nullptr,"__per_cpu_offset");
  auto *function=Function::Create(FunctionType::get(wide,{word,word,wide},false),
      GlobalValue::ExternalLinkage,"offset",module);
  IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
  auto *left=BasicBlock::Create(context,"left",function);
  auto *right=BasicBlock::Create(context,"right",function);
  auto *join=BasicBlock::Create(context,"join",function);
  auto *cpu=function->getArg(0);
  builder.CreateCondBr(builder.CreateIsNull(cpu),left,right);
  builder.SetInsertPoint(left);
  auto *a=builder.CreateSExt(cpu,wide);
  // Bitmap scans can join a sign-extended bit number and a constant.
  auto *bit=builder.CreateBinaryIntrinsic(Intrinsic::cttz,function->getArg(2),builder.getFalse());
  auto *shifted=builder.CreateAShr(builder.CreateShl(bit,32),32);
  builder.CreateBr(join);
  builder.SetInsertPoint(right);
  auto *b=builder.CreateSExt(cpu,wide);
  auto *other=builder.CreateSExt(function->getArg(1),wide);
  auto *unsignedIndex=builder.CreateZExt(cpu,wide);
  builder.CreateBr(join);
  builder.SetInsertPoint(join);
  auto *index=builder.CreatePHI(wide,2);
  index->addIncoming(a,left);index->addIncoming(b,right);
  auto *offset=builder.CreateLoad(wide,builder.CreateGEP(array,table,{builder.getInt32(0),index}));
  expect(ebpfos::cpuOffsetLoadIndex(offset,table)==cpu);
  index->setIncomingValue(1,other);
  expect(!ebpfos::cpuOffsetLoadIndex(offset,table));
  index->setIncomingValue(1,unsignedIndex);
  expect(!ebpfos::cpuOffsetLoadIndex(offset,table));
  index->setIncomingValue(1,function->getArg(2));
  expect(!ebpfos::cpuOffsetLoadIndex(offset,table));
  index->setIncomingValue(0,shifted);
  index->setIncomingValue(1,builder.getInt64(8));
  expect(ebpfos::cpuOffsetLoadIndex(offset,table)==index);
  // The same join can precede the sign extension. Its sign bit must
  // stay clear on every edge, including the constant fallback.
  index->setIncomingValue(0,bit);
  auto *extended=builder.CreateAShr(builder.CreateShl(index,32),32);
  auto *slot=builder.CreateGEP(array,table,{builder.getInt32(0),extended});
  auto *readOffset=builder.CreateLoad(wide,slot);
  expect(ebpfos::cpuOffsetLoadIndex(readOffset,table)==extended);
  index->setIncomingValue(1,builder.getInt64(1ULL<<31));
  expect(!ebpfos::cpuOffsetLoadIndex(readOffset,table));
  index->setIncomingValue(0,shifted);
  index->setIncomingValue(1,builder.getInt64(1ULL<<32));
  expect(!ebpfos::cpuOffsetLoadIndex(offset,table));
  index->setIncomingValue(0,a);
  index->setIncomingValue(1,b);

  // Exercise storage binding with a nonzero member displacement. Only direct
  // null tests refer to the selected area. Other uses still need the field.
  auto *data=btf__new_empty();expect(data);
  int value=btf__add_int(data,"word",8,0);
  int layout=btf__add_struct(data,"__percpu_layout",64);
  expect(!btf__add_field(data,"counter",value,128,0));
  int area=btf__add_var(data,"__percpu_area",BTF_VAR_GLOBAL_ALLOCATED,layout);
  int member=btf__add_var(data,"counter",BTF_VAR_GLOBAL_ALLOCATED,value);
  int perCpu=btf__add_type_tag(data,"percpu",value);
  expect(btf__add_var(data,"slot",BTF_VAR_GLOBAL_ALLOCATED,btf__add_ptr(data,perCpu))>0);
  unsigned size=0;auto *bytes=btf__raw_data(data,&size);
  {std::ofstream out(argv[1],std::ios::binary);out.write(static_cast<const char *>(bytes),size);}
  btf__free(data);
  ebpfos::BTF image(argv[1]);expect(image.data);
  auto symbol=[&](Type *type,StringRef name) {
    auto *g=new GlobalVariable(module,type,false,GlobalValue::ExternalLinkage,nullptr,name);
    g->setSection(".ksyms");return g;
  };
  table->setSection(".ksyms");
  auto *root=symbol(array,"__percpu_area"),*counter=symbol(wide,"counter");
  auto id=[&](unsigned n){return ConstantAsMetadata::get(builder.getInt32(n));};
  root->setMetadata("ebpfos.percpu.area.root",MDNode::get(context,id(64)));
  counter->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{id(member),id(value)}));
  counter->setMetadata("ebpfos.percpu.area",MDNode::get(context,{id(area),id(layout),id(16),id(64)}));
  auto *sum=builder.CreateAdd(offset,builder.CreatePtrToInt(counter,wide));
  auto *address=builder.CreateIntToPtr(sum,builder.getPtrTy());
  auto *eq=cast<ICmpInst>(builder.CreateIsNull(address));
  auto *ne=cast<ICmpInst>(builder.CreateICmpNE(ConstantPointerNull::get(builder.getPtrTy()),address));
  auto *peer=cast<ICmpInst>(builder.CreateICmpEQ(address,counter));
  auto *missing=BasicBlock::Create(context,"missing",function);
  auto *present=BasicBlock::Create(context,"present",function);
  builder.CreateCondBr(eq,missing,present);
  builder.SetInsertPoint(missing);builder.CreateRet(builder.getInt64(0));
  builder.SetInsertPoint(present);
  auto *read=builder.CreateLoad(wide,address);
  builder.CreateRet(read);
  SmallPtrSet<GlobalVariable *,1> bound;
  expect(ebpfos::native_set::selectKernelCpuInstances(module,true,image,bound)==1);
  auto *selected=dyn_cast<CallInst>(eq->getOperand(0));
  expect(selected && selected->getArgOperand(0)==root && selected->getArgOperand(1)==cpu);
  expect(ne->getOperand(1)==selected);
  expect(peer->getOperand(0)==read->getPointerOperand());
  int64_t displacement=0;
  expect(GetPointerBaseWithConstantOffset(read->getPointerOperand(),displacement,module.getDataLayout())
         ==selected && displacement==16);
  // A zero comparison on the address word can precede the cast in a
  // different block. Only exact zero tests of the same word can share the selection.
  for(unsigned mode=0;mode<10;++mode) {
    auto *f=Function::Create(FunctionType::get(wide,{word},false),
        GlobalValue::ExternalLinkage,"guard",module);
    IRBuilder<> b(BasicBlock::Create(context,"entry",f));
    auto *slot=b.CreateGEP(array,table,{b.getInt32(0),f->getArg(0)});
    auto *bits=b.CreateAdd(b.CreateLoad(wide,slot),b.CreatePtrToInt(counter,wide));
    // The cast can precede the test, or an independent read can separate
    // the test from its address calculation.
    auto *early=mode==5 || mode==8 ? b.CreateIntToPtr(bits,b.getPtrTy()):nullptr;
    if(mode==4)b.CreateLoad(wide,slot,true);
    auto *yes=BasicBlock::Create(context,"yes",f),*no=BasicBlock::Create(context,"no",f);
    ICmpInst *sideTest=nullptr;
    if(mode>=6) {
      // A bypass to the load means the comparison cannot guard the cast.
      auto *check=BasicBlock::Create(context,"check",f);
      auto *side=mode==9 ? BasicBlock::Create(context,"side",f) : mode==7 ? yes:no;
      b.CreateCondBr(b.CreateIsNull(f->getArg(0)),side,check);
      if(mode==9) {
        b.SetInsertPoint(side);
        sideTest=cast<ICmpInst>(b.CreateIsNull(b.CreateIntToPtr(bits,b.getPtrTy())));
        b.CreateRet(b.CreateZExt(sideTest,wide));
      }
      b.SetInsertPoint(check);
    }
    auto *guard=mode==0 ? b.CreateICmpEQ(b.getInt64(0),bits) :
                          b.CreateICmpNE(bits,b.getInt64(mode==2));
    auto *branch=b.CreateCondBr(guard,mode==0 ? no:yes,mode==0 ? yes:no);
    b.SetInsertPoint(no);
    // The early cast dominates both comparisons, even on the bypass edge.
    auto *otherTest=mode==8 ? b.CreateZExt(b.CreateIsNull(bits),wide):nullptr;
    b.CreateRet(otherTest ? otherTest : mode==3 ? bits:b.getInt64(0));
    b.SetInsertPoint(yes);
    auto *load=b.CreateLoad(wide,early ? early:b.CreateIntToPtr(bits,b.getPtrTy()));
    b.CreateRet(load);
    expect(ebpfos::native_set::selectKernelCpuInstances(module,true,image,bound)==(sideTest ? 2:1));
    if(sideTest) {
      auto *local=cast<CallInst>(sideTest->getOperand(0));
      expect(local->getParent()==sideTest->getParent());
    }
    auto *test=cast<ICmpInst>(branch->getCondition());
    expect(test->getPredicate()==(mode==0 ? ICmpInst::ICMP_EQ:ICmpInst::ICMP_NE));
    if(mode<2 || (mode>=4 && mode!=7)) {
      auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),displacement,module.getDataLayout());
      expect(isa<CallInst>(base) && displacement==16 && test->getOperand(0)==base);
      expect(isa<ConstantPointerNull>(test->getOperand(1)));
      if(sideTest)expect(cast<CallInst>(base)->getParent()==test->getParent());
      if(otherTest) {
        auto *other=cast<ICmpInst>(cast<ZExtInst>(otherTest)->getOperand(0));
        expect(other->getPredicate()==ICmpInst::ICMP_EQ && other->getOperand(0)==base);
      }
    } else expect(test->getOperand(0)==bits);
  }
  // Visit the second cast first in block order. Only the checked path
  // permits sharing. With a bypass, neither cast dominates the other.
  for(bool bypass:{false,true}) {
    auto *f=Function::Create(FunctionType::get(wide,{word},false),
        GlobalValue::ExternalLinkage,"pointer_guard",module);
    IRBuilder<> b(BasicBlock::Create(context,"entry",f));
    auto *slot=b.CreateGEP(array,table,{b.getInt32(0),f->getArg(0)});
    auto *bits=b.CreateAdd(b.CreateLoad(wide,slot),b.CreatePtrToInt(counter,wide));
    auto *yes=BasicBlock::Create(context,"yes",f),*check=BasicBlock::Create(context,"check",f);
    auto *no=BasicBlock::Create(context,"no",f);
    if(bypass)b.CreateCondBr(b.CreateIsNull(f->getArg(0)),yes,check);
    else b.CreateBr(check);
    b.SetInsertPoint(check);
    auto *guard=cast<ICmpInst>(b.CreateIsNull(b.CreateIntToPtr(bits,b.getPtrTy())));
    b.CreateCondBr(guard,no,yes);
    b.SetInsertPoint(no);b.CreateRet(b.getInt64(0));
    b.SetInsertPoint(yes);
    auto *load=b.CreateLoad(wide,b.CreateIntToPtr(bits,b.getPtrTy()));
    b.CreateRet(load);
    expect(ebpfos::native_set::selectKernelCpuInstances(module,true,image,bound)==(bypass ? 2:1));
    auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),displacement,module.getDataLayout());
    expect(isa<CallInst>(base) && displacement==16 && (guard->getOperand(0)==base)==!bypass);
  }
  // A choice may test the area only if both inputs select the same
  // coordinate. An unrelated address or a different field stays intact.
  // A null alternative may only contribute to a guarded field access.
  // A full address word may carry the test. A truncated, observed or
  // nonzero comparison must keep the original field pointer.
  // A nested null arm must stay intact if another use observes it,
  // the outer field differs or the final null edge exposes the value.
  for(unsigned mode=0;mode<18;++mode) {
    bool nested=mode>=10 && mode<=13;
    bool nullArm=mode>=4 && !nested;
    auto *f=Function::Create(FunctionType::get(wide,{word,word},false),
        GlobalValue::ExternalLinkage,"choice",module);
    IRBuilder<> b(BasicBlock::Create(context,"entry",f));
    auto instance=[&](Value *index,Value *symbol) {
      auto *slot=b.CreateGEP(array,table,{b.getInt32(0),index});
      auto *sum=b.CreateAdd(b.CreateLoad(wide,slot),b.CreatePtrToInt(symbol,wide));
      return b.CreateIntToPtr(sum,b.getPtrTy());
    };
    auto *first=instance(f->getArg(0),counter);
    Value *inner=nullptr;
    if(nested) {
      inner=b.CreateSelect(b.CreateIsNull(f->getArg(1)),first,Constant::getNullValue(b.getPtrTy()));
      first=inner;
    }
    Value *second=nullArm ? Constant::getNullValue(b.getPtrTy()) :
        mode==2 ? counter:instance(f->getArg(1),mode==1 || mode==11 ?
        b.CreateGEP(b.getInt8Ty(),counter,b.getInt64(1)):counter);
    auto *choice=b.CreateSelect(b.CreateIsNull(f->getArg(0)),first,second);
    Value *bits=nullptr;
    LoadInst *sideLoad=nullptr;
    ICmpInst *test;
    if(mode>=6 && !nested) {
      bits=b.CreatePtrToInt(choice,mode==7 ? word:wide);
      // Test a second observer, then two separately guarded reads.
      // The last case exposes the field on the null edge.
      if(mode>=14) {
        auto *next=BasicBlock::Create(context,"next",f);
        auto *side=BasicBlock::Create(context,"side",f);
        auto *check=b.CreateICmpNE(bits,b.getInt64(mode==15));
        if(mode==17)b.CreateCondBr(check,next,side);
        else b.CreateCondBr(check,side,next);
        b.SetInsertPoint(side);
        if(mode>=16)sideLoad=b.CreateLoad(wide,choice,true);
        else b.CreateLoad(wide,table,true);
        b.CreateBr(next);
        b.SetInsertPoint(next);
      }
      auto *constant=ConstantInt::get(bits->getType(),mode==9 ? 1:0);
      test=cast<ICmpInst>(b.CreateICmpEQ(constant,bits));
    } else {
      // A second choice alone does not imply a null check.
      test=cast<ICmpInst>(nullArm ? b.CreateIsNull(choice) :
          mode==3 ? b.CreateICmpNE(choice,counter):b.CreateIsNotNull(choice));
    }
    auto *yes=BasicBlock::Create(context,"yes",f),*no=BasicBlock::Create(context,"no",f);
    b.CreateCondBr(test,nullArm ? no:yes,nullArm ? yes:no);
    b.SetInsertPoint(no);
    b.CreateRet(mode==8 ? bits:mode==12 ? b.CreatePtrToInt(inner,wide):
        mode==5 || mode==13 ? b.CreatePtrToInt(choice,wide):b.getInt64(0));
    b.SetInsertPoint(yes);
    auto *used=mode==3 ? b.CreateSelect(b.CreateIsNull(f->getArg(1)),choice,counter):choice;
    auto *load=b.CreateLoad(b.getInt8Ty(),used);
    b.CreateRet(b.CreateZExt(load,wide));
    expect(ebpfos::native_set::selectKernelCpuInstances(module,true,image,bound)==(mode==2 || nullArm ? 1:2));
    auto *base=GetPointerBaseWithConstantOffset(load->getPointerOperand(),displacement,module.getDataLayout());
    if(mode==3)base=cast<SelectInst>(base)->getTrueValue();
    bool factored=mode==0 || mode==4 || mode==6 || mode==10 || mode==14 || mode==16;
    if(sideLoad)expect(sideLoad->getPointerOperand()==load->getPointerOperand());
    expect(base==(bits ? cast<PtrToIntInst>(bits)->getPointerOperand():test->getOperand(0)));
    expect(displacement==(factored ? 16:0));
    auto *select=cast<SelectInst>(base);
    auto *left=select->getTrueValue();
    if(nested) {
      auto *arm=cast<SelectInst>(left);
      expect(isa<ConstantPointerNull>(arm->getFalseValue()));
      left=arm->getTrueValue();
    }
    expect(isa<CallInst>(left)==factored);
    if(nullArm)expect(isa<ConstantPointerNull>(select->getFalseValue()));
    else expect(isa<CallInst>(select->getFalseValue())==factored);
  }
  auto *key=symbol(word,"enabled"),*cpuSlot=symbol(builder.getPtrTy(),"slot");
  bound.insert(key);bound.insert(cpuSlot);
  for(bool positive:{true,false}) {
    auto *f=Function::Create(FunctionType::get(wide,{word},false),
        GlobalValue::ExternalLinkage,"guard",module);
    IRBuilder<> b(BasicBlock::Create(context,"entry",f));
    auto *yes=BasicBlock::Create(context,"yes",f),*no=BasicBlock::Create(context,"no",f);
    auto *enabled=b.CreateLoad(word,key,true);
    b.CreateCondBr(b.CreateICmpSGT(enabled,b.getInt32(0)),positive?yes:no,positive?no:yes);
    b.SetInsertPoint(no);b.CreateRet(b.getInt64(0));
    b.SetInsertPoint(yes);
    auto *pointer=b.CreateLoad(b.getPtrTy(),cpuSlot);
    auto *entry=b.CreateGEP(array,table,{b.getInt32(0),b.CreateSExt(f->getArg(0),wide)});
    auto *sum=b.CreateAdd(b.CreateLoad(wide,entry),b.CreatePtrToInt(pointer,wide));
    auto *read=b.CreateLoad(wide,b.CreateIntToPtr(sum,b.getPtrTy()),true);
    b.CreateRet(read);
    expect(ebpfos::native_set::selectKernelCpuInstances(module,true,image,bound)==!positive);
    expect(isa<IntToPtrInst>(read->getPointerOperand())==positive);
  }
  expect(!verifyModule(module,&errs()));
  std::printf("CPU_SELECTION_CHECKS %u\n",checks);
}
