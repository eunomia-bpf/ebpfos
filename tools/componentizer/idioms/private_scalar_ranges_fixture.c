/* SPDX-License-Identifier: GPL-2.0-only */
/* Host semantic/exclusion controls, not kernel algorithms or admission proof. */
#include <stdint.h>
#include <stdio.h>
#include <stdatomic.h>
#define PRIVATE __attribute__((noinline)) static
struct pair { uint32_t neighbor, value; };
extern void unknown_writer(struct pair *);
extern void expose_reader(uint32_t (*)(struct pair *));
PRIVATE uint32_t bounded_read(struct pair *p) { return p->value; }
PRIVATE uint32_t guarded_read(struct pair *p) { return p->value; }
PRIVATE void guarded_update(struct pair *p, uint64_t start, uint64_t end, uint64_t size) {
  if (start > end || end > size) return;
  p->value += (uint32_t)start;
}
PRIVATE uint32_t coupled_read(struct pair *p) { return p->value; }
PRIVATE uint32_t uncoupled_read(struct pair *p) { return p->value; }
PRIVATE void coupled_update(struct pair *p, uint64_t start, uint64_t end, uint64_t size) {
  if (start > end || end > size) return;
  p->value += (uint32_t)start;
}
PRIVATE void unrelated_update(struct pair *p, uint64_t start, uint64_t end, uint64_t size) {
  if (start > end || end > size) return;
  p->value += (uint32_t)start;
}
PRIVATE uint32_t wrapping_read(struct pair *p) { return p->value; }
PRIVATE uint32_t escaped_read(struct pair *p) { return p->value; }
PRIVATE uint32_t address_read(struct pair *p) { return p->value; }
PRIVATE uint32_t volatile_read(struct pair *p) { return *(volatile uint32_t *)&p->value; }
PRIVATE uint32_t atomic_read(_Atomic uint32_t *p) { return atomic_load_explicit(p, memory_order_relaxed); }
uint32_t public_read(struct pair *p) { return p->value; }
PRIVATE uint32_t undefined_read(struct pair *p) { return p->value; }
uint32_t uninitialized_control(void) { struct pair p; return undefined_read(&p); }
int main(void) {
  uint64_t hash = 1469598103934665603ULL;
  for (unsigned int i = 0; i < 8192; ++i) {
    struct pair private_pair = {i * 37U, i & 15U};
    hash = (hash ^ bounded_read(&private_pair)) * 1099511628211ULL;
    uint64_t start = i & 31U, end = (i >> 5) & 31U;
    if (i & 1024U) start = UINT64_MAX;
    if (i & 2048U) end = UINT64_MAX;
    guarded_update(&private_pair, start, end, 31);
    hash = (hash ^ guarded_read(&private_pair)) * 1099511628211ULL;
    struct pair coupled = {i, i & 15U};
    uint64_t begin = i & 127U, stop = (i >> 4) & 127U;
    if (i & 2048U) begin = UINT64_MAX;
    coupled_update(&coupled, begin, stop, 64 - coupled.value);
    hash = (hash ^ coupled_read(&coupled)) * 1099511628211ULL;
    struct pair unrelated = {i, i & 15U};
    unrelated_update(&unrelated, begin, stop, 64);
    hash = (hash ^ uncoupled_read(&unrelated)) * 1099511628211ULL;
    struct pair wrapping = {i, UINT32_MAX - (i & 15U)};
    coupled_update(&wrapping, begin, stop, 64);
    hash = (hash ^ wrapping_read(&wrapping)) * 1099511628211ULL;
    struct pair p = private_pair;
    unknown_writer(&p);
    hash = (hash ^ escaped_read(&p)) * 1099511628211ULL;
    expose_reader(address_read);
    hash = (hash ^ address_read(&p)) * 1099511628211ULL;
    hash = (hash ^ volatile_read(&p)) * 1099511628211ULL;
    hash = (hash ^ public_read(&p)) * 1099511628211ULL;
    _Atomic uint32_t atom = p.value;
    hash = (hash ^ atomic_read(&atom)) * 1099511628211ULL;
    hash = (hash ^ p.neighbor) * 1099511628211ULL;
  }
  printf("%016llx\n", (unsigned long long)hash);
}
