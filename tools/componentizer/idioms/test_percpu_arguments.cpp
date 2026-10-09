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
  for(unsigned control=0;control<7;++control) {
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
    if(control>=4) {
      auto *record=new GlobalVariable(*module,reader->getType(),false,GlobalValue::InternalLinkage,
          reader,"addressability_record");
      record->setSection(".discard.addressable");
      if(control==5) {
        auto *observer=Function::Create(FunctionType::get(reader->getType(),false),
            GlobalValue::ExternalLinkage,"observe_record",*module);
        IRBuilder<> builder(BasicBlock::Create(context,"entry",observer));
        builder.CreateRet(builder.CreateLoad(reader->getType(),record));
      }
      if(control==6) {
        auto *entries=ArrayType::get(reader->getType(),2);
        auto *used=new GlobalVariable(*module,entries,false,GlobalValue::AppendingLinkage,
            ConstantArray::get(entries,{reader,record}),"llvm.compiler.used");
        used->setSection("llvm.metadata");
      }
    }
    std::string before;raw_string_ostream saved(before);module->print(saved,nullptr);saved.flush();
    x86_effects::analyzeCpuStorage(*module);
    std::string after;raw_string_ostream current(after);module->print(current,nullptr);current.flush();
    expect(before==after);
    expect(reader->getArg(0)->getType()->isIntegerTy());
    expect(writer->getArg(1)->getType()->isIntegerTy());
    expect(!writer->getAttributes().hasParamAttr(1,"ebpfos.percpu.source"));
    expect(!module->getGlobalVariable("__ebpfos_percpu_sched_core_priority"));
    expect(!verifyModule(*module,&errs()));
  }
  std::printf("CPU_ARGUMENT_CHECKS %u\n",checks);
}
