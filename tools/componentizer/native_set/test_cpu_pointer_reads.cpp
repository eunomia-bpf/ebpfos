// SPDX-License-Identifier: GPL-2.0-only
#include "cpu_pointer_reads.h"
#include "llvm/Transforms/Utils/Cloning.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
using namespace llvm;
int main(int argc,char **argv) {
 if(argc!=3)return 2;
 LLVMContext context;SMDiagnostic error;auto original=parseIRFile(argv[1],error,context);assert(original);
 ebpfos::ImageTypes types(argv[2],original->getDataLayout());assert(types.image.data);
 unsigned count=0;
 auto check=[&](const char *name,auto mutate,bool accept) {
  auto m=CloneModule(*original);auto *getter=m->getFunction("get_current");assert(getter);
  mutate(*m,*getter);x86_effects::bindCpuSymbols(*m,argv[2]);
  assert(bool(ebpfos::native_set::nativeCpuPointerRead(*getter,types))==accept);
  ++count;outs()<<name<<",1\n";
 };
 check("whole native body",[](Module&,Function&){},true);
 check("getter spelling irrelevant",[](Module&,Function&f){f.setName("renamed_getter");},true);
 check("extra effect refuses",[](Module&,Function&f){IRBuilder<> b(f.front().getTerminator());b.CreateStore(b.getInt64(1),f.getParent()->getNamedGlobal("current_task"));},false);
 check("unmatched symbol refuses",[](Module&m,Function&){m.getNamedGlobal("current_task")->setName("unknown_slot");},false);
 check("missing getter type refuses",[](Module&,Function&f){f.setSubprogram(nullptr);},false);
 check("constant slot refuses",[](Module&m,Function&){m.getNamedGlobal("current_task")->setConstant(true);},false);
 check("other section refuses",[](Module&m,Function&){m.getNamedGlobal("current_task")->setSection(".data");},false);
 check("weak definition refuses",[](Module&,Function&f){f.setLinkage(GlobalValue::WeakAnyLinkage);},false);
 check("extra branch refuses",[](Module&,Function&f){auto *tail=f.front().splitBasicBlock(f.front().getTerminator(),"tail");(void)tail;},false);
 check("metadata revalidated",[](Module&m,Function&){auto *g=m.getNamedGlobal("current_task");g->setName("unknown_slot");g->setMetadata("ebpfos.percpu.pointer-producer",MDNode::get(m.getContext(),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(m.getContext()),1))));},false);
 // Exercise the actual call substitution and module/debug validity, not only
 // the body recognizer. Retained native IR and source attributes stay intact.
 auto m=CloneModule(*original);auto *getter=m->getFunction("get_current");
 auto *caller=Function::Create(getter->getFunctionType(),GlobalValue::ExternalLinkage,"caller",*m);
 IRBuilder<> b(BasicBlock::Create(context,"entry",caller));auto *call=b.CreateCall(getter);call->setCallingConv(getter->getCallingConv());b.CreateRet(call);
 ebpfos::native_set::List list;list.sources["get_current"]="get_current";
 unsigned changed=ebpfos::native_set::importNativeCpuPointerReads(*m,list,types,argv[2]);assert(changed==1);
 assert(!verifyModule(*m,&errs()));
 bool sourceRead=false;
 for(Instruction&i:instructions(caller))if(auto*c=dyn_cast<CallInst>(&i))sourceRead |= isa<ConstantExpr>(c->getCalledOperand());
 assert(sourceRead);outs()<<"call substitution and valid debug,1\n";assert(count==10);
 auto missing=CloneModule(*original);getter=missing->getFunction("get_current");
 getter->setSubprogram(nullptr);getter->setMetadata("ebpfos.source.value-abi",nullptr);
 caller=Function::Create(getter->getFunctionType(),GlobalValue::ExternalLinkage,"caller",*missing);
 IRBuilder<> missingBuilder(BasicBlock::Create(context,"entry",caller));
 auto *missingCall=missingBuilder.CreateCall(getter);missingCall->setCallingConv(getter->getCallingConv());
 missingBuilder.CreateRet(missingCall);
 assert(!ebpfos::native_set::importNativeCpuPointerReads(*missing,list,types,argv[2]));
 outs()<<"missing caller prototype refuses,1\n";
 return 0;
}
