/* SPDX-License-Identifier: GPL-2.0-only */
struct referenced_state { __u64 id,value; struct bpf_refcount refs; };
struct state_slot { struct referenced_state __attribute__((btf_type_tag("kptr"))) *object; };
void *bpf_obj_new_impl(__u64 local_type_id,void *meta) __attribute__((section(".ksyms")));
void bpf_obj_drop_impl(void *object,void *meta) __attribute__((section(".ksyms")));
void *bpf_refcount_acquire_impl(void *object,void *meta) __attribute__((section(".ksyms")));
static void *(*map_lookup)(void *,const void *)=(void *(*)(void *,const void *))BPF_FUNC_map_lookup_elem;
static void *(*kptr_exchange)(void *,void *)=(void *(*)(void *,void *))BPF_FUNC_kptr_xchg;
struct slot_map {
 int (*type)[BPF_MAP_TYPE_ARRAY];
 int (*max_entries)[1];
 __u32 *key;
 struct state_slot *value;
};
struct slot_map slots __attribute__((section(".maps")));
static __attribute__((always_inline)) inline struct state_slot *object_slot(){
 __u32 key=0;return (struct state_slot *)map_lookup(&slots,&key);
}
static __attribute__((always_inline)) inline struct referenced_state *object_acquire(){
 struct state_slot *slot=object_slot();if(!slot)return NULL;
 struct referenced_state *borrowed=slot->object;if(!borrowed)return NULL;
 return (struct referenced_state *)bpf_refcount_acquire_impl(borrowed,NULL);
}
static __attribute__((always_inline)) inline void object_drop(struct referenced_state *p){bpf_obj_drop_impl(p,NULL);}
static __attribute__((always_inline)) inline unsigned object_publish(unsigned generation){
 struct state_slot *slot=object_slot();if(!slot)return 1;
 struct referenced_state *p=(struct referenced_state *)bpf_obj_new_impl(__builtin_btf_type_id(*(struct referenced_state *)0,0),NULL);
 if(!p)return 1;
 p->id=generation;p->value=generation?ED_NEW_STATE:ED_OLD_STATE;
 struct referenced_state *old=(struct referenced_state *)kptr_exchange(&slot->object,p);
 if(old){body_answer()->owner_removed_id=old->id;body_answer()->owner_removed_value=old->value;object_drop(old);}
 body_answer()->version_state=generation?ED_NEW_STATE:ED_OLD_STATE;return 0;
}
static __attribute__((always_inline)) inline unsigned object_cleanup(){
 struct state_slot *slot=object_slot();if(!slot)return 1;
 struct referenced_state *old=(struct referenced_state *)kptr_exchange(&slot->object,NULL);if(old)object_drop(old);return 0;
}
