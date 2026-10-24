// SPDX-License-Identifier: GPL-2.0-only
#include "native_query_scopes.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <unistd.h>
using namespace llvm;
int main() {
 auto *types=btf__new_empty();int proto=btf__add_func_proto(types,0);
 assert(btf__add_func(types,"bpf_rcu_read_lock",BTF_FUNC_GLOBAL,proto)>0);
 assert(btf__add_func(types,"bpf_rcu_read_unlock",BTF_FUNC_GLOBAL,proto)>0);
 char path[]="/tmp/native-reader-scopes-XXXXXX";int fd=mkstemp(path);assert(fd>=0);
 unsigned size;const void *data=btf__raw_data(types,&size);assert(write(fd,data,size)==size);close(fd);
 ebpfos::BTF image(path);assert(image.data);unlink(path);btf__free(types);
 for(StringRef mode:{"read","volatile","terminal","nested","shared","odr","weak","store","pointer-store","escape","blocking","indirect","recursive","pointer-result","musttail"}) {
  LLVMContext context;SMDiagnostic error;
  std::string leaf="%v = load i64,ptr %p\nret i64 %v\n",extra;
  if(mode=="volatile")leaf="%v = load volatile i64,ptr %p\nret i64 %v\n";
  if(mode=="terminal")leaf="%null = icmp eq ptr %p,null\nbr i1 %null,label %bad,label %good\nbad:\ncall void asm sideeffect \"ud2\",\"~{memory}\"() #1,!ebpfos.koperation.func !0\nunreachable\ngood:\n"+leaf;
  if(mode=="store")leaf="store i64 1,ptr %p\n"+leaf;
  if(mode=="pointer-store")leaf="store ptr %p,ptr %p\n"+leaf;
  if(mode=="escape")leaf="%v = ptrtoint ptr %p to i64\nret i64 %v\n";
  if(mode=="blocking")leaf="call void @unknown()\n"+leaf;
  if(mode=="indirect")leaf="%fn = load ptr,ptr %p\n%v = call i64 %fn(ptr %p)\nret i64 %v\n";
  if(mode=="recursive")leaf="%v = call i64 @leaf(ptr %p)\nret i64 %v\n";
  if(mode=="nested") {
   extra="define internal i64 @reader(ptr %p) {\n"+leaf+"}\n";
   leaf="%v = call i64 @reader(ptr %p)\nret i64 %v\n";
  }
  std::string body="%record = load ptr,ptr %p\n%value = call i64 @leaf(ptr %record)\nret i64 %value\n";
  if(mode=="pointer-result") {
   extra="define internal ptr @pointer(ptr %p) { ret ptr %p }\n";
   leaf="%record = call ptr @pointer(ptr %p)\n%v = load i64,ptr %record\nret i64 %v\n";
  }
  if(mode=="musttail")body="%record = load ptr,ptr %p\n%value = musttail call i64 @leaf(ptr %record)\nret i64 %value\n";
  auto module=parseAssemblyString("declare void @unknown()\ndefine "+std::string(mode=="odr"?"linkonce_odr dso_local":mode=="weak"?"weak":"internal")+" i64 @leaf(ptr %p) #0 {\n"+leaf+"}\n"+extra+"define i64 @query(ptr %p) {\n"+body+"}\nattributes #0 = { noinline }\nattributes #1 = { noreturn }\n!ebpfos.koperation.bindings = !{!1}\n!0 = !{i32 456}\n!1 = !{!\"ud2_terminal\",i32 456}\n",error,context);
  if(!module){error.print("reader-test",errs());return 1;}
  auto *query=module->getFunction("query"),*reader=module->getFunction("leaf");
  SmallVector<Instruction *,16> before;SmallVector<AttributeList,4> attributes;
  for(Instruction &i:instructions(reader)){before.push_back(&i);if(auto *c=dyn_cast<CallBase>(&i))attributes.push_back(c->getAttributes());}
  unsigned original=query->getInstructionCount();
  if(mode=="shared") {
   auto *peer=Function::Create(query->getFunctionType(),GlobalValue::ExternalLinkage,"peer",*module);
   IRBuilder<> b(BasicBlock::Create(context,"entry",peer));b.CreateRet(b.CreateCall(reader,{peer->getArg(0)}));
  }
  bool expected=mode=="read" || mode=="volatile" || mode=="terminal" || mode=="nested" || mode=="shared" || mode=="odr";
  assert(component_link::protectNativeReadQuery(*query,image)==expected);
  SmallVector<Instruction *,16> after;SmallVector<AttributeList,4> afterAttributes;
  for(Instruction &i:instructions(reader)){after.push_back(&i);if(auto *c=dyn_cast<CallBase>(&i))afterAttributes.push_back(c->getAttributes());}
  assert(before==after && attributes==afterAttributes);
  unsigned locks=0,unlocks=0,reads=0,ordinary=0;
  for(Instruction &i:instructions(*query)) {
   if(auto *load=dyn_cast<LoadInst>(&i))reads+=load->isVolatile();
   if(auto *call=dyn_cast<CallInst>(&i))if(auto *f=call->getCalledFunction()) {
    locks+=f->getName()=="bpf_rcu_read_lock";unlocks+=f->getName()=="bpf_rcu_read_unlock";
    ordinary+=!f->isIntrinsic() && f->getName()!="bpf_rcu_read_lock" && f->getName()!="bpf_rcu_read_unlock";
   }
   if(expected)if(auto *call=dyn_cast<CallInst>(&i);call && call->doesNotReturn()) {
    auto *cleanup=dyn_cast<CallInst>(i.getPrevNonDebugInstruction());assert(cleanup && cleanup->getCalledFunction()->getName()=="bpf_rcu_read_unlock");
   }
  }
  if(expected)assert(locks==1 && unlocks==(mode=="terminal"?2:1) && !ordinary && reads==(mode=="volatile"));
  else assert(!locks && !unlocks && query->getInstructionCount()==original);
  assert(!verifyModule(*module,&errs()));outs()<<mode<<','<<expected<<'\n';
 }
}
