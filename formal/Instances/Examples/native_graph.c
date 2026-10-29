#include "native_graph.h"
#include <string.h>

int native_reserve(struct native_arena *arena, size_t count, uint64_t **base)
{
    if (count > arena->limit - arena->next) return 0;
    *base = arena->words + arena->next;
    arena->next += count;
    memset(*base, 0, count * sizeof(**base));
    return 1;
}

uintptr_t native_point(const struct native_graph *graph, size_t object, size_t point)
{
    size_t offset = point == 24 ? graph->layout.capacity * 8 :
        graph->layout.slot[point / 8] * 8 + point % 8;
    return (uintptr_t)(graph->base + (graph->layout.capacity + 1) * object) + offset;
}

uintptr_t native_forward(const struct native_graph *old, const struct native_graph *next, uintptr_t value)
{
    if (!value) return 0;
    for (size_t object = 0; object < old->objects; ++object)
        for (size_t point = 0; point <= 24; ++point)
            if (value == native_point(old, object, point)) return native_point(next, object, point);
    return value;
}

void native_copy(const struct native_graph *old, const struct native_graph *next)
{
    for (size_t object = 0; object < old->objects; ++object)
        for (size_t field = 0; field < 3; ++field) {
            uint64_t value = old->base[(old->layout.capacity + 1) * object + old->layout.slot[field]];
            if (field) value = native_forward(old, next, value);
            next->base[(next->layout.capacity + 1) * object + next->layout.slot[field]] = value;
        }
}

int native_prepare(struct native_arena *arena, const struct native_graph *old,
                   struct native_layout layout, struct native_graph *next)
{
    /* The deploy-time plan establishes capacity/count multiplication fit,
     * injective slots, closed pointer fields and ownership of this arena. */
    uint64_t *base;
    if (!native_reserve(arena, (layout.capacity + 1) * old->objects, &base)) return 0;
    *next = (struct native_graph){base, old->objects, layout};
    native_copy(old, next);
    return 1;
}

void native_roots(const struct native_graph *old, const struct native_graph *next,
                  uintptr_t *roots, size_t count)
{
    for (size_t i = 0; i < count; ++i) roots[i] = native_forward(old, next, roots[i]);
}
