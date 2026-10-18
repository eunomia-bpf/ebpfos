// SPDX-License-Identifier: GPL-2.0-only
#include "native_entry_abi.h"
#include <bpf/libbpf.h>
#include <cassert>
#include <cstdint>
#include <cstdio>
using u32=uint32_t;using u64=uint64_t;
#define U32_MAX UINT32_MAX
#define btf_type_by_id btf__type_by_id
#include "../../../kernel/kernel/ebpfos/function_scalar_span.h"
#undef btf_type_by_id
int main(){
 auto *n=btf__new_empty(),*c=btf__new_empty();assert(!libbpf_get_error(n)&&!libbpf_get_error(c));
 int word=btf__add_int(n,"word",4,0),byte=btf__add_int(c,"byte",1,0);
 int exact=btf__add_array(c,byte,byte,4),small=btf__add_array(c,byte,byte,2),large=btf__add_array(c,byte,byte,5);
 int record=btf__add_struct(n,"scalar_record",8);assert(btf__add_field(n,"a",word,0,0)==0);assert(btf__add_field(n,"b",word,32,0)==0);
 int pointer=btf__add_ptr(n,word);int owning=btf__add_struct(n,"pointer_record",8);assert(btf__add_field(n,"p",pointer,0,0)==0);
 int const_word=btf__add_const(n,word),user=btf__add_type_tag(n,"user",word);
 int tagged=btf__add_struct(n,"field_contract",4);assert(btf__add_field(n,"a",word,0,0)==0);assert(btf__add_decl_tag(n,"field:protected",tagged,0)>0);
 unsigned checks=0;
 auto check=[&](int object,int view,bool expected){
  assert(ebpfos::component_link::entryScalarSpan(n,object,c,view)==expected);
  assert(cell_scalar_span(n,object,c,view)==expected);++checks;
 };
 check(word,exact,true);check(word,small,true);check(word,large,false);
 check(record,exact,true);check(owning,exact,false);check(const_word,exact,false);
 check(user,exact,false);check(tagged,exact,false);check(0,exact,false);
 int wrong=btf__add_array(c,byte,btf__add_ptr(c,byte),1);check(word,wrong,false);
 int np=btf__add_ptr(n,word),cp=btf__add_ptr(c,exact);
 assert(ebpfos::component_link::entryRegisterType(n,np,c,cp,true));
 assert(!ebpfos::component_link::entryRegisterType(n,np,c,cp,false));++checks;
 printf("native scalar span checks: %u (host and kernel agreement; pointer result remains refused)\n",checks);
 btf__free(n);btf__free(c);
}
