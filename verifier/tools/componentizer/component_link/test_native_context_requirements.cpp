// SPDX-License-Identifier: GPL-2.0-only
// Check standalone entry metadata with the shared BTF layout and tag readers.
#include "native_entry_abi.h"
#include <bpf/libbpf.h>
#include <cassert>
#include <cstdint>
#include <cstdio>
int main(int argc,char **argv) {
 if(argc!=1) {
  assert(argc==5);
  auto *native=btf__parse_elf(argv[1],nullptr),*compiled=btf__parse_elf(argv[2],nullptr);
  assert(!libbpf_get_error(native) && !libbpf_get_error(compiled));
  int nf=btf__find_by_name_kind(native,argv[3],BTF_KIND_FUNC);
  int cf=btf__find_by_name_kind(compiled,argv[3],BTF_KIND_FUNC);
  assert(nf>0 && cf>0);
  auto reason=ebpfos::component_link::entryTypeRefusal(native,nf,compiled,cf);
  bool compatible=ebpfos::component_link::entryContextRequirements(native,nf,compiled,cf);
  assert(compatible==(std::strcmp(argv[4],"compatible")==0));
  if((reason.empty()?std::string("compatible"):reason)!=argv[4]) {
   std::fprintf(stderr,"source entry context: expected %s, got %s\n",argv[4],reason.empty()?"compatible":reason.c_str());
   return 1;
  }
  std::printf("source entry context: %s\n",reason.empty()?"compatible":reason.c_str());
  btf__free(native);btf__free(compiled);return 0;
 }

 // Callback data compares the whole passed object across BTF namespaces.
 // Equal names or sizes alone do not preserve member layout or qualifiers.
 for(unsigned mode=0;mode<11;++mode) {
  auto make=[&](bool changed) {
   auto *types=btf__new_empty();assert(types);
   int word=btf__add_int(types,"word",4,changed && mode==6 ? BTF_INT_SIGNED:0);
   int pointee=btf__add_struct(types,changed && mode==4 ? "different_target":"target",4);
   assert(!btf__add_field(types,"value",word,0,0));
   int pointer=btf__add_ptr(types,pointee);
   int member=changed && mode==5 ? btf__add_const(types,pointer):pointer;
   if(mode==8)member=btf__add_array(types,word,word,changed ? 1:2);
   int record=changed && mode==9 ? btf__add_fwd(types,"object",BTF_FWD_STRUCT):
    changed && mode==7 ? btf__add_union(types,"object",16):
    btf__add_struct(types,changed && mode==1 ? "different_object":"object",16);
   if(!(changed && mode==9)) {
    assert(!btf__add_field(types,changed && mode==2 ? "renamed":"value",word,
                          changed && mode==3 ? 32:0,changed && mode==10 ? 16:0));
    assert(!btf__add_field(types,"next",member,changed && mode==7 ? 0:64,0));
   }
   return std::pair<btf *,unsigned>(types,record);
  };
  auto [a,ai]=make(false);auto [b,bi]=make(true);
  assert(a!=b);
  assert(cell_layout(a,ai,b,bi,0,false)==(mode==0));
  btf__free(a);btf__free(b);
 }
 std::puts("callback object layouts: 11 cross-namespace controls passed");
 // Equal record members do not imply equal by-value stack alignment.
 for(unsigned left:{0u,8u,16u})for(unsigned right:{0u,8u,16u}) {
  auto make=[](unsigned alignment) {
   auto *types=btf__new_empty();assert(types);
   int word=btf__add_int(types,"word",8,0);
   int record=btf__add_struct(types,"pair",16);
   assert(!btf__add_field(types,"lo",word,0,0));assert(!btf__add_field(types,"hi",word,64,0));
   if(alignment)assert(btf__add_decl_tag(types,("bpf:abi-align:"+std::to_string(alignment)).c_str(),record,-1)>0);
   int proto=btf__add_func_proto(types,word);assert(!btf__add_func_param(types,"value",record));
   return std::pair<btf *,unsigned>(types,proto);
  };
  auto [n,np]=make(left);auto [c,cp]=make(right);
  assert(cell_layout(n,np,c,cp,0,false)==(left==right));
  assert(cell_abi_value_alignment(n,2,c,2)==(left==right));
  assert(btf__add_decl_tag(c,"bpf:abi-align:3",2,-1)>0);
  assert(cell_abi_type_alignment(c,2)==~0u);
  assert(!cell_layout(n,np,c,cp,0,false));
  assert(btf__add_decl_tag(n,"bpf:abi-align:8",1,-1)>0);
  assert(cell_abi_type_alignment(n,1)==~0u);
  btf__free(n);btf__free(c);
 }
 for(const char *bad:{"bpf:abi-align:","bpf:abi-align:0","bpf:abi-align:03","bpf:abi-align:-8", "bpf:abi-align:4294967296"})
  assert(cell_abi_alignment_tag(bad)==~0u);
 // A matching number of variadic arguments does not imply matching types.
 auto tail=[](const char *declared,const char *compiled) {
  auto make=[](btf *types,const char *tail) {
   int word=btf__add_int(types,"word",8,0);
   int proto=btf__add_func_proto(types,word);
   assert(!btf__add_func_param(types,"first",word));
   assert(!btf__add_func_param(types,nullptr,0));
   int fn=btf__add_func(types,"entry",BTF_FUNC_GLOBAL,proto);
   assert(fn>0);
   if(tail)assert(btf__add_decl_tag(types,tail,fn,-1)>0);
   return fn;
  };
  auto *n=btf__new_empty(),*c=btf__new_empty();
  auto reason=ebpfos::component_link::entryTypeRefusal(n,make(n,declared),c,make(c,compiled));
  btf__free(n);btf__free(c);
  return reason;
 };
 const char *pair="native:variadic_scalar_tail:s32,u64";
 assert(tail(pair,pair).empty());
 for(auto *other:{"native:variadic_scalar_tail:s32","native:variadic_scalar_tail:u32,u64",
                  "native:variadic_scalar_tail:s32,bad","native:variadic_tail_unused"}) {
  assert(tail(pair,other)=="variadic_tail_contract");
  assert(tail(other,pair)=="variadic_tail_contract");
 }
 assert(tail(pair,nullptr)=="variadic_tail_contract");
 assert(tail(nullptr,pair)=="variadic_tail_contract");
 unsigned checks=0;
 // Keep the expected classifications independent of the decoder under test.
 const struct { const char *name; bool precondition; } contracts[]={
  {"context_acquire:lock",false},{"context_release:lock",false},
  {"context_acquire_shared:lock",false},{"context_release_shared:lock",false},
  {"context_try_acquire_shared:1:lock",false},{"context_try_acquire:1:lock",false},
  {"context_require:lock",true},{"context_require:irq",true},
  {"context_require:rcu",true},{"context_require:reference",true},
  {"context_require_shared:lock",true},{"context_exclude:lock",true},
  {"context_future:unmodeled",false}};
 for(auto [contract,precondition]:contracts)for(unsigned shape=0;shape<3;++shape)
  for(unsigned mode=0;mode<9;++mode) {
   auto *n=btf__new_empty(),*c=btf__new_empty();
   auto make=[&](btf *types,bool native) {
    int word=btf__add_int(types,"u64",8,0),input=word;
    if(shape==1 && native) {
     input=btf__add_struct(types,"record",8);
     assert(!btf__add_field(types,"value",word,0,0));
    }
    int prototype=btf__add_func_proto(types,word);
    assert(!btf__add_func_param(types,"lock",input));
    if(shape==2 && native)assert(!btf__add_func_param(types,"unused",word));
    return btf__add_func(types,"entry",BTF_FUNC_GLOBAL,prototype);
   };
   int nf=make(n,true),cf=make(c,false);
   if(mode==1||mode==3||mode==4||mode==6||mode==7||mode==8)
    assert(btf__add_decl_tag(n,contract,nf,-1)>0);
   if(mode==2||mode==3||mode==5||mode==6||mode==7||mode==8)
    assert(btf__add_decl_tag(c,contract,cf,mode==5?0:-1)>0);
   if(mode==4)assert(btf__add_decl_tag(c,"context_require:other_lock",cf,-1)>0);
   if(mode==6)assert(btf__add_decl_tag(c,"context_require:additional",cf,-1)>0);
   if(mode==7)assert(btf__add_decl_tag(c,"context_require:additional",cf,0)>0);
   if(mode==8) {
    assert(btf__add_decl_tag(n,"context_release:additional",nf,-1)>0);
    assert(btf__add_decl_tag(c,"context_release:additional",cf,-1)>0);
   }
   // Non-context compiler metadata is not a calling requirement.
   assert(btf__add_decl_tag(c,"ebpfos.source.body:test",cf,-1)>0);
   bool expected=mode==0 || ((mode==1||mode==3) && precondition);
   assert(ebpfos::component_link::entryContextRequirements(n,nf,c,cf)==expected);
   assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty()==expected);
   btf__free(n);btf__free(c);++checks;
  }
 // No native FUNC means no declared caller precondition or transfer.
 for(unsigned mode=0;mode<3;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int word=btf__add_int(c,"u64",8,0),proto=btf__add_func_proto(c,word);
  int fn=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,proto);
  if(mode)assert(btf__add_decl_tag(c,mode==1?"context_require:lock":"context_acquire:lock",fn,-1)>0);
  assert(ebpfos::component_link::entryContextRequirements(n,0,c,fn)==(mode==0));
  btf__free(n);btf__free(c);
 }
 std::printf("native context contracts: %u standalone controls passed\n",checks);
}
