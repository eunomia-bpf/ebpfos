// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic ABI control: pointers occur after the original register arguments.
typedef unsigned long word;
word six_with_unused(const word *, const word *, void *, void *, void *, word);
// Put the forwarding body first: preparation must propagate ignored formals
// from the callee before extraction, without removing the call or its effects.
__attribute__((noinline)) word six_forwarded_unused(const word *p, const word *q,
    void *a, void *b, void *c, word seed) {
  return six_with_unused(p, q, a, b, c, seed);
}
// Ignored callback context slots must not occupy pointer registers or place
// pointer values in the scalar tail. The two observed pointers stay pointers.
__attribute__((noinline)) word six_with_unused(const word *p, const word *q,
    void *a, void *b, void *c, word seed) {
  (void)a; (void)b; (void)c;
  if (!p || !q) return seed;
  return *p * 13 + *q * 23 + seed * 29;
}
// Read-only inputs can use address words; each original load is checked in
// a real global reader, including its source volatile width and alignment.
__attribute__((noinline)) word six_with_reads(const volatile word *p,
    const volatile word *q, const volatile word *r, const volatile word *s,
    const volatile word *t, word seed) {
  if (!p) return seed;
  return *p*13 + *q*23 + *r*31 + *s*47 + *t*67 + seed*29;
}
struct node { const struct node *volatile next; volatile word value; };
#ifdef ADDRESS_SMALL_COPY_CONTROL
// Copy sources use the same read ABI when the original signature is small.
// The local destination keeps its own storage and the original byte layout.
__attribute__((noinline)) word small_copy_observer(const struct node *p) {
  return p->value ^ ((p->next != (const struct node *)0) * 257UL);
}
__attribute__((noinline)) word small_fixed_copy(const struct node *input) {
  struct node local;
  __builtin_memcpy(&local, input, sizeof(local));
  return small_copy_observer(&local);
}
__attribute__((noinline)) word small_byte_copy(const unsigned char *input, word amount) {
  word value=0x8192a3b4c5d6e7f8UL;
  amount &= 7;
  if (amount) __builtin_memcpy(&value, input, amount);
  return value;
}
#endif
#if defined(ADDRESS_COPY_CONTROL) || defined(RETURN_VIEW_CONTROL)
__attribute__((noinline)) static struct node *error_node(word seed) {
  return seed & 1 ? (struct node *)0 : (struct node *)(0UL - ((seed >> 1) % 4095 + 1));
}
static inline word observed_error(word seed) { return (word)error_node(seed); }
#endif
#ifdef ADDRESS_COPY_CONTROL
#ifdef ADDRESS_COPY_FORWARDED_CONTROL
word six_with_copy(const struct node *, volatile word *, volatile word *,
    volatile word *, struct node *, word);
