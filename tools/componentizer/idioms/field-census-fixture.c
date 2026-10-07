// Source BTF for a deliberately folded LLVM fixture; host analysis only.
struct alpha { int first, alpha; };
struct beta { int first, beta; };
struct outer { struct alpha nested; };
struct link { struct alpha *target; };
struct integer_link { unsigned long target; };
union union_link { struct alpha *target; unsigned long bits; };
union alternatives { int integer; void *pointer; };
struct bits { unsigned flag:1; };
struct alpha shared;
typedef struct alpha Alpha;
struct embedded_arrays { Alpha items[2][3]; struct alpha *pointers[2]; };
union embedded_union { Alpha item; unsigned long raw; };
struct enclosing_union { union embedded_union value; };
struct flexible_array { int count; Alpha items[]; };
struct pointer_carrier { struct alpha *target; struct alpha (*array_pointer)[3]; };
// Retained BTF declarations; there need not be an IR access to every container.
struct embedded_arrays array_declaration __attribute__((used));
struct enclosing_union union_declaration __attribute__((used));
struct flexible_array flexible_declaration __attribute__((used));
struct pointer_carrier pointer_declaration __attribute__((used));
void alpha_writer(struct alpha *p) { p->alpha=1; }
void beta_writer(struct beta *p) { p->beta=1; }
void nested_writer(struct outer *p) { p->nested.alpha=1; }
void global_writer(void) { shared.alpha=1; }
void dynamic_writer(struct alpha *p, long index) { p[index].alpha=1; }
void spanning_writer(struct alpha *p) { p->first=1; p->alpha=2; }
void union_writer(union alternatives *p) { p->integer=1; }
void bit_writer(struct bits *p) { p->flag=1; }
void mismatch_writer(struct alpha *p, struct beta *q) { p->alpha=q->beta; }
void atomic_writer(struct alpha *p) { __sync_fetch_and_add(&p->alpha,1); }
int alpha_reader(struct alpha *p) { return p->alpha; }
int beta_reader(struct beta *p) { return p->beta; }
int nested_reader(struct outer *p) { return p->nested.alpha; }
int global_reader(void) { return shared.alpha; }
int linked_reader(struct link *p) { return p->target->alpha; }
void linked_writer(struct link *p) { p->target->alpha=1; }
int integer_pointer_reader(struct integer_link *p) { return ((struct alpha *)p->target)->alpha; }
int union_pointer_reader(union union_link *p) { return p->target->alpha; }
int dynamic_reader(struct alpha *p, long index) { return p[index].alpha; }
int bit_reader(struct bits *p) { return p->flag; }
void field_copy(struct alpha *p,struct beta *q) { __builtin_memcpy(&p->alpha,&q->beta,4); }
struct alpha *alpha_factory(void) { return &shared; }
struct alpha *alpha_factory_body(void) { return &shared; }
struct beta *beta_factory(void) { return (struct beta *)&shared; }
struct link *link_factory(struct link *p) { return p; }
void *void_factory(void) { return &shared; }
unsigned long integer_factory(void) { return (unsigned long)&shared; }
struct alpha *erased_factory(struct alpha *p, long unused) { return p; }

int select_reader(struct alpha *p, struct alpha *q, int which) { return (which?p:q)->alpha; }
void phi_writer(struct alpha *p, struct alpha *q, int which) { (which?p:q)->alpha=1; }
int folded_merge_reader(struct alpha *p, struct beta *q, int which) { return (which?p:(struct alpha *)q)->alpha; }
int offset_merge_reader(struct alpha *p, struct alpha *q, int which) { return (which?p:q+1)->alpha; }
int cyclic_merge_reader(struct alpha *p, int iterations) { while(iterations--) p++; return p->alpha; }
int null_merge_reader(struct alpha *p, int which) { return (which?p:(struct alpha *)0)->alpha; }
int mixed_local_reader(struct alpha *p, int which) { struct alpha local={0};return (which?p:&local)->alpha; }
int merged_link_reader(struct link *p, struct link *q, int which) { return (which?p:q)->target->alpha; }

extern void consume_address(void *);
void *alpha_address(struct alpha *p) { return &p->alpha; }
void *beta_address(struct beta *p) { return &p->beta; }
void *nested_address(struct outer *p) { return &p->nested.alpha; }
void pass_address(struct alpha *p) { consume_address(&p->alpha); }
void store_address(struct link *p, struct alpha *q) { p->target=q; }
void *negative_address(struct alpha *p) { return (char *)p-1; }
void *integer_address(unsigned long p) { return (char *)p+4; }

typedef void (*callback_fn)(int);
struct callback_owner { callback_fn callback; unsigned long cookie; };
void callback_first(int value) {}
void callback_second(int value) {}
struct callback_owner callback_global = {callback_first,1};
callback_fn callback_array[2] = {callback_first,callback_second};
void callback_store(struct callback_owner *p) { p->callback=callback_first; }
void callback_select(struct callback_owner *p,int choice) { p->callback=choice?callback_first:callback_second; }
void callback_unknown(struct callback_owner *p,callback_fn callback) { p->callback=callback; }
void callback_mixed(struct callback_owner *p,callback_fn callback,int choice) { p->callback=choice?callback_first:callback; }
void callback_clear(struct callback_owner *p) { p->callback=0; }
void callback_atomic(struct callback_owner *p) { p->callback=callback_second; }
void callback_cycle(struct callback_owner *p,int choice) { p->callback=callback_first; }
void callback_integer(struct callback_owner *p) { p->cookie=(unsigned long)callback_first; }
callback_fn callback_return(void) { return callback_first; }
extern void callback_register(callback_fn callback);
void callback_pass(void) { callback_register(callback_first); }
void callback_copy(struct callback_owner *p) { __builtin_memcpy(p,&callback_global,16); }
void callback_copy_slice(struct callback_owner *p) { __builtin_memcpy(p,&callback_array[1],8); }
void callback_copy_partial(struct callback_owner *p) { __builtin_memcpy((char *)p+2,(char *)&callback_global+2,4); }
// BTF declaration witness; dynamic transfer instructions are in the LLVM fixture.
void callback_copy_dynamic(struct callback_owner *p,unsigned long bytes) { if(bytes) *p=callback_global; }
void callback_copy_unknown(struct callback_owner *p,struct callback_owner *q) { __builtin_memcpy(p,q,8); }
void callback_copy_move(struct callback_owner *p) { __builtin_memmove(p,&callback_global,8); }
void callback_copy_zero(struct callback_owner *p) { __builtin_memcpy(p,&callback_global,0); }
void callback_copy_metadata(struct callback_owner *p) { __builtin_memcpy(p,&callback_global,8); }
