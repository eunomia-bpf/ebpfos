// SPDX-License-Identifier: GPL-2.0-only
#include "atomic_rcu_regions.h"
#include "native_readonly_bodies.h"
#include "../native_set/global_object_uses.h"
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include "llvm/Support/SourceMgr.h"
#include <cassert>
#include <fstream>
using namespace llvm;
// Use the same real kernel-macro fixture as source context derivation.
// No source lock body executes in this compiler diagnostic.
static void sourceContracts(char **argv) {
 LLVMContext context;SMDiagnostic error;
 auto module=parseIRFile(argv[2],error,context);assert(module);
 ebpfos::ImageTypes image(argv[1],module->getDataLayout());assert(image.image.data);
 for(const char *name:{"raw_enter","raw_leave","primitive_enter","primitive_exit","body_reader"}) {
  auto ids=image.image.find(BTF_KIND_FUNC,name);assert(ids.size()==1);
  assert(!image.hasFunctionArgumentContracts(ids[0]));
  if(StringRef(name).starts_with("raw_"))
   assert(!ebpfos::native_set::nativeParameterHasContracts(image,ids[0],image.image.type(ids[0])->type,0));
 }
 for(const char *name:{"requirement","assumption","exclusion"}) {
  auto ids=image.image.find(BTF_KIND_FUNC,name);assert(ids.size()==1);
  assert(image.hasFunctionArgumentContracts(ids[0]));
 }
 // Importing an actual read-only body does not certify a declared transfer.
 // Source body annotations remain subject to the existing conservative guard.
 bool readonlyArgument=false,nonnullArgument=false;
 auto *guard=module->getFunction("guard_reader");assert(guard && guard->getSubprogram());
 for(auto *node:guard->getSubprogram()->getRetainedNodes())
  if(auto *variable=dyn_cast<DILocalVariable>(node);variable && variable->getArg()==1)
   if(auto *annotations=dyn_cast_or_null<MDNode>(variable->getRawAnnotations()))
    for(auto &annotation:annotations->operands())
    if(auto *tag=dyn_cast_or_null<MDNode>(annotation.get());tag && tag->getNumOperands()==2)
     if(auto *value=dyn_cast<MDString>(tag->getOperand(1)))
     {
      readonlyArgument |= value->getString()=="arg:readonly";
      nonnullArgument |= value->getString()=="arg:nonnull";
     }
 assert(readonlyArgument && nonnullArgument);
 auto *body=module->getFunction("body_reader");assert(body);body->deleteBody();
 for(Function &function:*module)if(function.isDeclaration()) {
  auto ids=image.image.find(BTF_KIND_FUNC,function.getName());if(ids.size()!=1)continue;
  function.setSection(".ksyms");
  auto *record=MDNode::get(context,{MDString::get(context,function.getName()),MDString::get(context,function.getName()),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),ids[0])),
      ConstantAsMetadata::get(ConstantInt::get(Type::getInt32Ty(context),image.image.type(ids[0])->type))});
  function.setMetadata("ebpfos.native.entry",record);
  for(User *user:function.users())if(auto *call=dyn_cast<CallInst>(user))
   ebpfos::native_set::markNativeCall(*call,record);
 }
 assert(component_link::retainAtomicRcuRegions(*module,argv[1])==1);
 setenv("EBPFOS_TYPE_BTF",argv[1],1);
 setenv("EBPFOS_NATIVE_BODY_IR",argv[4],1);
 assert(component_link::inlineNativeReadonlyBodies(*module,false,&image)==0);
 setenv("EBPFOS_NATIVE_BODY_IR",argv[3],1);
 auto legacy=CloneModule(*module);
 assert(component_link::inlineNativeReadonlyBodies(*legacy)==1);
 assert(component_link::inlineNativeReadonlyBodies(*module,false,&image)==1);
 assert(!verifyModule(*legacy,&errs()));
 // The existing member forwarder preserves the full original tag and
 // formal name while classifying either sharing mode with the same decoder.
 auto *root=module->getFunction("pointer_region");assert(root && root->getSubprogram());
 DIBuilder debug(*module,true);auto *file=root->getSubprogram()->getFile();
 ebpfos::DebugTypes descriptions(image,debug,file);
 bool composed=false;
 for(Instruction &instruction:instructions(*root))if(auto *call=dyn_cast<CallInst>(&instruction))
  if(call->getCalledFunction() && call->getCalledFunction()->getName()=="raw_enter") {
   auto *forward=ebpfos::native_set::nativeMemberForwarder(*call,image,descriptions,debug,file,
       root->getSubprogram()->getUnit(),true);
   assert(forward && !forward->getSubprogram()->getAnnotations().empty());
   composed=true;
  }
 assert(composed);debug.finalize();
 assert(!verifyModule(*module,&errs()));
 outs()<<"SOURCE_CONTEXT_READERS_PASS\n";
}
// Anonymous source type facts must not suppress independent fixed-pointer
// roles, and malformed or parameter-scoped facts remain unsupported.
static void scalarTailContracts(const std::string &directory) {
 btf *types=btf__new_empty();assert(types);
 unsigned word=btf__add_int(types,"unsigned long",8,0),pointer=btf__add_ptr(types,word);
 unsigned proto=btf__add_func_proto(types,word);
 assert(!btf__add_func_param(types,"p",pointer));assert(!btf__add_func_param(types,"",0));
 unsigned plain=btf__add_func(types,"plain_tail",BTF_FUNC_GLOBAL,proto);
 unsigned readonly=btf__add_func(types,"readonly_tail",BTF_FUNC_GLOBAL,proto);
 unsigned malformed=btf__add_func(types,"malformed_tail",BTF_FUNC_GLOBAL,proto);
 unsigned parameter=btf__add_func(types,"parameter_tail",BTF_FUNC_GLOBAL,proto);
 for(unsigned id:{plain,readonly})assert(btf__add_decl_tag(types,"native:variadic_scalar_tail:u64",id,-1)>0);
 assert(btf__add_decl_tag(types,"arg:nonnull",readonly,0)>0);
 assert(btf__add_decl_tag(types,"native:variadic_scalar_tail:u16",malformed,-1)>0);
 assert(btf__add_decl_tag(types,"native:variadic_scalar_tail:u64",parameter,0)>0);
 unsigned size=0;const void *data=btf__raw_data(types,&size);
 std::string path=directory+"/scalar-tail-contracts.btf";
 {std::ofstream file(path,std::ios::binary);file.write(static_cast<const char *>(data),size);}
 DataLayout layout("e-p:64:64");ebpfos::ImageTypes image(path.c_str(),layout);
 assert(image.valid());assert(!image.hasFunctionArgumentContracts(plain));
 assert(image.hasFunctionArgumentContracts(readonly));
 assert(image.hasFunctionArgumentContracts(malformed));
 assert(image.hasFunctionArgumentContracts(parameter));btf__free(types);
}
int main(int argc,char **argv) {
 if(argc==5) {sourceContracts(argv);return 0;}

 assert(argc==2);std::string directory=argv[1];unsigned controls=0;
 scalarTailContracts(directory);
 for(StringRef mode:{"straight","shared","mixed-mode","shared-try","shared-unknown","shared-extra","tail","fork","loop","failure","two-starts",
     "unmatched","wrong-lock","nested","merge","unreachable","try-lock","mutex",
     "unknown-context","missing-stock","wrong-stock","wrong-witness","existing","scalar-only","unused-pointer","outside-store","pointer-bits","effects",
     "retained","retained-shared","retained-mixed","retained-failure","retained-wrong-witness","retained-wrong-lock"}) {
  btf *image=btf__new_empty();assert(image);unsigned integer=btf__add_int(image,"int",4,BTF_INT_SIGNED);
  unsigned record=btf__add_struct(image,mode=="mutex" ? "mutex":"raw_spinlock",4);
  assert(!btf__add_field(image,"value",integer,0,0));unsigned ptr=btf__add_ptr(image,record);
  auto native=[&](const char *name,const char *tag)->std::pair<unsigned,unsigned> {
   unsigned p=btf__add_func_proto(image,0);assert(!btf__add_func_param(image,"lock",ptr));
   unsigned id=btf__add_func(image,name,BTF_FUNC_EXTERN,p);assert(id);
   if(tag)assert(btf__add_decl_tag(image,tag,id,-1)>0);return {id,p};
  };
  bool shared=mode.starts_with("shared") || mode=="mixed-mode" || mode=="retained-shared" || mode=="retained-mixed";
  auto a=native("acquire",mode=="try-lock" ? "context_try_acquire:1:lock":
      mode=="shared-try" ? "context_try_acquire_shared:1:lock":
      shared ? "context_acquire_shared:lock":"context_acquire:lock");
  auto z=native("release",shared && mode!="mixed-mode" && mode!="retained-mixed" ? "context_release_shared:lock":"context_release:lock"),unknown=native("unknown","context_acquire:unresolved(lock)");
  if(mode=="shared-extra")assert(btf__add_decl_tag(image,"context_require_shared:other",a.first,-1)>0);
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
  if(mode=="unknown-context" || mode=="shared-unknown")body=acquire+"call void @unknown(ptr %p), !ebpfos.native.entry !2\n"+release+"ret void\n";
  if(mode=="scalar-only")body=acquire+"store i32 1,ptr %q\n"+release+"ret void\n";
  if(mode=="unused-pointer")body=acquire+"%item=load ptr,ptr %q\n"+release+"ret void\n";
  if(mode=="outside-store")body=acquire+"%item=load ptr,ptr %q\n"+release+"store ptr %p,ptr %item\nret void\n";
  if(mode=="pointer-bits")body=acquire+memory+"%bits=ptrtoint ptr %item to i64\n"+release+"ret void\n";
  if(mode=="existing")body=acquire+"call void @bpf_rcu_read_lock()\ncall void @bpf_rcu_read_unlock()\n"+release+"ret void\n";
  bool retained=mode.starts_with("retained");
  if(retained)body=acquire+"call void @bpf_rcu_read_lock()\nbr i1 %cond,label %bad,label %done\nbad:\ncall void @fail()\nunreachable\ndone:\n"+memory+"call void @bpf_rcu_read_unlock()\n"+release+"ret void\n";
  if(mode=="retained" || mode=="retained-shared" || mode=="retained-mixed")body=acquire+"call void @bpf_rcu_read_lock()\n"+memory+"call void @bpf_rcu_read_unlock()\n"+release+"ret void\n";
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
  bool wanted=mode=="straight" || mode=="shared" || mode=="tail" || mode=="fork" || mode=="loop" || mode=="failure" || mode=="two-starts" || mode=="effects" || mode=="retained" || mode=="retained-shared" || mode=="retained-failure";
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
 outs()<<"ATOMIC_RCU_REGIONS_PASS\n";
}
