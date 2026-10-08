// SPDX-License-Identifier: GPL-2.0-only
// Real canonical scheduler bodies linked with the test caller, supplied by argv.
#include "percpu_sources.h"
#include "llvm/IRReader/IRReader.h"
#include "llvm/Support/SourceMgr.h"
#include "llvm/IR/Verifier.h"
#include <cstdio>
using namespace llvm;
int main(int argc,char **argv) {
  if(argc!=2)return 2;
  unsigned checks=0;
  auto expect=[&](bool value){++checks;if(!value)std::abort();};
  for(unsigned control=0;control<4;++control) {
    LLVMContext context;SMDiagnostic error;auto module=parseIRFile(argv[1],error,context);
    if(!module)return 2;
    auto *reader=module->getFunction("arch_asym_cpu_priority");
    auto *writer=module->getFunction("sched_set_itmt_core_prio");
    expect(reader && writer && reader->getArg(0)->getType()->isIntegerTy());
    if(control==1)new GlobalVariable(*module,reader->getType(),false,GlobalValue::ExternalLinkage,reader,"escaped_function");
    if(control==2) {
      auto *ret=cast<ReturnInst>(reader->getEntryBlock().getTerminator());IRBuilder<> builder(ret);
      ret->setOperand(0,builder.CreateAdd(ret->getReturnValue(),reader->getArg(0)));
    }
    if(control==3)module->setModuleInlineAsm(".pushsection .discard.addressable\n.quad arch_asym_cpu_priority\n.popsection");
    x86_effects::analyzeCpuStorage(*module);
    reader=module->getFunction("arch_asym_cpu_priority");writer=module->getFunction("sched_set_itmt_core_prio");
    expect(reader->getArg(0)->getType()->isPointerTy()==(control==0));
    expect(writer->getArg(1)->getType()->isPointerTy());
    expect(writer->getAttributes().getParamAttr(1,"ebpfos.percpu.source").getValueAsString()=="sched_core_priority");
    expect(writer->getMemoryEffects().getModRef(IRMemLocation::ArgMem)==ModRefInfo::ModRef);
    for(auto *user:writer->users())if(auto *call=dyn_cast<CallInst>(user)) {
      expect(call->getArgOperand(1)->getType()->isPointerTy());
      expect(call->getMemoryEffects().getModRef(IRMemLocation::ArgMem)==ModRefInfo::ModRef);
    }
    auto signature=writer->getSubprogram()->getType()->getTypeArray();
    auto *pointer=cast<DIDerivedType>(signature[2]);
    expect(pointer->getTag()==dwarf::DW_TAG_pointer_type && pointer->getBaseType()->getSizeInBits()==32);
    expect(!verifyModule(*module,&errs()));
  }
  std::printf("CPU_ARGUMENT_CHECKS %u\n",checks);
}
