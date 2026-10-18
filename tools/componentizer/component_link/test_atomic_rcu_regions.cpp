// SPDX-License-Identifier: GPL-2.0-only
#include "atomic_rcu_regions.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <fstream>
using namespace llvm;
int main(int argc,char **argv) {
 assert(argc==2);std::string directory=argv[1];unsigned controls=0;
 for(StringRef mode:{"straight","tail","fork","loop","failure","two-starts",
     "unmatched","wrong-lock","nested","merge","unreachable","try-lock","mutex",
     "unknown-context","missing-stock","wrong-stock","wrong-witness","existing","scalar-only","unused-pointer","outside-store","pointer-bits","effects",
     "retained","retained-failure","retained-wrong-witness","retained-wrong-lock"}) {
  btf *image=btf__new_empty();assert(image);unsigned integer=btf__add_int(image,"int",4,BTF_INT_SIGNED);
  unsigned record=btf__add_struct(image,mode=="mutex" ? "mutex":"raw_spinlock",4);
  assert(!btf__add_field(image,"value",integer,0,0));unsigned ptr=btf__add_ptr(image,record);
  auto native=[&](const char *name,const char *tag)->std::pair<unsigned,unsigned> {
   unsigned p=btf__add_func_proto(image,0);assert(!btf__add_func_param(image,"lock",ptr));
   unsigned id=btf__add_func(image,name,BTF_FUNC_EXTERN,p);assert(id);
   if(tag)assert(btf__add_decl_tag(image,tag,id,-1)>0);return {id,p};
  };
  auto a=native("acquire",mode=="try-lock" ? "context_try_acquire:1:lock":"context_acquire:lock");
  auto z=native("release","context_release:lock"),unknown=native("unknown","context_acquire:unresolved(lock)");
  if(mode!="missing-stock")for(const char *name:{"bpf_rcu_read_lock","bpf_rcu_read_unlock"}) {
   unsigned p=btf__add_func_proto(image,0);
   if(mode=="wrong-stock")assert(!btf__add_func_param(image,"bad",integer));
   assert(btf__add_func(image,name,BTF_FUNC_EXTERN,p)>0);
  }
  unsigned size=0;auto *data=btf__raw_data(image,&size);std::string path=directory+"/"+mode.str()+".btf";
  {std::ofstream out(path,std::ios::binary);out.write(static_cast<const char *>(data),size);}
  std::string acquire="call void @acquire(ptr %p), !ebpfos.native.entry !0\n";
  std::string release="call void @release(ptr %p), !ebpfos.native.entry !1\n";
  if(mode=="tail") {acquire="tail "+acquire;release="tail "+release;}
  std::string memory="%item = load ptr,ptr %q\nstore ptr %p,ptr %item\n";
  std::string body=acquire+memory+release+"ret void\n";
  if(mode=="fork")body=acquire+memory+"br i1 %cond,label %left,label %right\nleft:\n"+release+"br label %done\nright:\n"+release+"br label %done\ndone:\nret void\n";
  if(mode=="loop")body=acquire+"br label %again\nagain:\n%item = load ptr,ptr %q\nstore ptr %p,ptr %item\nbr i1 %cond,label %again,label %done\ndone:\n"+release+"ret void\n";
  if(mode=="failure")body=acquire+"br i1 %cond,label %bad,label %done\nbad:\ncall void @fail()\nunreachable\ndone:\n"+memory+release+"ret void\n";
  if(mode=="two-starts")body="br i1 %cond,label %left,label %right\nleft:\n"+acquire+"br label %done\nright:\n"+acquire+"br label %done\ndone:\n"+memory+release+"ret void\n";
  if(mode=="unmatched")body=acquire+"ret void\n";
  if(mode=="wrong-lock")body=acquire+"call void @release(ptr %q), !ebpfos.native.entry !1\nret void\n";
  if(mode=="nested")body=acquire+acquire+release+release+"ret void\n";
  if(mode=="merge")body="br i1 %cond,label %left,label %done\nleft:\n"+acquire+"br label %done\ndone:\n"+release+"ret void\n";
  if(mode=="unreachable")body=acquire+"unreachable\n";
  if(mode=="unknown-context")body=acquire+"call void @unknown(ptr %p), !ebpfos.native.entry !2\n"+release+"ret void\n";
  if(mode=="scalar-only")body=acquire+"store i32 1,ptr %q\n"+release+"ret void\n";
  if(mode=="unused-pointer")body=acquire+"%item=load ptr,ptr %q\n"+release+"ret void\n";
  if(mode=="outside-store")body=acquire+"%item=load ptr,ptr %q\n"+release+"store ptr %p,ptr %item\nret void\n";
  if(mode=="pointer-bits")body=acquire+memory+"%bits=ptrtoint ptr %item to i64\n"+release+"ret void\n";
  if(mode=="existing")body=acquire+"call void @bpf_rcu_read_lock()\ncall void @bpf_rcu_read_unlock()\n"+release+"ret void\n";
  bool retained=mode.starts_with("retained");
  if(retained)body=acquire+"call void @bpf_rcu_read_lock()\nbr i1 %cond,label %bad,label %done\nbad:\ncall void @fail()\nunreachable\ndone:\n"+memory+"call void @bpf_rcu_read_unlock()\n"+release+"ret void\n";
  if(mode=="retained")body=acquire+"call void @bpf_rcu_read_lock()\n"+memory+"call void @bpf_rcu_read_unlock()\n"+release+"ret void\n";
  if(mode=="retained-wrong-lock") {
   auto at=body.find("call void @release(ptr %p)");assert(at!=std::string::npos);
   body.replace(at,std::string("call void @release(ptr %p)").size(),"call void @release(ptr %q)");
  }
  auto metadata=[](unsigned n,const char *name,std::pair<unsigned,unsigned> ids) {
   return "!"+std::to_string(n)+"=!{!\""+name+"\",!\""+name+"\",i32 "+std::to_string(ids.first)+",i32 "+std::to_string(ids.second)+"}\n";
  };
  std::string text="target datalayout=\"e-p:64:64-i64:64-n8:16:32:64\"\n"
   "declare !ebpfos.native.entry !0 void @acquire(ptr) section \".ksyms\"\n"
   "declare !ebpfos.native.entry !1 void @release(ptr) section \".ksyms\"\n"
   "declare !ebpfos.native.entry !2 void @unknown(ptr) section \".ksyms\"\n"
   "declare void @fail() noreturn\n";
  if(mode=="existing" || retained)text+="declare void @bpf_rcu_read_lock() section \".ksyms\"\ndeclare void @bpf_rcu_read_unlock() section \".ksyms\"\n";
  if(mode=="wrong-witness" || mode=="retained-wrong-witness")++a.second;
  text+="define void @root(ptr %p,ptr %q,i1 %cond)"+std::string(mode=="effects" ? " nosync memory(argmem: readwrite)":"")+"{\n"+body+"}\n"+metadata(0,"acquire",a)+metadata(1,"release",z)+metadata(2,"unknown",unknown);
  LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(text,error,context);assert(module);
  if(retained) {
   module->getFunction("root")->addFnAttr("ebpfos.atomic.rcu.regions");
   module->getFunction("root")->setMemoryEffects(MemoryEffects::unknown());
  }
  std::string original;raw_string_ostream before(original);module->print(before,nullptr);
  unsigned changed=component_link::retainAtomicRcuRegions(*module,path.c_str());
  bool wanted=mode=="straight" || mode=="tail" || mode=="fork" || mode=="loop" || mode=="failure" || mode=="two-starts" || mode=="effects" || mode=="retained" || mode=="retained-failure";
  assert(changed==(wanted ? (mode=="two-starts" ? 2u:1u):0u));assert(!verifyModule(*module,&errs()));
  if(wanted) {
   if(mode=="effects")assert(!module->getFunction("root")->hasFnAttribute(Attribute::NoSync));
   unsigned locks=0,unlocks=0;
   for(Instruction &i:instructions(*module->getFunction("root")))if(auto *call=dyn_cast<CallInst>(&i))
    if(auto *f=call->getCalledFunction()) {locks+=f->getName()=="bpf_rcu_read_lock";unlocks+=f->getName()=="bpf_rcu_read_unlock";}
   assert(locks==changed);assert(unlocks==(mode=="fork" || mode=="failure" || mode=="retained-failure" ? 2u:1u));
   assert(component_link::retainAtomicRcuRegions(*module,path.c_str())==0);
  } else {
   std::string revised;raw_string_ostream after(revised);module->print(after,nullptr);
   if(original!=revised)errs()<<"unexpected change in "<<mode<<'\n'<<original<<"AFTER\n"<<revised;
   assert(original==revised);
  }
  outs()<<mode<<','<<wanted<<','<<changed<<'\n';++controls;btf__free(image);
 }
 assert(controls==27);
}
