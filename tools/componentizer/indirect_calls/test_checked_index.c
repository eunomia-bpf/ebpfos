/* SPDX-License-Identifier: GPL-2.0-only */
#include "checked_index_host.h"
#define checked_btf linear_btf
#define checked_type linear_type
#define checked_name linear_name
#define checked_dispatch_init linear_init
#define ebpfos_checked_function linear_guard
#include "linear_guard_under_test.h"
#undef checked_btf
#undef checked_type
#undef checked_name
#undef checked_dispatch_init
#undef ebpfos_checked_function
#include "../../../kernel/kernel/ebpfos/checked_dispatch.c"
static const unsigned long native_functions[]={
 0x1000,0x1000,0x1001,0x1100,0x1200,0x1300,0x1400,0x1500,0x1600,0x1800,0x4000,
};
const unsigned long * const ebpfos_checked_native_functions=native_functions;
const unsigned int ebpfos_checked_native_function_count=sizeof(native_functions)/sizeof(*native_functions);
static unsigned prototype(unsigned type,const char *parameter) {
 int id=btf__add_func_proto(model_btf,type);assert(id>0);
 assert(!btf__add_func_param(model_btf,parameter,type));return id;
}
static unsigned function(const char *name,unsigned prototype) {
 int id=btf__add_func(model_btf,name,BTF_FUNC_GLOBAL,prototype);assert(id>0);return id;
}
int main(int argc,char **argv) {
 struct ebpfos_checked_index_entry packed={.state=BTF_MAX_TYPE,.destructive=1};
 assert(sizeof(packed)==sizeof(unsigned long)+2*sizeof(unsigned int));
 assert(packed.state==BTF_MAX_TYPE && packed.destructive==1);
 packed.state=0;assert(packed.destructive==1);packed.state=1;packed.destructive=0;assert(packed.state==1);
 assert(argc==2);allocation_failure=!strcmp(argv[1],"oom");
 model_btf=btf__new_empty();assert(model_btf);
 unsigned word=btf__add_int(model_btf,"long",8,BTF_INT_SIGNED);
 unsigned integer=btf__add_int(model_btf,"int",4,BTF_INT_SIGNED);
 unsigned alias=btf__add_typedef(model_btf,"word",word);
 unsigned constant=btf__add_const(model_btf,word);
 unsigned a=prototype(word,"value"),b=prototype(integer,"value"),c=prototype(alias,"ordinary"),
  q=prototype(constant,"value");
 function("alpha",a);function("beta",b);function("alpha",c);
 function("gamma",a);function("gamma",b);
 function("delta",a);strong_function=function("delta",a);
 unsigned variadic=btf__add_func_proto(model_btf,word);
 assert(!btf__add_func_param(model_btf,"",0));function("variadic",variadic);
 function("qualified",q);function("init",a);function("unlisted",a);function("module",a);
 function("alias_alpha",b);function("interior",a);function("data",a);
 assert(!linear_init());int result=checked_dispatch_init();
 if(allocation_failure) {
  assert(result==-ENOMEM && !checked_index);
  assert(!ebpfos_checked_function(0x1000,0x1000));
  assert(!ebpfos_checked_function_destructive(0x1300,0x1000));
  puts("allocation_failure=refused");btf__free(model_btf);return 0;
 }
 assert(!result && checked_index && checked_index_count==8);
 unsigned long candidates[]={0,0x1000,0x1001,0x107f,0x1100,0x1200,0x1300,0x1400,
  0x1500,0x1600,0x1700,0x1800,0x4000,~0UL};
 unsigned count=0,accepted=0;
 for(unsigned phase=0;phase<2;phase++) {
  init_live=!phase;
  for(unsigned i=0;i<sizeof(candidates)/sizeof(*candidates);i++)
   for(unsigned j=0;j<sizeof(candidates)/sizeof(*candidates);j++) {
    bool old=linear_guard(candidates[i],candidates[j]);
    unsigned names=name_lookups,reverse=reverse_lookups;
    bool current=ebpfos_checked_function(candidates[i],candidates[j]);
    assert(old==current && names==name_lookups && reverse==reverse_lookups);
    ++count;accepted+=current;
   }
 }
 assert(accepted && !ebpfos_checked_function(0x1600,0x1000));
 assert(!ebpfos_checked_function(0x1300,0x1000));
 assert(!ebpfos_checked_function(0x1700,0x1000));
 assert(ebpfos_checked_function(0x1000,0x1700));
 /* Duplicate FUNC records share one address. Their effect union must keep
  * the plain path closed, while the distinct privileged path retains the
  * same type, symbol, catalog and live-code requirements.
  */
 assert(ebpfos_checked_function_destructive(0x1300,0x1000));
 assert(!ebpfos_checked_function(0x1300,0x1000));
 assert(!ebpfos_checked_function_destructive(0x1300,0x1100));
 assert(!ebpfos_checked_function_destructive(0x1001,0x1000));
 assert(!ebpfos_checked_function_destructive(0x1700,0x1000));
 assert(!ebpfos_checked_function_destructive(0x1800,0x1000));
 assert(!ebpfos_checked_function_destructive(0x1600,0x1000));
 printf("destructive_controls=7 plain_guard_unchanged=1 duplicate_effects_union=1\n");
 printf("guard_pairs=%u accepted=%u symbol_lookups_per_indexed_call=0 init_after_free=refused\n",count,accepted);
 free(checked_index);btf__free(model_btf);return 0;
}
