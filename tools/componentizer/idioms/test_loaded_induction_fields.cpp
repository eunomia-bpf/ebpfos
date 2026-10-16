// SPDX-License-Identifier: GPL-2.0-only
#define main field_write_table_main
#include "field_write_table.cpp"
#undef main
#include "llvm/AsmParser/Parser.h"
#include "llvm/IR/Verifier.h"
#include <cassert>
#include <fstream>
int main(int argc,char **argv) {
  assert(argc==2);unsigned checks=0;
  for(StringRef mode:{"list","qualified","volatile","select","freeze","scalar-cell","void-cell",
      "union-cell","unknown","null-arm","arithmetic-cycle","unseeded","dynamic",
      "outside","negative","partial","pointer-bits","missing-prototype"}) {
    btf *data=btf__new_empty();assert(data);
    unsigned word=btf__add_int(data,"word",8,0),node=0,pointer=0,cell=0;
    unsigned forward=btf__add_fwd(data,"node",BTF_FWD_STRUCT);
    unsigned target=forward;
    if(mode=="qualified")target=btf__add_const(data,forward);
    pointer=btf__add_ptr(data,target);cell=mode=="void-cell" ? btf__add_ptr(data,0):mode=="scalar-cell" ? word:pointer;
    node=mode=="union-cell" ? btf__add_union(data,"node",16):btf__add_struct(data,"node",16);
    assert(!btf__add_field(data,"next",cell,0,0));
    assert(!btf__add_field(data,"prev",pointer,mode=="union-cell" ? 0:64,0));
    // Resolve the recursive pointer to the complete native record.
    const_cast<btf_type *>(btf__type_by_id(data,mode=="qualified" ? target: pointer))->type=node;
    unsigned head=btf__add_struct(data,"head",24);
    assert(!btf__add_field(data,"flags",word,0,0));assert(!btf__add_field(data,"list",node,64,0));
    unsigned hp=btf__add_ptr(data,head),proto=btf__add_func_proto(data,0);
    assert(!btf__add_func_param(data,"object",hp));assert(!btf__add_func_param(data,"condition",word));
    assert(btf__add_func(data,"writer",BTF_FUNC_EXTERN,proto)>0);
    unsigned size=0;auto *bytes=btf__raw_data(data,&size);std::string path=std::string(argv[1])+"/"+mode.str()+".btf";
    {std::ofstream out(path,std::ios::binary);out.write(static_cast<const char *>(bytes),size);}
    ebpfos::BTF image(path.c_str());assert(image.data);
    std::string seed="%head",next="%next=load "+std::string(mode=="volatile" ? "volatile ":"")+"ptr,ptr %cursor\n";
    if(mode=="unknown")seed="%unknown";
    if(mode=="null-arm")seed="null";
    if(mode=="arithmetic-cycle")next="%next=getelementptr i8,ptr %cursor,i64 8\n";
    if(mode=="partial")next="%misaligned=getelementptr i8,ptr %cursor,i64 1\n%next=load ptr,ptr %misaligned\n";
    std::string extra="",destination="%cursor",delta="8";
    if(mode=="select") {extra="%selected=select i1 %again,ptr %cursor,ptr %head\n";destination="%selected";}
    if(mode=="freeze") {extra="%frozen=freeze ptr %cursor\n";destination="%frozen";}
    if(mode=="pointer-bits") {extra="%bits=ptrtoint ptr %cursor to i64\n%restored=inttoptr i64 %bits to ptr\n";destination="%restored";}
    if(mode=="dynamic")delta="%condition";
    if(mode=="outside")delta="24";
    if(mode=="negative")delta="-16";
    std::string text="target datalayout=\"e-p:64:64-i64:64-n8:16:32:64\"\n"
      "%head_type=type {i64,{ptr,ptr}}\ndeclare ptr @opaque()\n"
      "define void @writer(ptr %object,i64 %condition) {\nentry:\n"
      "%head=getelementptr %head_type,ptr %object,i64 0,i32 1\n"
      "%again=icmp ne i64 %condition,0\n";
    if(mode=="unknown")text+="%unknown=call ptr @opaque()\n";
    if(mode=="unseeded") {
      // A reachable cycle can still be unseeded through a poison initial
      // pointer. It must not acquire a layout from its own dereference.
      seed="poison";
    }
    text+="br label %loop\nloop:\n%cursor=phi ptr ["+seed+",%entry],[%next,%loop]\n"+next+extra+
      "%field=getelementptr i8,ptr "+destination+",i64 "+delta+"\nstore ptr %head,ptr %field\n"
      "br i1 %again,label %loop,label %exit\nexit:\nret void\n}\n";
    LLVMContext context;SMDiagnostic error;auto module=parseAssemblyString(text,error,context);
    if(!module){error.print(mode.data(),errs());return 2;}assert(!verifyModule(*module,&errs()));
    auto &function=*module->getFunction("writer");Value *field=nullptr;
    for(Instruction &i:instructions(function))if(auto *store=dyn_cast<StoreInst>(&i))field=store->getPointerOperand();
    auto *signature=mode=="missing-prototype" ? nullptr:prototype(function,image);
    auto bindings=loadedInductionBindings(field,function,signature,image);
    bool accepted=mode=="list" || mode=="qualified" || mode=="volatile" || mode=="select" || mode=="freeze";
    assert(!bindings.empty()==accepted);
    if(accepted) {
      std::set<std::pair<unsigned,int64_t>> addresses;
      for(auto &b:bindings) {assert(b.unresolvedStorage && b.reason.empty());addresses.insert({b.root,b.offset});}
      assert((addresses==std::set<std::pair<unsigned,int64_t>>{{head,16},{node,8}}));
      assert(loadingBindings(field,function,signature,image,true).empty());
    }
    outs()<<mode<<','<<accepted<<",1\n";++checks;btf__free(data);
  }
  assert(checks==18);
}
