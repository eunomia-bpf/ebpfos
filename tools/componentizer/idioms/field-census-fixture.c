// Source BTF for a deliberately folded LLVM fixture; host analysis only.
struct alpha { int first, alpha; };
struct beta { int first, beta; };
struct outer { struct alpha nested; };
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
