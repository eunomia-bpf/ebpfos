#ifndef FORMAL_NATIVE_GRAPH_H
#define FORMAL_NATIVE_GRAPH_H
#include <stddef.h>
#include <stdint.h>
/* Cold native arena and typed relocation plan. Ordinary code uses raw C
 * pointers; no forwarding lookup runs while a published object is used. */
struct native_arena { uint64_t *words; size_t next, limit; };
struct native_layout { size_t capacity, slot[3]; };
struct native_graph { uint64_t *base; size_t objects; struct native_layout layout; };
int native_reserve(struct native_arena *, size_t, uint64_t **);
uintptr_t native_point(const struct native_graph *, size_t, size_t);
uintptr_t native_forward(const struct native_graph *, const struct native_graph *, uintptr_t);
void native_copy(const struct native_graph *, const struct native_graph *);
int native_prepare(struct native_arena *, const struct native_graph *, struct native_layout, struct native_graph *);
void native_roots(const struct native_graph *, const struct native_graph *, uintptr_t *, size_t);
#endif
