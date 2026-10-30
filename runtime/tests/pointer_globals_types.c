// SPDX-License-Identifier: GPL-2.0-only
/* Unit test of actual kernel BTF type decoding, not a BPF acceptance engine. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <string.h>
#include <bpf/btf.h>
typedef uint32_t u32;
enum bpf_type_flag { MEM_USER=1, MEM_PERCPU=2, MEM_RCU=4 };
enum { WALK_PTR=1,WALK_PTR_UNTRUSTED,WALK_FUNC };
#define btf_type_by_id btf__type_by_id
#define __btf_name_by_offset btf__name_by_offset
#define btf_type_is_modifier(t) (btf_is_mod(t) || btf_is_typedef(t))
#define btf_type_is_type_tag btf_is_type_tag
#define btf_type_kflag btf_kflag
#define btf_type_is_func_proto btf_is_func_proto
#define btf_type_is_struct btf_is_composite
#define btf_type_is_array btf_is_array
#define btf_type_is_ptr btf_is_ptr
static const struct btf_type *btf_type_skip_modifiers(const struct btf *btf,u32 id,u32 *resolved)
{
 const struct btf_type *t=btf__type_by_id(btf,id);
 while(t && (btf_type_is_modifier(t) || btf_is_type_tag(t))) {id=t->type;t=btf__type_by_id(btf,id);}
 if(resolved)*resolved=id;return t;
}
#include "pointer_types.h"
int main(void)
{
 struct btf *btf=btf__new_empty();assert(btf);
 int scalar=btf__add_int(btf,"integer",8,0),record=btf__add_struct(btf,"",8);
 int targets[]={0,scalar,record,btf__add_func_proto(btf,scalar)};
 for(unsigned i=0;i<4;i++) {
  int target=targets[i];
  for(unsigned bits=0;bits<8;bits++) {
   int tagged=target;
   if(bits&1)tagged=btf__add_type_tag(btf,"user",tagged);
   if(bits&2)tagged=btf__add_type_tag(btf,"percpu",tagged);
   if(bits&4)tagged=btf__add_type_tag(btf,"rcu",tagged);
   int ptr=btf__add_ptr(btf,tagged);assert(ptr>0);
   u32 id=0;bool nullable=false;enum bpf_type_flag flags=0;
   int ret=btf_pointer_walk(btf,btf__type_by_id(btf,ptr),&id,&flags,&nullable);
   assert(ret==(i==2?WALK_PTR:i==3?WALK_FUNC:WALK_PTR_UNTRUSTED));
   assert(id==(u32)target && nullable && (unsigned)flags==bits);
   assert(btf_pointer_global(btf,ptr));
   int array=btf__add_array(btf,scalar,ptr,3);
   array=btf__add_array(btf,scalar,array,2);
   assert(btf_pointer_global(btf,btf__add_typedef(btf,"alias",array)));
  }
 }
 assert(!btf_pointer_global(btf,scalar));assert(!btf_pointer_global(btf,record));
 assert(!btf_pointer_global(btf,btf__add_array(btf,scalar,scalar,8)));
 int nonnull=btf__add_type_tag(btf,"nonnull",record),ptr=btf__add_ptr(btf,nonnull);
 u32 id=0;bool nullable=true;enum bpf_type_flag flags=0;
 assert(btf_pointer_walk(btf,btf__type_by_id(btf,ptr),&id,&flags,&nullable)==WALK_PTR);
 assert(!nullable && !flags && id==(u32)record);
 btf__free(btf);return 0;
}
