// SPDX-License-Identifier: GPL-2.0-only
// Storage identity, bounds and excluded semantics, using LLVM objects and MC.
#include "percpu_sources.h"
#include "percpu_symbol_types.h"
#include "../native_set/kernel_percpu_storage.h"
#include "llvm/Support/FileUtilities.h"
#include "llvm/IR/Verifier.h"
#include "../component_link/cpu_coordinates.h"
#include "llvm/Passes/PassBuilder.h"
#include "llvm/Support/Signals.h"
#include "llvm/Support/FileSystem.h"
#include <cstdio>

int main() {
  using namespace llvm;
  sys::PrintStackTraceOnErrorSignal("test_percpu_effects");
  unsigned checks = 0;
  auto expect = [&](bool condition) { ++checks; if (!condition) {
    std::fprintf(stderr,"CPU_EFFECT_FAILED check=%u\n",checks);std::abort();
  } };
  // Invocation register effects do not change this existing producer's
  // pointer return type. Unknown roles and parameter contracts still do.
  for(unsigned mode=0;mode<4;++mode) {
    auto *data=btf__new_empty();expect(data);
    int integer=btf__add_int(data,"unsigned long",8,0);
    int record=btf__add_struct(data,"task_struct",8);
    btf__add_field(data,"value",integer,0,0);
    int pointer=btf__add_ptr(data,record);
    int prototype=btf__add_func_proto(data,pointer);
    int producer=btf__add_func(data,"bpf_ebpfos_kop_current_task",BTF_FUNC_GLOBAL,prototype);
    btf__add_decl_tag(data,"bpf_kfunc",producer,-1);
    btf__add_decl_tag(data,"bpf_kop_payload_id:0",producer,-1);
    if(mode)btf__add_decl_tag(data,mode==2 ? "unknown:return-role" :
        "bpf_kop_preserved_regs:62",producer,mode==3 ? 0:-1);
    int fd;SmallString<128> path;
    expect(!sys::fs::createTemporaryFile("percpu-producer-contract","btf",fd,path));
    __u32 size=0;const void *raw=btf__raw_data(data,&size);
    {raw_fd_ostream output(fd,true);output.write(static_cast<const char *>(raw),size);}
    btf__free(data);
    LLVMContext context;Module module("CPU producer invocation tags",context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    ebpfos::ImageTypes types(path.c_str(),module.getDataLayout());
    auto *slot=new GlobalVariable(module,PointerType::get(context,0),false,
        GlobalValue::ExternalLinkage,nullptr,"current_task");
    x86_effects::bindCpuPointerProducer(module,*slot,types,pointer);
    expect(bool(slot->getMetadata("ebpfos.percpu.pointer-producer"))==(mode<2));
    expect(!slot->getMetadata("ebpfos.percpu.symbol"));
  }
  // The image can expose a CPU pointer directly or in a one-field storage
  // view. Only the immediate pointee's tag qualifies the loaded pointer.
  {
    auto *data=btf__new_empty();expect(data);
    int word=btf__add_int(data,"word",8,0);
    int cpu=btf__add_ptr(data,btf__add_type_tag(data,"percpu",word));
    btf__add_var(data,"direct",BTF_VAR_GLOBAL_ALLOCATED,cpu);
    btf__add_var(data,"plain",BTF_VAR_GLOBAL_ALLOCATED,btf__add_ptr(data,word));
    btf__add_var(data,"deep",BTF_VAR_GLOBAL_ALLOCATED,btf__add_ptr(data,cpu));
    int wrapped=btf__add_var(data,"wrapped",BTF_VAR_GLOBAL_ALLOCATED,cpu);
    btf__add_datasec(data,".data",8);
    expect(!btf__add_datasec_var_info(data,wrapped,0,8));
    expect(ebpfos::native_set::describeGlobalStorageViews(data)==1);
    int fd;SmallString<128> path;
    expect(!sys::fs::createTemporaryFile("cpu-pointer","btf",fd,path));
    FileRemover cleanup(path);
    __u32 size=0;const void *raw=btf__raw_data(data,&size);
    {raw_fd_ostream out(fd,true);out.write(static_cast<const char *>(raw),size);}
    btf__free(data);
    ebpfos::BTF image(path.c_str());expect(image.data);
    for(StringRef name:{"direct","wrapped","plain","deep"}) {
      LLVMContext c;Module m("CPU pointer",c);IRBuilder<> b(c);
      auto *array=ArrayType::get(b.getInt64Ty(),8);
      auto *table=new GlobalVariable(m,array,false,GlobalValue::ExternalLinkage,nullptr,"__per_cpu_offset");
      auto *slot=new GlobalVariable(m,b.getPtrTy(),false,GlobalValue::ExternalLinkage,nullptr,name);
      table->setSection(".ksyms");slot->setSection(".ksyms");
      auto *f=Function::Create(FunctionType::get(b.getPtrTy(),{b.getInt32Ty()},false),
          GlobalValue::ExternalLinkage,"instance",m);
      b.SetInsertPoint(BasicBlock::Create(c,"entry",f));
      auto *base=b.CreateLoad(b.getPtrTy(),slot,true);
      auto *offset=b.CreateLoad(b.getInt64Ty(),b.CreateGEP(array,table,{b.getInt32(0),f->getArg(0)}));
      auto *sum=b.CreateAdd(b.CreatePtrToInt(base,b.getInt64Ty()),offset);
      auto *address=b.CreateIntToPtr(sum,b.getPtrTy());
      auto *ret=b.CreateRet(address);
      SmallPtrSet<GlobalVariable *,1> bound;
      using ebpfos::native_set::selectKernelCpuInstances;
      expect(!selectKernelCpuInstances(m,true,image,bound));
      bound.insert(slot);
      expect(!selectKernelCpuInstances(m,false,image,bound));
      bool selected=name=="direct" || name=="wrapped";
      expect(selectKernelCpuInstances(m,true,image,bound)==unsigned(selected));
      if(selected) {
        auto *call=dyn_cast<CallInst>(ret->getReturnValue()->stripPointerCasts());
        expect(call && call->getArgOperand(0)==base && base->isVolatile());
        expect(call->getArgOperand(1)==f->getArg(0));
      } else expect(ret->getReturnValue()==address);
      expect(!verifyModule(m,&errs()));
    }
  }
  for (unsigned bits : {8U, 16U, 32U, 64U}) {
    LLVMContext context; Module module("CPU storage", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    auto *integer = IntegerType::get(context, bits);
    auto *source = new GlobalVariable(module, integer, false, GlobalValue::ExternalLinkage,
        ConstantInt::get(integer, 0x81), "counter");
    source->setSection(".data..percpu"); source->setAlignment(Align(8));
    auto *offsetsType = ArrayType::get(Type::getInt64Ty(context), 8);
    new GlobalVariable(module, offsetsType, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(offsetsType), "__per_cpu_offset");
    auto *function = Function::Create(FunctionType::get(integer, false),
        GlobalValue::ExternalLinkage, "read", module);
    auto *block = BasicBlock::Create(context, "entry", function);
    IRBuilder<> builder(block);
    auto *type = FunctionType::get(integer, {builder.getPtrTy()}, false);
    std::string suffix = bits == 8 ? "b" : bits == 16 ? "w" : bits == 32 ? "l" : "q";
    auto *assembly = InlineAsm::get(type, "mov"+suffix+" %gs:$1, $0",
        bits == 8 ? "=q,*m" : "=r,*m", true);
    auto *call = builder.CreateCall(type, assembly, {source});
    call->addParamAttr(0, Attribute::get(context, Attribute::ElementType, integer));
    builder.CreateRet(call);
    IRBuilder<> effect(call);
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read));
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    auto *keep = new GlobalVariable(module, builder.getPtrTy(), false,
        GlobalValue::InternalLinkage, source, "addressability");
    keep->setSection(".discard.addressable");
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    auto *original = call->getCalledOperand();
    call->setCalledOperand(InlineAsm::get(type, "mov"+suffix+" $1, $0",
        bits == 8 ? "=q,*m" : "=r,*m", true));
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    call->setCalledOperand(original);
    if (bits == 64) {
      call->setCalledOperand(InlineAsm::get(type, "leaq %gs:$1, $0", "=r,*m", true));
      x86_effects::analyzeCpuStorage(module);
      expect(!source->getMetadata("ebpfos.percpu.gs-only"));
      call->setCalledOperand(original);
    }
    auto *literalType = FunctionType::get(builder.getVoidTy(), false);
    auto *literal = effect.CreateCall(literalType,
        InlineAsm::get(literalType, "movq %gs:counter, %rax", "~{rax}", true));
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    literal->eraseFromParent();
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::LocalRmw));
    expect(!module.getGlobalVariable("__ebpfos_percpu_counter"));
    auto *selected = x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read);
    expect(!selected);
    expect(!module.getGlobalVariable("__ebpfos_percpu_counter"));
    // The original area, initializer and alignment remain the source object.
    expect(source->getSection()==".data..percpu");
    expect(source->getInitializer()==ConstantInt::get(integer,0x81));
    expect(source->getAlign()==Align(8));
    auto *end = effect.CreateGEP(effect.getInt8Ty(), source, effect.getInt64(bits / 8));
    expect(!x86_effects::cpuStorageAddress(effect, end, bits, x86_effects::CpuAccess::Read));
    auto *count = module.getOrInsertNamedMetadata("ebpfos.cpu.instances");
    count->clearOperands();
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read));
    count->addOperand(MDNode::get(context, ConstantAsMetadata::get(effect.getInt32(8))));
    expect(x86_effects::cpuInstances(module) == 8);
    expect(!verifyModule(module, &errs()));
    // A normal C access elsewhere in the same image prevents privatizing
    // the source into CPU instances, even though this body is a GS read.
    effect.CreateLoad(integer, source);
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    expect(!x86_effects::cpuStorageAddress(effect, source, bits, x86_effects::CpuAccess::Read));
  }
  // Even a bounded source index needs original section-base provenance; no
  // private instance array may stand in for that missing producer.
  for (unsigned mask : {1U, 3U}) {
    LLVMContext context; Module module("indexed CPU storage", context);
    module.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> builder(context);
    auto *array = ArrayType::get(builder.getInt64Ty(), 2);
    auto *source = new GlobalVariable(module, array, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array), "indexed");
    source->setSection(".data..percpu"); source->setAlignment(Align(8));
    auto *offsets = ArrayType::get(builder.getInt64Ty(), 4);
    new GlobalVariable(module, offsets, false, GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(offsets), "__per_cpu_offset");
    auto *function = Function::Create(FunctionType::get(builder.getInt64Ty(),
        {builder.getInt64Ty()}, false), GlobalValue::ExternalLinkage, "read", module);
    builder.SetInsertPoint(BasicBlock::Create(context, "entry", function));
    auto *index = builder.CreateAnd(function->getArg(0), builder.getInt64(mask));
    auto *address = builder.CreateGEP(array, source, {builder.getInt64(0), index});
    auto *type = FunctionType::get(builder.getInt64Ty(), {builder.getPtrTy()}, false);
    auto *call = builder.CreateCall(type, InlineAsm::get(type,
        "movq %gs:$1, $0", "=r,*m", true), {address});
    call->addParamAttr(0, Attribute::get(context, Attribute::ElementType, builder.getInt64Ty()));
    builder.CreateRet(call);
    x86_effects::analyzeCpuStorage(module);
    expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    IRBuilder<> effect(call);
    expect(!x86_effects::cpuStorageAddress(effect, address, 64,
        x86_effects::CpuAccess::Read));
    if (mask == 1) {
      effect.CreateLoad(builder.getInt64Ty(), address);
      x86_effects::analyzeCpuStorage(module);
      expect(!source->getMetadata("ebpfos.percpu.gs-only"));
    }
    expect(!verifyModule(module, &errs()));
  }
  LLVMContext context;
  for (unsigned bits : {8U,16U,32U,64U})for (unsigned mode=0;mode<7;++mode) {
    LLVMContext c;Module m("source CPU read choices",c);
    m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> b(c);auto *element=b.getIntNTy(bits);
    auto *array=ArrayType::get(element,4);
    auto *g=new GlobalVariable(m,array,false,GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array),"choices");
    g->setSection(".data..percpu");
    g->setMetadata("ebpfos.percpu.symbol",MDNode::get(c,{
        ConstantAsMetadata::get(b.getInt32(1)),ConstantAsMetadata::get(b.getInt32(2))}));
    m.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(MDNode::get(c,{
        MDString::get(c,"percpu_read"+std::to_string(bits)),ConstantAsMetadata::get(b.getInt32(3))}));
    auto *f=Function::Create(FunctionType::get(element,{b.getInt64Ty()},false),
        GlobalValue::ExternalLinkage,"choose",m);
    b.SetInsertPoint(BasicBlock::Create(c,"entry",f));
    Value *index=f->getArg(0);
    if (mode==0)index=b.CreateAnd(index,b.getInt64(1));
    if (mode==1)index=b.CreateSelect(b.CreateICmpNE(index,b.getInt64(0)),b.getInt64(3),b.getInt64(1));
    if (mode==2)index=b.CreateTrunc(index,b.getInt1Ty());
    if (mode==4)index=b.CreateAnd(index,b.getInt64(7));
    if (mode==5)index=b.CreateAnd(index,b.getInt64(2));
    if (mode==6)index=b.CreateAnd(index,b.getInt64(3));
    Value *address=mode==2 ? b.CreateGEP(element,
        b.CreateGEP(array,g,{b.getInt64(0),b.getInt64(1)}),index) :
        b.CreateGEP(array,g,{b.getInt64(0),index});
    auto *ret=b.CreateRet(ConstantInt::get(element,0));b.SetInsertPoint(ret);
    auto *result=x86_effects::cpuNativeRead(b,address,bits);
    std::fprintf(stderr,"CPU_READ_CHOICE bits=%u mode=%u lowered=%u\n",bits,mode,bool(result));
    expect(bool(result)==(mode<3 || mode==5));
    if(result)ret->setOperand(0,result);
    expect(!verifyModule(m,&errs()));
    unsigned calls=0;
    for(auto &block:*f)for(auto &instruction:block)calls+=isa<CallInst>(instruction);
    expect(calls==((mode<3 || mode==5)?2U:0U));
  }
  // Select a CPU before applying a member offset in its original layout.
  // The argument to stock this_cpu_ptr must remain the whole template.
  std::fprintf(stderr,"CPU_TEMPLATE_SELECTIONS\n");
  for(unsigned mode=0;mode<9;++mode) {
    LLVMContext c;Module m("CPU template selection order",c);
    m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> b(c);DIBuilder debug(m,true);
    auto *file=debug.createFile("cpu-selection.c","/");
    auto *unit=debug.createCompileUnit(dwarf::DW_LANG_C11,file,"host control",false,"",0);
    auto *array=ArrayType::get(b.getInt8Ty(),64);
    auto *g=new GlobalVariable(m,array,false,GlobalValue::ExternalLinkage,nullptr,"member");
    g->setSection(".ksyms");
    auto *description=debug.createBasicType("member",512,dwarf::DW_ATE_unsigned);
    g->addDebugInfo(debug.createGlobalVariableExpression(unit,"member","member",file,1,
        description,false,false,debug.createExpression()));debug.finalize();
    if(mode!=7)g->setMetadata("ebpfos.percpu.symbol",MDNode::get(c,{
        ConstantAsMetadata::get(b.getInt32(1)),ConstantAsMetadata::get(b.getInt32(2))}));
    if(mode!=8)g->setMetadata("ebpfos.percpu.area",MDNode::get(c,{
        ConstantAsMetadata::get(b.getInt32(1)),ConstantAsMetadata::get(b.getInt32(2)),
        ConstantAsMetadata::get(b.getInt32(mode==2?0:256)),ConstantAsMetadata::get(b.getInt32(4096))}));
    auto *f=Function::Create(FunctionType::get(b.getPtrTy(),{b.getInt64Ty()},false),
        GlobalValue::ExternalLinkage,"select",m);
    b.SetInsertPoint(BasicBlock::Create(c,"entry",f));
    Value *index=b.getInt64(mode==1?8:mode==3?64:mode==4?-1:0);
    if(mode==5)index=f->getArg(0);
    auto *address=b.CreateGEP(b.getInt8Ty(),g,index);
    auto *helper=ConstantExpr::getIntToPtr(b.getInt64(mode==6?153:154),b.getPtrTy());
    SmallVector<Type *,2> parameters{b.getPtrTy()};SmallVector<Value *,2> args{address};
    if(mode==6){parameters.push_back(b.getInt32Ty());args.push_back(b.getInt32(0));}
    auto *call=b.CreateCall(FunctionType::get(b.getPtrTy(),parameters,false),helper,args);
    auto *ret=b.CreateRet(call);
    x86_effects::exposeCpuTemplateAddresses(m);
    auto *root=m.getGlobalVariable("__percpu_area",true);
    bool reordered=mode<3;
    expect((root && call->getArgOperand(0)==root)==reordered);
    if(reordered) {
      int64_t displacement=0;
      auto *base=GetPointerBaseWithConstantOffset(ret->getReturnValue(),displacement,m.getDataLayout());
      expect(base==call && displacement==(mode==2?0:mode==1?264:256));
      expect(call->getNextNode()==ret || call->getNextNode()==ret->getReturnValue());
      expect(root->isDeclaration() && root->getSection()==".ksyms");
    } else expect(ret->getReturnValue()==call);
    expect(!verifyModule(m,&errs()));
  }
  // Importing original per-CPU storage must not leave aliases pointing at
  // a declaration. Preserve exact address identity; leave replaceable aliases.
  std::fprintf(stderr,"CPU_SOURCE_ALIASES\n");
  for (unsigned mode=0;mode<4;++mode) {
    LLVMContext c;Module m("CPU source alias",c);
    auto *word=Type::getInt64Ty(c);auto *array=ArrayType::get(word,2);
    auto *g=new GlobalVariable(m,array,false,GlobalValue::ExternalLinkage,
        ConstantAggregateZero::get(array),"source");
    g->setSection(".data..percpu");
    Constant *address=g;
    if(mode==2)address=ConstantExpr::getGetElementPtr(array,g,
        ArrayRef<Constant *>{ConstantInt::get(word,0),ConstantInt::get(word,1)});
    Type *valueType=mode==2?static_cast<Type *>(word):array;
    auto *alias=GlobalAlias::create(valueType,0,
        mode==1?GlobalValue::WeakAnyLinkage:GlobalValue::ExternalLinkage,
        "source_alias",address,&m);
    if(mode==3)alias=GlobalAlias::create(array,0,GlobalValue::ExternalLinkage,
        "source_alias_chain",alias,&m);
    auto *reference=new GlobalVariable(m,PointerType::get(c,0),false,
        GlobalValue::ExternalLinkage,alias,"reference");
    bool exposed=x86_effects::exposeCpuSymbol(*g);
    if(mode==1) {
      expect(!exposed && g->hasInitializer() && !m.alias_empty());
      expect(reference->getInitializer()==alias && !g->getMetadata("ebpfos.percpu.initializer"));
      expect(!verifyModule(m,&errs()));continue;
    }
    expect(exposed && m.alias_empty());
    expect(reference->getInitializer()==address);
    auto *same=ConstantExpr::getICmp(CmpInst::ICMP_EQ,reference->getInitializer(),address);
    expect(isa<ConstantInt>(same) && cast<ConstantInt>(same)->isOne());
    expect(!g->hasInitializer() && g->getMetadata("ebpfos.percpu.initializer"));
    expect(!verifyModule(m,&errs()));
    expect(x86_effects::exposeCpuSymbol(*g) && !verifyModule(m,&errs()));
  }
  // Link coordinates are integers, including zero and equal nonzero
  // values for distinct source spellings. Optimizers must retain both cases.
  for (uint64_t bound : {uint64_t(0),uint64_t(16)}) {
    std::fprintf(stderr,"CPU_COORDINATES bound=%llu\n",(unsigned long long)bound);
    LLVMContext c;Module m("symbolic CPU coordinates",c);
    m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> b(c);
    SmallVector<Constant *,2> offsets;
    SmallVector<GlobalVariable *,2> markers;
    for (StringRef name:{"first","alias"}) {
      auto *source=new GlobalVariable(m,b.getInt8Ty(),false,
          GlobalValue::ExternalLinkage,nullptr,name);
      source->setMetadata("ebpfos.percpu.area",MDNode::get(c,{
          MDString::get(c,"__percpu_area"),MDString::get(c,"__percpu_layout"),
          MDString::get(c,name),MDString::get(c,"__percpu_layout")}));
      auto *offset=x86_effects::cpuAreaDisplacement(*source);
      offsets.push_back(offset);
      markers.push_back(cast<GlobalVariable>(cast<ConstantExpr>(offset)->getOperand(0)));
    }
    auto *zero=Function::Create(FunctionType::get(b.getInt1Ty(),{b.getPtrTy()},false),
        GlobalValue::ExternalLinkage,"zero_coordinate",m);
    b.SetInsertPoint(BasicBlock::Create(c,"entry",zero));
    b.CreateRet(b.CreateICmpEQ(b.CreateGEP(b.getInt8Ty(),zero->getArg(0),offsets[0]),zero->getArg(0)));
    auto *equal=Function::Create(FunctionType::get(b.getInt1Ty(),false),
        GlobalValue::ExternalLinkage,"equal_coordinates",m);
    b.SetInsertPoint(BasicBlock::Create(c,"entry",equal));
    b.CreateRet(b.CreateICmpEQ(offsets[0],offsets[1]));
    // Lowering and image codegen have independent optimizer instances.
    auto optimize=[&]() {
      PassBuilder passes;
      LoopAnalysisManager loops;FunctionAnalysisManager functions;
      CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
      passes.registerLoopAnalyses(loops);passes.registerFunctionAnalyses(functions);
      passes.registerCGSCCAnalyses(calls);passes.registerModuleAnalyses(modules);
      passes.crossRegisterProxies(loops,functions,calls,modules);
      auto pipeline=passes.buildPerModuleDefaultPipeline(OptimizationLevel::O2);
      pipeline.run(m,modules);
    };
    optimize();
    auto result=[](Function *function) {
      return cast<ReturnInst>(function->back().getTerminator())->getReturnValue();
    };
    expect(!isa<ConstantInt>(result(zero)));
    expect(!isa<ConstantInt>(result(equal)));
    for (auto *marker:markers) {
      marker->replaceAllUsesWith(ConstantExpr::getIntToPtr(b.getInt64(bound),marker->getType()));
      marker->eraseFromParent();
    }
    optimize();
    expect(cast<ConstantInt>(result(zero))->getZExtValue()==(bound==0));
    expect(cast<ConstantInt>(result(equal))->isOne());
    expect(!verifyModule(m,&errs()));
  }
  // A dynamic pointer and an indexed member share the same CPU selection.
  // A read of a different field must remain a scalar operation.
  for (bool matching:{false,true}) {
    LLVMContext c;Module m("indexed CPU coordinates",c);
    m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> b(c);
    auto *root=new GlobalVariable(m,ArrayType::get(b.getInt8Ty(),128),false,
        GlobalValue::ExternalLinkage,nullptr,"area");
    auto *f=Function::Create(FunctionType::get(b.getPtrTy(),{b.getInt64Ty()},false),
        GlobalValue::ExternalLinkage,"indexed",m);
    b.SetInsertPoint(BasicBlock::Create(c,"entry",f));
    auto *read=cast<CallInst>(koperation_data::emitKoperation(b,7,(uint64_t(7)<<24)|8,
        {root},64,true,0,false,false,false,true));
    auto *base=b.CreateGEP(b.getInt8Ty(),root,b.getInt64(32));
    auto *field=b.CreateGEP(b.getInt64Ty(),base,f->getArg(0));
    auto *bits=b.CreatePtrToInt(field,b.getInt64Ty());
    auto *address=b.CreateIntToPtr(b.CreateAdd(bits,read),b.getPtrTy());
    auto *store=b.CreateStore(read,address);
    auto *fixed=b.CreatePtrToInt(base,b.getInt64Ty());
    auto *second=b.CreateGEP(b.getInt8Ty(),root,b.getInt64(48));
    auto *condition=b.CreateICmpEQ(f->getArg(0),b.getInt64(0));
    auto *choice=b.CreateSelect(condition,fixed,b.CreatePtrToInt(second,b.getInt64Ty()));
    auto write=[&](Value *offset) {
      auto *dest=b.CreateIntToPtr(b.CreateAdd(read,offset),b.getPtrTy());
      return b.CreateStore(b.getInt64(1),dest);
    };
    auto *direct=write(fixed);
    auto *either=write(choice);
    auto *mixed=write(b.CreateSelect(condition,fixed,f->getArg(0)));
    b.CreateRet(address);
    expect(ebpfos::component_link::selectIndexedCpuObjects(*read,*root,7,matching?8:16)==matching);
    if (matching) {
      auto *load=cast<LoadInst>(store->getValueOperand());
      auto *index=cast<GetElementPtrInst>(store->getPointerOperand());
      int64_t slot,offset;
      auto *cpu=GetPointerBaseWithConstantOffset(load->getPointerOperand(),slot,m.getDataLayout());
      expect(isa<CallInst>(cpu) && load->isVolatile() && slot==8);
      expect(index->getOperand(1)==f->getArg(0) &&
             GetPointerBaseWithConstantOffset(index->getPointerOperand(),offset,m.getDataLayout())==cpu &&
             offset==32);
      expect(GetPointerBaseWithConstantOffset(direct->getPointerOperand(),offset,m.getDataLayout())==cpu &&
             offset==32);
      auto *selected=cast<GetElementPtrInst>(either->getPointerOperand());
      auto *delta=cast<SelectInst>(selected->getOperand(1));
      expect(selected->getPointerOperand()==cpu && delta->getCondition()==condition &&
             delta->getTrueValue()==b.getInt64(32) && delta->getFalseValue()==b.getInt64(48));
      expect(isa<IntToPtrInst>(mixed->getPointerOperand()));
    } else expect(store->getValueOperand()==read && store->getPointerOperand()==address);
    expect(!verifyModule(m,&errs()));
  }
  // Stock optimization merges branch-local reads and drops their unknown
  // metadata. The surviving call must still name the original CPU source.
  for(bool distinct:{false,true}) {
    LLVMContext c;Module m("merged CPU source coordinate",c);
    m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> b(c);
    auto *source=new GlobalVariable(m,b.getInt64Ty(),false,
        GlobalValue::ExternalLinkage,nullptr,"member");
    source->setMetadata("ebpfos.percpu.area",MDNode::get(c,{
        MDString::get(c,"__percpu_area"),MDString::get(c,"__percpu_layout"),
        MDString::get(c,"member"),MDString::get(c,"__percpu_layout")}));
    auto *peer=cast<GlobalVariable>(source->getParent()->getOrInsertGlobal("peer",b.getInt64Ty()));
    peer->setMetadata("ebpfos.percpu.area",source->getMetadata("ebpfos.percpu.area"));
    auto *f=Function::Create(FunctionType::get(b.getInt64Ty(),{b.getInt1Ty()},false),
        GlobalValue::ExternalLinkage,"read_choice",m);
    auto *entry=BasicBlock::Create(c,"entry",f),*left=BasicBlock::Create(c,"left",f),
         *right=BasicBlock::Create(c,"right",f);
    b.SetInsertPoint(entry);b.CreateCondBr(f->getArg(0),left,right);
    for(auto *block:{left,right}) {
      b.SetInsertPoint(block);
      auto *value=koperation_data::emitKoperation(b,7,uint64_t(7)<<24,{source},64,true);
      auto *call=ebpfos::koperationOperation(value);
      x86_effects::retainCpuEffectSource(*call,distinct && block==right ? *peer:*source,8);b.CreateRet(value);
    }
    PassBuilder passes;LoopAnalysisManager loops;FunctionAnalysisManager functions;
    CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
    passes.registerLoopAnalyses(loops);passes.registerFunctionAnalyses(functions);
    passes.registerCGSCCAnalyses(calls);passes.registerModuleAnalyses(modules);
    passes.crossRegisterProxies(loops,functions,calls,modules);
    auto pipeline=passes.buildPerModuleDefaultPipeline(OptimizationLevel::O2);
    pipeline.run(m,modules);
    unsigned reads=0;
    for(auto &i:instructions(*f))if(auto *call=dyn_cast<CallInst>(&i)) {
      if(!ebpfos::koperationFunction(*call))continue;
      ++reads;
      if(!distinct)expect(!call->getMetadata("ebpfos.koperation.percpu-source"));
      auto *coordinate=x86_effects::cpuEffectSource(*call);expect(coordinate);
      auto name=cast<MDString>(coordinate->getOperand(0))->getString();
      expect(name=="member" || (distinct && name=="peer"));
      expect(mdconst::extract<ConstantInt>(coordinate->getOperand(1))->equalsInt(8));
    }
    expect(reads==(distinct?2U:1U));expect(!verifyModule(m,&errs()));
  }
  // Source read-only assembly does not invalidate an unrelated loaded value;
  // a source memory clobber still acts as the original compiler barrier.
  for(unsigned mode=0;mode<3;++mode) {
    bool barrier=mode==1;
    LLVMContext c;Module m("CPU source read effects",c);
    m.setDataLayout("e-p:64:64-i64:64-n8:16:32:64-S128");
    IRBuilder<> b(c);
    auto *source=new GlobalVariable(m,b.getInt64Ty(),false,
        GlobalValue::ExternalLinkage,nullptr,"counter");
    source->setSection(".ksyms");
    source->setMetadata("ebpfos.percpu.symbol",MDNode::get(c,{
        ConstantAsMetadata::get(b.getInt32(1)),ConstantAsMetadata::get(b.getInt32(2))}));
    m.getOrInsertNamedMetadata("ebpfos.koperation.bindings")->addOperand(MDNode::get(c,{
        MDString::get(c,"percpu_read64"),ConstantAsMetadata::get(b.getInt32(7))}));
    auto *f=Function::Create(FunctionType::get(b.getInt64Ty(),{b.getPtrTy()},false),
        GlobalValue::ExternalLinkage,"read_effect",m);
    b.SetInsertPoint(BasicBlock::Create(c,"entry",f));
    auto *first=b.CreateLoad(b.getInt64Ty(),f->getArg(0));
    auto *read=x86_effects::cpuNativeRead(b,source,64,barrier);expect(read);
    auto *last=b.CreateLoad(b.getInt64Ty(),f->getArg(0));
    b.CreateRet(b.CreateAdd(mode==2 ? b.getInt64(0):read,b.CreateAdd(first,last)));
    PassBuilder passes;LoopAnalysisManager loops;FunctionAnalysisManager functions;
    CGSCCAnalysisManager calls;ModuleAnalysisManager modules;
    passes.registerLoopAnalyses(loops);passes.registerFunctionAnalyses(functions);
    passes.registerCGSCCAnalyses(calls);passes.registerModuleAnalyses(modules);
    passes.crossRegisterProxies(loops,functions,calls,modules);
    auto pipeline=passes.buildPerModuleDefaultPipeline(OptimizationLevel::O2);
    pipeline.run(m,modules);
    unsigned loads=0,reads=0;
    for(auto &i:instructions(*f)) {
      loads+=isa<LoadInst>(i);
      if(auto *call=dyn_cast<CallInst>(&i))if(ebpfos::koperationFunction(*call)) {
        ++reads;expect(call->onlyReadsMemory()==!barrier);
      }
    }
    expect(reads==1);expect(loads==(barrier?2U:1U));expect(!verifyModule(m,&errs()));
  }
  // The existing image-link encoding path keeps high immediate/ID/flag bits.
  for (unsigned bits:{20U,24U}) {
    uint64_t mask=(uint64_t(1)<<bits)-1,data=(uint64_t(7)<<bits)|8;
    bool overflow=false;
    auto error=[&](const char *){overflow=true;};
    expect(ebpfos::component_link::bindCpuPayload(data,bits,mask,error)==
        ((uint64_t(7)<<bits)|mask));
    expect(!overflow);
    ebpfos::component_link::bindCpuPayload(data,bits,mask+1,error);
    expect(overflow);
  }
  DataLayout layout("e-p:64:64-i64:64-n8:16:32:64-S128");
  auto *record = StructType::get(context, {Type::getInt64Ty(context), PointerType::get(context, 0)});
  expect(!x86_effects::pointerBytes(record, 0, 8, layout));
  expect(x86_effects::pointerBytes(record, 8, 8, layout));
  expect(x86_effects::pointerBytes(ArrayType::get(record, 2), 16, 16, layout));
  expect(!x86_effects::pointerBytes(ArrayType::get(record, 2), 16, 8, layout));
  std::printf("CPU_EFFECT_CHECKS %u\n", checks);
}
