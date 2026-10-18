// SPDX-License-Identifier: GPL-2.0-only
// Exercise the actual L1 filter, including refusals outside replacement loads.
#include <cstdint>
#include <cstddef>
#include <cassert>
#include <cstdio>
using u32=uint32_t;using u64=uint64_t;
#define _LINUX_BPF_H 1
#define _LINUX_BTF_IDS_H 1
constexpr int BPF_PROG_TYPE_UNSPEC=0,BPF_PROG_TYPE_SYSCALL=1,BPF_PROG_TYPE_TRACING=2;
constexpr int BPF_TRACE_REPLACE=3,BPF_TRACE_FENTRY=4;
struct bpf_prog_aux { bool ebpfos_component; };
struct bpf_prog { int type,expected_attach_type;bool sleepable;bpf_prog_aux *aux; };
struct bpf_kop { u32 proof_kfunc_id;u32(*proof_kfunc_id_for_payload)(u64); };
struct btf_id_set8 { u32 cnt,flags;struct { u32 id,flags; } pairs[3]; };
struct btf_kfunc_id_set { const btf_id_set8 *set;const bpf_kop *const *kop_descs; };
static bool btf_id_set8_contains(const btf_id_set8 *set,u32 id)
{for(u32 i=0;i<set->cnt;++i)if(set->pairs[i].id==id)return true;return false;}
static int register_btf_kfunc_id_set(int,const btf_kfunc_id_set*){return 0;}
#include "../../kernel/kernel/ebpfos/syscall_kfuncs.h"
int main(){
 bpf_kop direct{21,nullptr},payload{0,[](u64 id)->u32{return id==12?22:0;}};
 const bpf_kop *desc[]={&direct,&payload,nullptr};
 btf_id_set8 operations{3,0,{{11,0},{12,0},{13,0}}},services{3,0,{{21,0},{22,0},{23,0}}};
 btf_kfunc_id_set op{&operations,desc},service{&services,nullptr};
 const btf_kfunc_id_set *sets[]={&op,&service};
 bpf_prog_aux aux{true};bpf_prog p{BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,false,&aux};
 auto check=[&](const char *name,const bpf_prog *prog,u32 id,int expected){
  int actual=ebpfos_syscall_kfunc_filter(prog,id,sets,2);assert(actual==expected);
  printf("%s,%u,%d,%d\n",name,id,expected,actual);
 };
 puts("control,id,expected_filter,actual_filter");
 check("replacement_operation",&p,11,0);check("replacement_payload_operation",&p,12,0);
 check("replacement_proof_service",&p,21,0);check("replacement_payload_service",&p,22,0);
 check("nonoperation_member_refused",&p,13,1);check("unrelated_service_refused",&p,23,1);
 check("unrelated_family_neutral",&p,99,0);check("null_program_refused",nullptr,11,1);
 p.aux=nullptr;check("missing_aux_refused",&p,11,1);p.aux=&aux;
 aux.ebpfos_component=false;check("noncomponent_refused",&p,11,1);aux.ebpfos_component=true;
 p.sleepable=true;check("sleepable_refused",&p,11,1);p.sleepable=false;
 p.expected_attach_type=BPF_TRACE_FENTRY;check("fentry_refused",&p,11,1);
 p.type=BPF_PROG_TYPE_SYSCALL;check("original_syscall_operation",&p,11,0);
 check("original_syscall_service",&p,23,0);
 p.type=BPF_PROG_TYPE_UNSPEC;check("other_program_refused",&p,11,1);
 assert(ebpfos_register_syscall_kfuncs(sets,2)==0);
}
