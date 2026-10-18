// SPDX-License-Identifier: GPL-2.0-only
// The real common instruction predicate must preserve observer exclusions.
#include <cassert>
#include <cstdio>
#define _LINUX_BPF_H 1
constexpr int BPF_PROG_TYPE_RAW_TRACEPOINT=1,BPF_PROG_TYPE_TRACING=2;
constexpr int BPF_PROG_TYPE_SYSCALL=3,BPF_TRACE_REPLACE=4,BPF_TRACE_FENTRY=5;
struct bpf_prog_aux {bool ebpfos_component;};
struct bpf_prog {int type,expected_attach_type;bool sleepable;bpf_prog_aux *aux;};
#include "../../kernel/kernel/ebpfos/component_context.h"
int main(){
 bpf_prog_aux aux{true};bpf_prog p{BPF_PROG_TYPE_TRACING,BPF_TRACE_REPLACE,false,&aux};
 auto check=[](const char *name,const bpf_prog *p,bool expected){
  bool actual=ebpfos_non_sleepable_component(p);assert(actual==expected);
  printf("%s,%u,%u\n",name,expected,actual);
 };
 puts("control,expected,actual");
 check("checked_replacement",&p,true);
 p.type=BPF_PROG_TYPE_RAW_TRACEPOINT;check("existing_raw_component",&p,true);
 p.sleepable=true;check("sleepable_raw_refused",&p,false);p.sleepable=false;
 aux.ebpfos_component=false;check("ordinary_raw_refused",&p,false);
 p.type=BPF_PROG_TYPE_TRACING;check("ordinary_replacement_refused",&p,false);
 aux.ebpfos_component=true;p.expected_attach_type=BPF_TRACE_FENTRY;check("fentry_component_refused",&p,false);
 p.expected_attach_type=BPF_TRACE_REPLACE;p.sleepable=true;check("sleepable_replacement_refused",&p,false);p.sleepable=false;
 p.aux=nullptr;check("missing_aux_refused",&p,false);p.aux=&aux;
 check("null_program_refused",nullptr,false);
 p.type=BPF_PROG_TYPE_SYSCALL;check("syscall_not_component_hook",&p,false);
}
