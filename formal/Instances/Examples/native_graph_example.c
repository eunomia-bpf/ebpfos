#include "native_graph.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Ordinary source operations: direct native loads and stores. */
static uint64_t read_scalar(const uint64_t *object) { return *object; }
static void write_scalar(uint64_t *object, uint64_t value) { *object = value; }
static uint64_t follow_next(const uint64_t *object, size_t next_slot)
{
    return *(const uint64_t *)(uintptr_t)object[next_slot];
}
static uint64_t *field(const struct native_graph *g, size_t object, size_t f)
{
    return g->base + (g->layout.capacity + 1) * object + g->layout.slot[f];
}
static uint64_t value(size_t object) { return UINT64_C(0x1213141516171819) + object; }

int main(void)
{
    const struct native_layout before = {3, {0, 1, 2}}, after = {4, {0, 2, 3}};
    size_t total = 0;
    for (size_t count = 1; count <= 127; ++count) {
        size_t capacity = 1 + 9 * count;
        uint64_t *storage = calloc(capacity, sizeof(*storage));
        uint64_t *saved = malloc(4 * count * sizeof(*saved));
        assert(storage && saved);
        storage[0] = UINT64_C(0xfeedface);
        struct native_arena arena = {storage, 1, capacity};
        uint64_t *base;
        assert(native_reserve(&arena, 4 * count, &base));
        struct native_graph old = {base, count, before}, next;
        for (size_t i = 0; i < count; ++i) {
            *field(&old, i, 0) = value(i);
            *field(&old, i, 1) = native_point(&old, (i + 1) % count, 0);
            *field(&old, i, 2) = i % 3 ? native_point(&old, (i + 1) % count, 3) : 0;
        }
        memcpy(saved, base, 4 * count * sizeof(*saved));
        uintptr_t roots[] = {0, native_point(&old, 0, 0), native_point(&old, 0, 0),
            native_point(&old, count - 1, 3), native_point(&old, count - 1, 24), native_point(&old, 0, 23)};
        uintptr_t original_roots[6];
        memcpy(original_roots, roots, sizeof(roots));
        assert(native_prepare(&arena, &old, after, &next));
        native_roots(&old, &next, roots, 6);
        assert(arena.next == capacity && roots[0] == 0 && roots[1] == roots[2]);
        assert(roots[4] == native_point(&next, count - 1, 24));
        assert(roots[5] == native_point(&next, 0, 23));
        assert(!memcmp(saved, base, 4 * count * sizeof(*saved)));
        for (size_t i = 0; i < count; ++i) {
            const uint64_t *object = field(&next, i, 0);
            assert(read_scalar(object) == value(i));
            assert(follow_next(object, after.slot[1]) == value((i + 1) % count));
            assert(*field(&next, i, 2) == (i % 3 ? native_point(&next, (i + 1) % count, 3) : 0));
            if (i % 3) assert(*(const unsigned char *)(uintptr_t)*field(&next, i, 2) ==
                             ((const unsigned char *)field(&next, (i + 1) % count, 0))[3]);
            assert(next.base[5 * i + 1] == 0 && next.base[5 * i + 4] == 0);
        }
        struct native_graph failed = next;
        assert(!native_prepare(&arena, &next, after, &failed));
        assert(arena.next == capacity && failed.base == next.base);
        /* Return copies current data and pointers into retained old storage.
         * No allocator runs here and no checkpoint data are replayed. */
        for (size_t i = 0; i < count; ++i) write_scalar(field(&next, i, 0), value(i) + 901);
        native_copy(&next, &old);
        native_roots(&next, &old, roots, 6);
        assert(!memcmp(roots, original_roots, sizeof(roots)));
        for (size_t i = 0; i < count; ++i) {
            assert(read_scalar(field(&old, i, 0)) == value(i) + 901);
            assert(follow_next(field(&old, i, 0), before.slot[1]) == value((i + 1) % count) + 901);
        }
        assert(storage[0] == UINT64_C(0xfeedface));
        free(saved); free(storage); total += count;
    }
    printf("native graph: allocation, cycles, aliases, NULL/interior/one-past roots, defaults, failure and current-data return passed (%zu objects)\n", total);
    return 0;
}
