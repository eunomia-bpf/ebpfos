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
 auto check=[&](const char *name,auto mutate,bool accept,bool simplified=false) {
  auto m=CloneModule(*original);auto *getter=m->getFunction("get_current");assert(getter);
  mutate(*m,*getter);x86_effects::bindCpuSymbols(*m,argv[2]);
  assert(bool(ebpfos::native_set::nativeCpuPointerRead(*getter,types))==accept);
  auto source=CloneModule(*original);getter=source->getFunction("get_current");
  mutate(*source,*getter);
  // Extern assembly operands can lack a global debug declaration. The
  // complete Source getter still carries its actual return layout.
  auto *slot=source->getNamedGlobal("current_task");
  if(!slot)slot=source->getNamedGlobal("unknown_slot");assert(slot);
  slot->eraseMetadata(LLVMContext::MD_dbg);
  x86_effects::bindCpuSymbols(*source,argv[2]);
  ebpfos::native_set::bindSourceCpuPointerReads(*source,argv[2]);
  bool sourceAccept=accept || simplified;
  assert(bool(slot->getMetadata("ebpfos.percpu.pointer-producer"))==sourceAccept);
  assert(!verifyModule(*source,&errs()));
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
 check("extra branch refuses",[](Module&,Function&f){auto *tail=f.front().splitBasicBlock(f.front().getTerminator(),"tail");(void)tail;},false,true);
 check("metadata revalidated",[](Module&m,Function&){auto *g=m.getNamedGlobal("current_task");g->setName("unknown_slot");g->setMetadata("ebpfos.percpu.pointer-producer",MDNode::get(m.getContext(),ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(m.getContext()),1))));},false);
 auto producers=types.image.find(BTF_KIND_FUNC,"bpf_ebpfos_kop_current_task");assert(producers.size()==1);
 auto &tags=types.image.storageDeclTags[producers.front()];
 for(auto tag:{std::make_tuple(false,-1,std::string("bpf_kop_payload_id:8")),
               std::make_tuple(false,0,std::string("bpf_kop_payload_id:0")),
               std::make_tuple(true,-1,std::string("bpf_kop_payload_id:0")),
               std::make_tuple(false,-1,std::string("ret:trusted"))}) {
  assert(tags.insert(tag).second);
  auto source=CloneModule(*original);x86_effects::bindCpuSymbols(*source,argv[2]);
  assert(!ebpfos::native_set::nativeCpuPointerRead(*source->getFunction("get_current"),types));
  tags.erase(tag);
 }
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
