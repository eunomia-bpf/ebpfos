// SPDX-License-Identifier: GPL-2.0-only
#include "kernel_percpu_storage.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc==5 && StringRef(argv[1])=="--all") {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[2],diagnostic,context);assert(module);
    x86_effects::bindCpuSymbols(*module,argv[3]);ebpfos::BTF image(argv[3]);assert(image.data);
    SmallVector<GlobalVariable *,32> sources;
    for(auto &global:module->globals())if(auto *entry=module->getFunction(ebpfos::native_set::cpuInstanceName(global.getName()));
        entry && !entry->isDeclaration()) {
      // Model the compiler's declaration against every actually generated
      // image prototype, rather than executing a native-module body here.
      entry->deleteBody();entry->setSubprogram(nullptr);entry->setSection(".ksyms");sources.push_back(&global);
    }
    auto *owner=Function::Create(FunctionType::get(Type::getVoidTy(context),{Type::getInt32Ty(context)},false),
        GlobalValue::ExternalLinkage,"cpu_instance_class_control",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));unsigned count=0;
    for(auto *source:sources) {
      auto *call=ebpfos::native_set::originalCpuInstance(builder,*source,owner->getArg(0),image);
      assert(call && !call->hasRetAttr(Attribute::NonNull));++count;
    }
    builder.CreateRetVoid();assert(count==std::stoul(argv[4]));assert(!verifyModule(*module,&errs()));
    outs()<<"CPU_INSTANCE_CLASS matched="<<count<<" lost=0\n";return 0;
  }
  assert(argc==4);unsigned controls=0;
  for(StringRef mode:{"valid","repeat","missing-identity","wrong-identity","missing-description",
      "wrong-return","wrong-argument","contract","collision","bad-existing-type","non-native-existing"}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);assert(module);
    x86_effects::bindCpuSymbols(*module,argv[2]);
    auto *global=module->getGlobalVariable("object");assert(global);
    ebpfos::BTF image(argv[2]);assert(image.data);
    auto name=ebpfos::native_set::cpuInstanceName(global->getName());
    auto ids=image.find(BTF_KIND_FUNC,name);assert(ids.size()==1);
    unsigned function=ids[0];auto *record=const_cast<btf_type *>(image.type(image.type(function)->type));
    if(mode=="missing-identity")global->setMetadata("ebpfos.percpu.symbol",nullptr);
    if(mode=="wrong-identity")global->setMetadata("ebpfos.percpu.symbol",MDNode::get(context,{}));
    if(mode=="missing-description")global->eraseMetadata(LLVMContext::MD_dbg);
    if(mode=="wrong-return")record->type=btf_params(record)[0].type;
    if(mode=="wrong-argument")btf_params(record)[0].type=record->type;
    if(mode=="contract")image.storageDeclTags[function].insert({false,0,"unexpected"});
    auto *physical=FunctionType::get(PointerType::get(context,0),{Type::getInt32Ty(context)},false);
    if(mode=="collision")new GlobalVariable(*module,Type::getInt64Ty(context),false,GlobalValue::ExternalLinkage,nullptr,name);
    if(mode=="bad-existing-type")Function::Create(FunctionType::get(Type::getVoidTy(context),false),GlobalValue::ExternalLinkage,name,*module);
    if(mode=="non-native-existing")Function::Create(physical,GlobalValue::ExternalLinkage,name,*module);
    auto *owner=Function::Create(physical,GlobalValue::ExternalLinkage,"caller",*module);
    IRBuilder<> builder(BasicBlock::Create(context,"entry",owner));
    auto *selected=ebpfos::native_set::originalCpuInstance(builder,*global,owner->getArg(0),image);
    bool accepted=mode=="valid" || mode=="repeat";assert(bool(selected)==accepted);
    if(accepted) {
      assert(selected->getArgOperand(0)==owner->getArg(0));
      assert(selected->getCalledFunction()->getSection()==".ksyms");
      assert(selected->getMetadata("ebpfos.native.entry")==selected->getCalledFunction()->getMetadata("ebpfos.native.entry"));
      assert(!selected->hasRetAttr(Attribute::NonNull));
      if(mode=="repeat")assert(ebpfos::native_set::originalCpuInstance(builder,*global,owner->getArg(0),image));
    }
    builder.CreateRet(selected ? static_cast<Value *>(selected):ConstantPointerNull::get(builder.getPtrTy()));
    assert(!verifyModule(*module,&errs()));++controls;
  }
  assert(ebpfos::native_set::cpuInstanceName("a.b")!=ebpfos::native_set::cpuInstanceName("a_2eb"));
  ++controls;
  for(bool phase:{false,true}) {
    LLVMContext context;SMDiagnostic diagnostic;auto module=parseIRFile(argv[1],diagnostic,context);assert(module);
    x86_effects::bindCpuSymbols(*module,argv[2]);
    auto *global=module->getGlobalVariable("object"),*offsets=module->getGlobalVariable("__per_cpu_offset");assert(global && offsets);
    offsets->setInitializer(nullptr);offsets->setSection(".ksyms");
    auto n=[&](unsigned value){return ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),value));};
    global->setMetadata("ebpfos.percpu.area",MDNode::get(context,{n(1),n(2),n(128),n(1024)}));
    ebpfos::BTF image(argv[2]);SmallPtrSet<GlobalVariable *,4> bound;
    unsigned changed=ebpfos::native_set::selectKernelCpuInstances(*module,phase,image,bound);
    assert(changed==unsigned(phase));
    auto *entry=module->getFunction(ebpfos::native_set::cpuInstanceName("object"));
    assert(bool(entry)==phase);assert(!verifyModule(*module,&errs()));++controls;
  }
  outs()<<"CPU_INSTANCE_CALLS controls="<<controls<<" rejected=9 nullable=2 phase_controls=2\n";
}
