// SPDX-License-Identifier: GPL-2.0-only
// Cold ABI controls; these do not establish Linux execution or equivalence.
#include "native_entry_abi.h"
#include <cassert>
#include <cstdint>
#include <cstdio>
using u32=uint32_t;
#define btf_type_by_id btf__type_by_id
#include "../../../kernel/kernel/ebpfos/function_scalar_record_abi.h"
#undef btf_type_by_id
int main() {
 unsigned checks=0;
 for(unsigned bytes:{4u,8u})for(unsigned mode=0;mode<17;++mode) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int scalar=btf__add_int(n,"scalar",bytes,0);
  int field=scalar;
  if(mode==1)field=btf__add_ptr(n,scalar);
  if(mode==2)field=btf__add_float(n,"floating",bytes);
  if(mode==3)field=btf__add_const(n,scalar);
  if(mode==4)field=btf__add_type_tag(n,"protected",scalar);
  if(mode==5)field=btf__add_typedef(n,"scalar_alias",scalar);
  int record=btf__add_struct(n,"wrapper",mode==6?16:bytes);
  assert(btf__add_field(n,"value",field,mode==7?8:0,mode==8?bytes*8:0)==0);
  if(mode==9)assert(btf__add_field(n,"other",scalar,bytes*8,0)==0);
  if(mode==10)assert(btf__add_decl_tag(n,"field:protected",record,0)>0);
  int input=record;
  if(mode==11)input=btf__add_typedef(n,"wrapper_alias",record);
  if(mode==12)input=btf__add_const(n,record);
  if(mode==13) {
   input=btf__add_struct(n,"outer",bytes);
   assert(btf__add_field(n,"inner",record,0,0)==0);
  }
  int actual=btf__add_int(c,"transport",mode==14?12-bytes:bytes,0);
  if(mode==15)actual=btf__add_ptr(c,actual);
  if(mode==16)actual=btf__add_type_tag(c,"protected",actual);
  bool expected=mode==0||mode==5||mode==11||mode==13;
  assert(ebpfos::component_link::singleScalarRecordRegister(n,input,c,actual)==expected);
  assert(cell_single_scalar_record_register(n,input,c,actual)==expected);
  assert(ebpfos::component_link::entryRegisterType(n,input,c,actual,true)==expected);
  assert(ebpfos::component_link::entryRegisterType(n,input,c,actual,false)==expected);
  int np=btf__add_func_proto(n,input),cp=btf__add_func_proto(c,actual);
  int nf=btf__add_func(n,"entry",BTF_FUNC_GLOBAL,np),cf=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cp);
  assert(ebpfos::component_link::entryTypeRefusal(n,nf,c,cf).empty()==expected);
  ++checks;
  btf__free(n);btf__free(c);
 }
 // Other positions retain their normal typed-pointer comparison, even when
 // a scalar wrapper in the same prototype is compatible.
 for(unsigned mismatch=0;mismatch<2;++mismatch) {
  auto *n=btf__new_empty(),*c=btf__new_empty();
  int ni=btf__add_int(n,"int",4,BTF_INT_SIGNED);
  int nr=btf__add_struct(n,"wrapper",4);assert(btf__add_field(n,"value",ni,0,0)==0);
  int nptr=btf__add_ptr(n,ni),np=btf__add_func_proto(n,ni);
  assert(btf__add_func_param(n,"pointer",nptr)==0);
  assert(btf__add_func_param(n,"wrapper",nr)==0);
  int nf=btf__add_func(n,"entry",BTF_FUNC_GLOBAL,np);
  int ci=btf__add_int(c,"int",4,BTF_INT_SIGNED),cptr=btf__add_ptr(c,mismatch?0:ci);
  int cp=btf__add_func_proto(c,ci);assert(btf__add_func_param(c,"pointer",cptr)==0);
  assert(btf__add_func_param(c,"wrapper",ci)==0);
  int cf=btf__add_func(c,"entry",BTF_FUNC_GLOBAL,cp);
  auto reason=ebpfos::component_link::entryTypeRefusal(n,nf,c,cf);
  assert(mismatch?reason=="argument_0":reason.empty());++checks;
  btf__free(n);btf__free(c);
 }
 std::printf("single-scalar argument/result records: %u host controls; kernel parity; pointer, padding, qualifier and contract negatives retained\n",checks);
}
