// SPDX-License-Identifier: GPL-2.0-only
#include "percpu_sources.h"
#include "percpu_local_effects.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main() {
  unsigned checks=0;
  auto expect=[&](bool value,unsigned line=__builtin_LINE()) {
    ++checks;
    if(!value) { std::fprintf(stderr,"GS_LOCAL_FAILURE line=%u check=%u\n",line,checks); std::abort(); }
  };
  auto footprint=[&](CallBase &operation,unsigned bits) {
    auto memory=ebpfos::koperationMemoryAccess(operation,operation.getArgOperandUse(0));
    expect(memory && memory->writes && memory->bytes==bits/8);
    for(unsigned i=1;i<operation.arg_size();++i)
      expect(!ebpfos::koperationMemoryAccess(operation,operation.getArgOperandUse(i)));
  };
  for(unsigned bits:{32u,64u})for(unsigned form=0;form<21;++form) {
    LLVMContext context;Module module("GS local arithmetic",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *integer=Type::getIntNTy(context,bits);
    auto *source=new GlobalVariable(module,integer,false,GlobalValue::ExternalLinkage,
        ConstantInt::get(integer,0x80000001),"counter");
    source->setAlignment(Align(8));source->setSection(".data..percpu");
    if(form==12)source->setAlignment(Align(1));
    auto *offsets=ArrayType::get(Type::getInt64Ty(context),8);
    new GlobalVariable(module,offsets,false,GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(offsets),"__per_cpu_offset");
    auto *table=module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
    if(form!=7)table->addOperand(MDNode::get(context,{MDString::get(context,
        bits==32?"local_add32":"local_add64"),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),123))}));
    auto *function=Function::Create(FunctionType::get(Type::getInt8Ty(context),{integer},false),
        GlobalValue::ExternalLinkage,"update",module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",function));
    bool flag=form==1 || form==2 || form==9;
    bool binary=form==3 || form==4 || form==5 || form==6;
    std::string op=form==1?"dec":form==5||form==6?"sub":binary?"add":"inc";
    std::string suffix=bits==32?"l":"q";
    std::string text=op+suffix+" %gs:$0";
    std::string constraints="=*m,";
    if(flag)constraints+=form==2?"={@ccs},":form==9?"={@ccc},":"={@cce},";
    constraints+="*m";
    SmallVector<Value *,3> args{source,source};
    SmallVector<Type *,3> types{builder.getPtrTy(),builder.getPtrTy()};
    if(binary) {
      text=op+suffix+" $2,%gs:$0";constraints+=form==4||form==6?",i":",r";
      args.push_back(form==4||form==6?static_cast<Value *>(builder.getIntN(bits,-3)):function->getArg(0));types.push_back(integer);
    }
    constraints+=",~{memory},~{dirflag},~{fpsr},~{flags}";
    if(form==8)text="lock "+text;
    if(form==10)text="inc"+suffix+" $0";
    if(form==11)text+="\ninc"+suffix+" %gs:$0";
    auto *type=FunctionType::get(flag?builder.getInt8Ty():builder.getVoidTy(),types,false);
    auto *call=builder.CreateCall(type,InlineAsm::get(type,text,constraints,true),args);
    for(unsigned i=0;i<2;++i)call->addParamAttr(i,Attribute::get(context,Attribute::ElementType,integer));
    builder.CreateRet(flag?static_cast<Value *>(call):builder.getInt8(0));
    if(form==13) {
      IRBuilder<> escape(call);
      auto *target=Function::Create(FunctionType::get(builder.getVoidTy(),{builder.getPtrTy()},false),
          GlobalValue::ExternalLinkage,"escape",module);
      escape.CreateCall(target,{source});
    }
    if(form==14) {IRBuilder<> ordinary(call);ordinary.CreateLoad(integer,source);}
    if(form==15)module.setModuleInlineAsm(".lto_discard counter\n");
    if(form==16)module.setModuleInlineAsm(".set alias, counter\n");
    if(form==17)module.setModuleInlineAsm(".section \".export_symbol\",\"a\"; .quad counter; .previous\n");
    if(form==18)module.setModuleInlineAsm(".section \".export_symbol\",\"a\"; .quad counter; .section .data; .quad counter\n");
    if(form==19)module.setModuleInlineAsm(".data; .pushsection .export_symbol; .quad counter; .popsection\n");
    if(form==20)module.setModuleInlineAsm(".data; .pushsection .export_symbol; .quad counter; .popsection; .quad counter\n");
    x86_effects::analyzeCpuStorage(module);
    bool changed=x86_effects::lowerGsLocalArithmetic(*call);
    expect(changed==(form<7 || form==15 || form==17 || form==19));
    unsigned operations=0,loads=0,stores=0,atomics=0;
    for(auto &block:*function)for(auto &instruction:block) {
      loads+=isa<LoadInst>(instruction);stores+=isa<StoreInst>(instruction);
      atomics+=isa<AtomicRMWInst>(instruction)||isa<AtomicCmpXchgInst>(instruction);
      if(auto *next=dyn_cast<CallBase>(&instruction))if(next->getMetadata("ebpfos.koperation.func")) {
        ++operations;footprint(*next,bits);
      }
    }
    expect(loads==(form==14) && !stores && !atomics);
    expect(operations==unsigned(changed));
    expect(bool(module.getGlobalVariable("__ebpfos_percpu_counter"))==changed);
    expect(!verifyModule(module,&errs()));
    if(changed)expect(x86_effects::lowerGsLocalArithmetic(module)==0);
  }
  for (unsigned bits : {32u, 64u}) for (unsigned form = 0; form < 13; ++form) {
    LLVMContext context; Module module("GS XADD", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *integer = Type::getIntNTy(context, bits);
    auto *source = new GlobalVariable(module, integer, false,
        GlobalValue::ExternalLinkage, ConstantInt::get(integer, 7), "counter");
    source->setAlignment(Align(form == 3 || form == 11 ? 1 : 8));
    source->setSection(form >= 10 ? ".data" : ".data..percpu");
    auto *offsets = ArrayType::get(Type::getInt64Ty(context), 8);
    new GlobalVariable(module, offsets, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(offsets), "__per_cpu_offset");
    auto *table = module.getOrInsertNamedMetadata("ebpfos.koperation.bindings");
    if (form != 2 && form != 12) table->addOperand(MDNode::get(context, {
        MDString::get(context, bits == 32 ? "local_add32" : "local_add64"),
        ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), 123))}));
    auto *function = Function::Create(FunctionType::get(integer, {integer}, false),
        GlobalValue::ExternalLinkage, "update", module);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
    auto *type = FunctionType::get(integer,
        {builder.getPtrTy(), integer, builder.getPtrTy()}, false);
    std::string text = bits == 32 ? "xaddl $0,%gs:$1" : "xaddq $0,%gs:$1";
    if (form == 1) text = "lock " + text;
    if (form == 4) text = bits == 32 ? "xaddl $0,%fs:$1" : "xaddq $0,%fs:$1";
    if (form == 5) text += "\n" + text;
    if (form == 6) text = "rep " + text;
    if (form == 7) text = ".pushsection .smp_locks,\"a\"\n.popsection\n" + text;
    if (form >= 10) text = bits == 32 ? "xaddl $0,$1" : "xaddq $0,$1";
    auto *assembly = InlineAsm::get(type, text,
        "=r,=*m,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}", true);
    Value *duplicate = source;
    if (form == 8) duplicate = new GlobalVariable(module, integer, false,
        GlobalValue::ExternalLinkage, ConstantInt::get(integer, 0), "different");
    auto *call = builder.CreateCall(type, assembly, {source, function->getArg(0), duplicate});
    call->addParamAttr(0, Attribute::get(context, Attribute::ElementType, integer));
    call->addParamAttr(2, Attribute::get(context, Attribute::ElementType, integer));
    builder.CreateRet(call);
    if (form == 9) { IRBuilder<> ordinary(call); ordinary.CreateLoad(integer, source); }
    x86_effects::analyzeCpuStorage(module);
    bool changed = asm_lifter::liftXadd(call, assembly);
    // The XADD descriptor retains the unlocked x86 instruction's unaligned
    // access; it does not claim alignment for a BPF atomic IR operation.
    expect(changed == (form == 0 || form == 1 || form == 3 || form == 7 || form == 10 || form == 11));
    unsigned operations = 0, atomics = 0;
    for (auto &block : *function) for (auto &instruction : block) {
      atomics += isa<AtomicRMWInst>(instruction);
      if (auto *next = dyn_cast<CallBase>(&instruction))if(next->getMetadata("ebpfos.koperation.func")) {
        ++operations;footprint(*next,bits);
      }
    }
    expect(operations == unsigned(form == 0 || form == 3 || form == 7 || form == 10 || form == 11));
    expect(atomics == unsigned(form == 1));
    expect(!verifyModule(module, &errs()));
  }
  for (unsigned bits : {32u, 64u}) for (unsigned form = 0; form < 14; ++form)
    for (bool flag : {false, true}) {
    LLVMContext context; Module module("local CMPXCHG", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *integer = Type::getIntNTy(context, bits);
    auto *source = new GlobalVariable(module, integer, false,
        GlobalValue::ExternalLinkage, ConstantInt::get(integer, 7), "counter");
    source->setAlignment(Align(form == 3 ? 1 : 8));
    source->setSection(form == 10 ? ".data" : ".data..percpu");
    auto *offsets = ArrayType::get(Type::getInt64Ty(context), 8);
    new GlobalVariable(module, offsets, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(offsets), "__per_cpu_offset");
    if (form != 2) module.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(
        MDNode::get(context, {MDString::get(context,
            bits == 32 ? "local_cmpxchg32" : "local_cmpxchg64"),
            ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context), 123))}));
    Type *result = flag ? static_cast<Type *>(form == 13 ?
        StructType::get(context, {integer, Type::getInt8Ty(context)}) :
        StructType::get(context, {Type::getInt8Ty(context), integer})) : integer;
    auto *function = Function::Create(FunctionType::get(result, {integer, integer}, false),
        GlobalValue::ExternalLinkage, "update", module);
    IRBuilder<> builder(BasicBlock::Create(context, "entry", function));
    auto *type = FunctionType::get(result, flag ?
        ArrayRef<Type *>({builder.getPtrTy(), integer, builder.getPtrTy(), integer}) :
        ArrayRef<Type *>({builder.getPtrTy(), integer, integer, builder.getPtrTy()}), false);
    std::string text = "cmpxchg" + std::string(bits == 32 ? "l" : "q") +
        (flag ? " $3,%gs:$1" : " $2,%gs:$1");
    if (form == 1) text = "lock " + text;
    if (form == 4) text.replace(text.find("%gs"), 3, "%fs");
    if (form == 5) text += "\n" + text;
    if (form == 6) text = "rep " + text;
    if (form == 7) text = ".pushsection .smp_locks,\"a\"\n.popsection\n" + text;
    if (form == 10) text.replace(text.find("%gs:"), 4, "");
    if (form >= 12 && flag) text = "cmpxchg" + std::string(bits == 32 ? "l" : "q") +
        (form == 13 ? " $4,%gs:$2" : " $3,%gs:$2");
    auto *assembly = InlineAsm::get(type, text, flag ?
        (form == 13 ? "={ax},={@ccz},=*m,0,r,*m,~{memory},~{dirflag},~{fpsr},~{flags}" :
        form == 12 ? "={@ccz},={ax},=*m,r,1,*m,~{memory},~{dirflag},~{fpsr},~{flags}" :
        "={@ccz},=*m,={ax},r,*m,2,~{memory},~{dirflag},~{fpsr},~{flags}") :
        "={ax},=*m,r,0,*m,~{memory},~{dirflag},~{fpsr},~{flags}", true);
    Value *duplicate = source;
    if (form == 8) duplicate = new GlobalVariable(module, integer, false,
        GlobalValue::ExternalLinkage, ConstantInt::get(integer, 0), "different");
    SmallVector<Value *, 4> arguments{source, function->getArg(0),
        flag ? duplicate : function->getArg(1), flag ? function->getArg(1) : duplicate};
    if (form == 12 && flag) std::swap(arguments[2], arguments[3]);
    if (form == 13 && flag) arguments = {source, function->getArg(1), function->getArg(0), duplicate};
    auto *call = builder.CreateCall(type, assembly, arguments);
    call->addParamAttr(0, Attribute::get(context, Attribute::ElementType, integer));
    call->addParamAttr(flag && form < 12 ? 2 : 3, Attribute::get(context, Attribute::ElementType, integer));
    builder.CreateRet(call);
    if (form == 9) { IRBuilder<> ordinary(call); ordinary.CreateLoad(integer, source); }
    if (form == 11) module.setModuleInlineAsm(".set alias, counter\n");
    x86_effects::analyzeCpuStorage(module);
    bool changed = asm_lifter::liftCmpxchg(call, assembly);
    expect(changed == (form == 0 || form == 1 || form == 3 || form == 7 || form == 10 || form >= 12));
    unsigned operations = 0, atomics = 0;
    for (auto &block : *function) for (auto &instruction : block) {
      atomics += isa<AtomicCmpXchgInst>(instruction);
      if (auto *next = dyn_cast<CallBase>(&instruction))if(next->getMetadata("ebpfos.koperation.func")) {
        ++operations;footprint(*next,bits);
      }
    }
    expect(operations == unsigned(form == 0 || form == 3 || form == 7 || form == 10 || form >= 12));
    expect(atomics == unsigned(form == 1));
    expect(!verifyModule(module, &errs()));
  }
  std::printf("GS_LOCAL_CHECKS %u\n",checks);
}
