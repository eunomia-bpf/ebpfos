// SPDX-License-Identifier: GPL-2.0-only
#include <linux/bpf.h>
#include "abi.h"
struct publication_answer counts;
static struct publication_answer *body_answer(){return &counts;}
#include <stddef.h>
#include "object.h"
__attribute__((section("tc"),used))
unsigned leaked_reference(struct __sk_buff *ctx __attribute__((unused))){
 struct referenced_state *p=(struct referenced_state *)bpf_obj_new_impl(__builtin_btf_type_id(*(struct referenced_state *)0,0),NULL);
 if(!p)return 0;
 /* Admission-only negative: no release or ownership transfer; never attached. */
 return p->id;
}
__attribute__((section("license"),used)) char component_license[]="GPL";
