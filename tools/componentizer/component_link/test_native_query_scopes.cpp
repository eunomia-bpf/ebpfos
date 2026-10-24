// SPDX-License-Identifier: GPL-2.0-only
#include "native_query_scopes.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <unistd.h>
#include <cstdio>
using namespace llvm;
int main() {
 auto *types=btf__new_empty();unsigned voidProto=btf__add_func_proto(types,0);
 assert(btf__add_func(types,"bpf_rcu_read_lock",BTF_FUNC_GLOBAL,voidProto)>0);
 assert(btf__add_func(types,"bpf_rcu_read_unlock",BTF_FUNC_GLOBAL,voidProto)>0);
 char file[]="/tmp/native-query-scopes-XXXXXX";int fd=mkstemp(file);assert(fd>=0);
 unsigned bytes=0;auto *data=btf__raw_data(types,&bytes);assert(write(fd,data,bytes)==bytes);close(fd);
 ebpfos::BTF image(file);assert(image.data);unlink(file);btf__free(types);
 unsigned checks=0;
 for(StringRef mode:{"read","branch","terminal","store","store-branch","store-terminal","pointer-store","atomic-store","volatile-store","store-unknown-call","store-pointer-escape","atomic","volatile","pointer-result","pointer-escape","unknown-call","blocking-call","unknown-asm","unknown-kop","source-rcu","pure","plain-scalar-read","plain-scalar-store","unmatched-exit","current-task","memset","memset-terminal","memset-volatile","memset-dynamic","memset-address-space","memset-external","memset-zero"}) {
  LLVMContext context;SMDiagnostic error;
  std::string result="i64",body="%record = load ptr,ptr %p\n%value = load i64,ptr %record\nret i64 %value\n";
  if(mode=="branch")body="%record = load ptr,ptr %p\n%value = load i64,ptr %record\nbr i1 %c,label %left,label %right\nleft:\nret i64 %value\nright:\nret i64 0\n";
  if(mode=="terminal")body="%record = load ptr,ptr %p\n%value = load i64,ptr %record\nbr i1 %c,label %left,label %right\nleft:\ncall void asm sideeffect \"ud2\",\"~{memory}\"() #0,!ebpfos.koperation.func !2\nunreachable\nright:\nret i64 %value\n";
  if(mode=="store")body="store i64 1,ptr %p\n"+body;
  if(mode=="store-branch")body="%record = load ptr,ptr %p\n%value = load i64,ptr %record\nbr i1 %c,label %left,label %right\nleft:\nstore i64 %value,ptr %p\nret i64 %value\nright:\nret i64 0\n";
  if(mode=="store-terminal")body="%record = load ptr,ptr %p\n%value = load i64,ptr %record\nstore i64 %value,ptr %p\nbr i1 %c,label %left,label %right\nleft:\ncall void asm sideeffect \"ud2\",\"~{memory}\"() #0,!ebpfos.koperation.func !2\nunreachable\nright:\nret i64 %value\n";
  if(mode=="pointer-store")body="%record = load ptr,ptr %p\nstore ptr %record,ptr %p\nret i64 0\n";
  if(mode=="atomic-store")body="store atomic i64 1,ptr %p release,align 8\n"+body;
  if(mode=="volatile-store")body="store volatile i64 1,ptr %p\n"+body;
  if(mode=="store-unknown-call")body="store i64 1,ptr %p\ncall void @unknown()\n"+body;
  if(mode=="store-pointer-escape")body="%record = load ptr,ptr %p\n%word = ptrtoint ptr %record to i64\nstore i64 %word,ptr %p\nret i64 0\n";
  if(mode=="atomic")body="%value = load atomic i64,ptr %p acquire,align 8\nret i64 %value\n";
  if(mode=="volatile")body="%value = load volatile i64,ptr %p\nret i64 %value\n";
  if(mode=="pointer-result") {result="ptr";body="%value = load ptr,ptr %p\nret ptr %value\n";}
  if(mode=="pointer-escape")body="%value = load ptr,ptr %p\n%word = ptrtoint ptr %value to i64\nret i64 %word\n";
  if(mode=="unknown-call")body="call void @unknown()\n"+body;
  if(mode=="blocking-call")body="call void @sleeping_readonly()\n"+body;
  if(mode=="unknown-asm")body="call void asm sideeffect \"unknown\",\"~{memory}\"()\n"+body;
  if(mode=="unknown-kop")body="call void asm sideeffect \"unknown\",\"~{memory}\"(),!ebpfos.koperation.func !3\n"+body;
  if(mode=="source-rcu")body="call void @bpf_rcu_read_lock()\n"+body;
  if(mode=="pure")body="ret i64 7\n";
  if(mode=="plain-scalar-read")body="%value = load i64,ptr %p\nret i64 %value\n";
  if(mode=="plain-scalar-store")body="store i64 1,ptr %p\nret i64 0\n";
  if(mode=="unmatched-exit")body="%value = load i64,ptr %p\nunreachable\n";
  if(mode=="current-task")body="%task = call ptr asm sideeffect \"current\",\"=r,~{memory}\"(),!ebpfos.koperation.func !1\n%value = load i64,ptr %task\nret i64 %value\n";
  if(mode=="memset" || mode=="memset-zero")body="call void @llvm.memset.p0.i64(ptr %p,i8 0,i64 "+std::string(mode=="memset"?"16":"0")+",i1 false)\n"+body;
  if(mode=="memset-volatile")body="call void @llvm.memset.p0.i64(ptr %p,i8 0,i64 16,i1 true)\n"+body;
  if(mode=="memset-dynamic")body="%length = zext i1 %c to i64\ncall void @llvm.memset.p0.i64(ptr %p,i8 0,i64 %length,i1 false)\n"+body;
  if(mode=="memset-address-space")body="%other = addrspacecast ptr %p to ptr addrspace(1)\ncall void @llvm.memset.p1.i64(ptr addrspace(1) %other,i8 0,i64 16,i1 false)\n"+body;
  if(mode=="memset-external")body="call void @memset_external(ptr %p,i8 0,i64 16)\n"+body;
  if(mode=="memset-terminal")body="%record = load ptr,ptr %p\ncall void @llvm.memset.p0.i64(ptr %p,i8 0,i64 16,i1 false)\nbr i1 %c,label %left,label %right\nleft:\ncall void asm sideeffect \"ud2\",\"~{memory}\"() #0,!ebpfos.koperation.func !2\nunreachable\nright:\nret i64 0\n";
  std::string text="declare void @llvm.memset.p0.i64(ptr,i8,i64,i1 immarg)\ndeclare void @llvm.memset.p1.i64(ptr addrspace(1),i8,i64,i1 immarg)\ndeclare void @memset_external(ptr,i8,i64)\ndeclare void @unknown()\ndeclare void @sleeping_readonly() memory(none) nosync\ndeclare void @bpf_rcu_read_lock() section \".ksyms\"\ndefine "+result+" @query(ptr %p,i1 %c) {\n"+body+"}\nattributes #0 = { noreturn }\n!ebpfos.koperation.bindings = !{!4,!5}\n!1 = !{i32 123}\n!2 = !{i32 456}\n!3 = !{i32 789}\n!4 = !{!\"current_task\",i32 123}\n!5 = !{!\"ud2_terminal\",i32 456}\n";
  auto module=parseAssemblyString(text,error,context);if(!module){error.print("test",errs());return 1;}
  auto *query=module->getFunction("query");unsigned original=query->getInstructionCount();
  Function *caller=nullptr;CallInst *edge=nullptr;
  if(mode=="read") {
   query->setMemoryEffects(MemoryEffects::readOnly());query->addFnAttr(Attribute::NoSync);
   caller=Function::Create(query->getFunctionType(),GlobalValue::ExternalLinkage,"caller",*module);
   caller->setMemoryEffects(MemoryEffects::readOnly());caller->addFnAttr(Attribute::NoSync);
   IRBuilder<> builder(BasicBlock::Create(context,"entry",caller));
   edge=builder.CreateCall(query,{caller->getArg(0),caller->getArg(1)});
   edge->setMemoryEffects(MemoryEffects::readOnly());edge->addFnAttr(Attribute::NoSync);
   builder.CreateRet(edge);
  }
  bool expected=mode=="read" || mode=="branch" || mode=="terminal" || mode=="current-task" || mode=="store" || mode=="store-branch" || mode=="store-terminal" || mode=="memset" || mode=="memset-zero" || mode=="memset-terminal";
  assert(component_link::protectNativeReadQuery(*query,image)==expected);
  if(expected) {
   assert(!component_link::protectNativeReadQuery(*query,image));
   unsigned locks=0,unlocks=0;
   for(Instruction &instruction:instructions(query))if(auto *call=dyn_cast<CallInst>(&instruction))if(auto *callee=call->getCalledFunction()) {
    locks+=callee->getName()=="bpf_rcu_read_lock";unlocks+=callee->getName()=="bpf_rcu_read_unlock";
   }
   assert(locks==1 && unlocks==(mode=="branch" || mode=="terminal" || mode=="store-branch" || mode=="store-terminal" || mode=="memset-terminal" ? 2:1));
   assert(query->getInstructionCount()==original+locks+unlocks);
   assert(!query->onlyReadsMemory() && !query->hasFnAttribute(Attribute::NoSync));
   if(caller)assert(!caller->onlyReadsMemory() && !caller->hasFnAttribute(Attribute::NoSync) &&
       !edge->onlyReadsMemory() && !edge->hasFnAttr(Attribute::NoSync));
  } else assert(query->getInstructionCount()==original);
  assert(!verifyModule(*module,&errs()));outs()<<mode<<','<<expected<<'\n';++checks;
 }
 assert(checks==32);
}
