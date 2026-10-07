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