// Preparation visits the forwarding export first and retains the callee's
// read graph. That contract must not prevent its own argument conversion.
__attribute__((noinline)) word six_with_forwarded_copy(const struct node *input,
    volatile word *q, volatile word *r, volatile word *s,
    struct node *out, word seed) {
  return six_with_copy(input, q, r, s, out, seed);
}
#define COPY_CALL six_with_forwarded_copy
#else
#define COPY_CALL six_with_copy
#endif
// A read-only address forwards in the second slot of an ordinary function;
// its loaded pointer is observed through an unowned output field.
__attribute__((noinline)) static void copy_node(struct node *out,
    const struct node *input
#ifdef ADDRESS_MEMCPY_CONTROL
    , word amount
#endif
    ) {
  out->next = input->next;
#ifdef ADDRESS_MEMCPY_CONTROL
  __builtin_memcpy((void *)&out->value, (const void *)&input->value, amount & 7);
#else
  out->value = input->value;
#endif
}
__attribute__((noinline)) word six_with_copy(const struct node *input,
    volatile word *q, volatile word *r, volatile word *s,
    struct node *out, word seed) {
  if (!input) return seed;
  copy_node(out, input
#ifdef ADDRESS_MEMCPY_CONTROL
      , seed >> 3
#endif
      );
  *q = out->value + seed * 13;
  *r ^= out->value * 17;
  *s += *q + *r;
  return out->value * 31 + *q * 47 + *r * 67 + *s * 127 + seed;
}
#endif
__attribute__((noinline)) word six_with_chain(const struct node *p,
    const volatile word *q, const volatile word *r, const volatile word *s,
    const volatile word *t, word seed) {
  if (!p) return seed;
  const struct node *next = p->next;
  return (next ? next->value*13 : seed*19) + p->value*11 +
      *q*23 + *r*31 + *s*47 + *t*67 + seed*29;
}
__attribute__((noinline)) word address_words(word a, word b, word c, word d) {
  return (a & 7) + (b >> 32) * 17 + (c ^ d) * 257;
}
// Four source pointers carry only address values to an integer observer;
// the remaining pointer keeps its ordinary checked memory contract.
__attribute__((noinline)) word five_addresses(const word *p, void *a, void *b,
    void *c, void *d, word seed) {
  word bits = address_words((word)a, (word)b, (word)c, (word)d);
  return bits + seed + (p ? *p : 0);
}
// Use real caller pointers while comparing only stable offsets/alignment.
// Native and BPF stack addresses differ, but these source observations agree.
__attribute__((noinline)) word six_pointer_offsets(const word *p, void *a,
    void *b, void *c, void *d, word seed) {
  return seed + (p ? *p*13 : 0) + ((word)b-(word)a)*17 +
      ((word)d-(word)c)*257 + ((word)a & 7);
}
__attribute__((noinline)) word nine(word x, int y, word a, unsigned b,
    const word *p, signed char c, unsigned short d, const word *q, word seed) {
  if (!p || !q) return seed ^ x;
  return seed + x * 3 + (word)y * 5 + a * 7 + (word)b * 11 +
      *p * 13 + (word)c * 17 + (word)d * 19 + *q * 23;
}
#ifdef NULL_ARGUMENT_CONTROL
__attribute__((noinline)) word eight_optional_outputs(volatile word *a,
    volatile word *b, volatile word *c, volatile word *d, volatile word *optional,
    word seed, _Bool active, unsigned short amount) {
  if (optional) *optional += seed * 257;
  if (active) {
    *a += seed * 13;
    *b ^= *a * 17 + amount;
    *c += *b * 31;
    *d ^= *c * 47;
  }
  return *a * 67 + *b * 127 + *c * 257 + *d * 521 + seed + amount;
}
#endif
#ifdef ADDRESS_VALUE_STORE_CONTROL
struct address_slot { void *saved; word cookie; };
// A saved address is observed as representation bits; it is never dereferenced.
__attribute__((noinline)) void store_address_value(struct address_slot *out,
    void *value, word cookie) {
  out->saved=value;
  out->cookie=cookie;
}
#endif
struct context { word args[5]; word result; };
#ifdef MEMORY_CALL_VIEW_CONTROL
__attribute__((noinline)) word memory_call_update(volatile word *p,word seed) {
  word old=*p;
  *p=old*13+seed;
  return *p^(seed<<17);
}
#endif
#ifdef ADDRESS_DIFFERENCE_CONTROL
// Numeric address differences adjust fixed byte areas; no address is rebuilt.
// The shared backing array gives both oracle guests the same relative offsets.
__attribute__((noinline)) void adjust_address_pair(void *a,void *b) {
  unsigned delta=(unsigned)((word)a-(word)b), old=*(unsigned *)a;
  *(unsigned *)a=*(unsigned *)b-delta;
  *(unsigned *)b=old+delta;
  *(unsigned *)((char *)a+4)^=delta;
  *(unsigned *)((char *)b+4)^=delta;
}
#endif
#ifdef ADDRESS_SMALL_COPY_CONTROL
__attribute__((optnone))
#endif
__attribute__((section("syscall"))) int __v_scalar_driver(struct context *ctx) {
  word p = ctx->args[2] ^ ctx->args[4], q = ctx->args[3] + ctx->args[1];
#ifdef MEMORY_CALL_VIEW_CONTROL
  word cells[5];
  for(unsigned i=0;i<5;++i)cells[i]=ctx->args[i];
  volatile word *volatile slots[2]={cells+1,cells+3};
  volatile word *chosen;
  if(ctx->args[0]&1)chosen=slots[0];
  else chosen=slots[1];
  word value=memory_call_update(chosen,ctx->args[2]^ctx->args[4]);
  for(unsigned i=0;i<5;++i)ctx->args[i]=cells[i];
  ctx->result=value;
  return 0;
#elif defined(ADDRESS_DIFFERENCE_CONTROL)
  volatile word *words=ctx->args;
  word seed=words[0];
  unsigned slots[6]={(unsigned)words[0],(unsigned)(words[1]>>32),
      (unsigned)words[2],(unsigned)(words[3]>>32),
      (unsigned)words[4],(unsigned)(words[4]>>32)};
  unsigned left=seed&1 ? 2:0, right=seed&2 ? 0:4;
  if(seed&4)right=left;
  adjust_address_pair(slots+left,slots+right);
  for(unsigned i=0;i<5;++i)words[i]=slots[i];
  ctx->result=slots[5];
  return 0;
#elif defined(ADDRESS_VALUE_STORE_CONTROL)
  volatile word *words=ctx->args;
  word seed=words[0], bits=words[1] ^ (words[2] << 17);
  struct address_slot slot={(void *)0,0};
  store_address_value(&slot,(void *)bits,seed*257+words[4]);
  words[0]=(word)slot.saved;
  words[1]=slot.cookie;
  words[2]=slot.saved==(void *)bits;
  words[3]=(word)slot.saved ^ slot.cookie;
  words[4]=slot.cookie+seed;
  ctx->result=words[0]*17+words[1]*31+words[2]*47+words[3]*67+words[4]*127;
  return 0;
#elif defined(ADDRESS_SMALL_COPY_CONTROL)
  volatile word *words=ctx->args;
  word seed=words[0];
  struct node leaf={(const struct node *)0,p};
  struct node root={seed & 2 ? &leaf : (const struct node *)0,q};
  ctx->result=small_fixed_copy(&root);
  words[1]=small_byte_copy(seed & 4 ? (const unsigned char *)0 :
      (const unsigned char *)&root.value,seed & 4 ? 0 : seed >> 3);
  words[0]=root.next != (const struct node *)0;
  return 0;
#elif defined(NULL_ARGUMENT_CONTROL)
  volatile word *words = ctx->args;
  volatile word *last = &words[4];
  word seed = words[0];
  if (seed & 4) last = &words[3];
  ctx->result = eight_optional_outputs(&words[1], &words[2], &words[3], last,
      (volatile word *)0, seed, seed & 1, (unsigned short)words[4]);
  return 0;
#elif defined(RETURN_VIEW_CONTROL)
  ctx->result = observed_error(ctx->args[0]) * 257 +
      ctx->args[1] * 17 + ctx->args[2] * 31 + ctx->args[3] * 47 + ctx->args[4] * 67;
  return 0;
#elif defined(ADDRESS_COPY_CONTROL)
  volatile word *words = ctx->args;
  word seed = words[0];
  struct node leaf = { (const struct node *)0, p };
  struct node root = { (const struct node *)0, q };
  struct node copied = { (const struct node *)0, words[2] };
  if (seed & 2) root.next = &leaf;
  struct node *out;
  volatile word *last = &words[4];
  if (seed & 8) last = &words[3];
#ifdef ADDRESS_MEMCPY_CONTROL
  // memcpy inputs and outputs occupy separate objects.
  out = &copied;
  if (seed & 1)
    ctx->result = COPY_CALL(&root, &words[2], &words[3], last, out, seed);
  else
    ctx->result = COPY_CALL((const struct node *)0, &words[2], &words[3], last, out, seed);
#else
  if (seed & 4) {
    out = &root;
    if (seed & 1)
      ctx->result = COPY_CALL(&root, &words[2], &words[3], last, out, seed);
    else
      ctx->result = COPY_CALL((const struct node *)0, &words[2], &words[3], last, out, seed);
  } else {
    out = &copied;
    if (seed & 1)
      ctx->result = COPY_CALL(&root, &words[2], &words[3], last, out, seed);
    else
      ctx->result = COPY_CALL((const struct node *)0, &words[2], &words[3], last, out, seed);
  }
#endif
  // Compare stable values across the separate native and BPF address spaces.
  words[0] = out->next != (const struct node *)0;
  words[1] = out->value;
  ctx->result ^= observed_error(seed) * 257;
  return 0;
#else
  if (ctx->args[0] & 2048) {
    volatile word *words = ctx->args;
    if (words[0] & 8)
      ctx->result = six_pointer_offsets(&p, &ctx->args[1], &ctx->args[2],
          &ctx->args[3], &ctx->args[4], words[0]);
    else
      ctx->result = six_pointer_offsets((const word *)0, &ctx->args[1],
          &ctx->args[2], &ctx->args[3], &ctx->args[4], words[0]);
    return 0;
  }
  if (ctx->args[0] & 1024) {
    volatile word *words = ctx->args;
    struct node leaf = { (const struct node *)0, p };
    struct node root = { (const struct node *)0, q };
    if (words[0] & 16) root.next = &leaf;
    if (words[0] & 8)
      ctx->result = six_with_chain(&root, &q, &ctx->args[2], &ctx->args[3],
          &ctx->args[4], words[0]);
    else
      ctx->result = six_with_chain((const struct node *)0, &q, &ctx->args[2],
          &ctx->args[3], &ctx->args[4], words[0]);
    ctx->result += six_forwarded_unused(&p, &q, &root, &leaf, ctx, words[0]);
    return 0;
  }
  if (ctx->args[0] & 512) {
    volatile word *words = ctx->args;
    if (words[0] & 8)
      ctx->result = six_with_reads(&p, &q, &ctx->args[2], &ctx->args[3],
          &ctx->args[4], words[0]);
    else
      ctx->result = six_with_reads((const volatile word *)0, &q, &ctx->args[2],
          &ctx->args[3], &ctx->args[4], words[0]);
    return 0;
  }
  if (ctx->args[0] & 256) {
    ctx->result = six_with_unused((ctx->args[0] & 7) == 0 ? (const word *)0 : &p,
        (ctx->args[0] & 7) == 1 ? (const word *)0 : &q, (void *)&p,
        (void *)&q, (void *)ctx, ctx->args[0]);
    return 0;
  }
  if (ctx->args[0] & 128) {
    ctx->result = five_addresses((ctx->args[0] & 7) == 0 ? (const word *)0 : &p,
        (void *)ctx->args[1], (void *)ctx->args[2], (void *)ctx->args[3],
        (void *)ctx->args[4], ctx->args[0]);
    return 0;
  }
  ctx->result = nine(ctx->args[0], (int)ctx->args[1], ctx->args[2],
      (unsigned)ctx->args[3], (ctx->args[0] & 7) == 0 ? (const word *)0 : &p,
      (signed char)ctx->args[3], (unsigned short)ctx->args[4],
      (ctx->args[0] & 7) == 1 ? (const word *)0 : &q, ctx->args[4]);
  return 0;
#endif
}
char __v_license[] __attribute__((section("license"))) = "GPL";
