#include "native_graph.h"
#include <assert.h>
#include <pthread.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* Original ordinary methods: direct scalar updates and pointer following.
 * Rule and migration coordination belong only to the cold controller. */
static uint64_t old_step(uint64_t *object)
{
    object[0] += 17;
    return *(uint64_t *)(uintptr_t)object[1];
}
static uint64_t new_step(uint64_t *object)
{
    object[0] += 31;
    return *(uint64_t *)(uintptr_t)object[2];
}
typedef uint64_t (*method)(uint64_t *);
struct work { method callback; uint64_t *object; uint64_t result; };
static void *run_work(void *input)
{
    struct work *work = input;
    work->result = work->callback(work->object);
    return NULL;
}
struct controller { unsigned active, queued, epoch; };
static int drained(const struct controller *controller)
{
    return controller->active == 0 && controller->queued == 0;
}
static void run(struct work *work)
{
    pthread_t thread;
    assert(!pthread_create(&thread, NULL, run_work, work));
    assert(!pthread_join(thread, NULL));
}
int main(void)
{
    const struct native_layout original = {3, {0, 1, 2}}, extended = {4, {0, 2, 3}};
    uint64_t *storage = calloc(19, sizeof(*storage));
    assert(storage);
    struct native_arena arena = {storage, 1, 19};
    storage[0] = UINT64_C(0xfeedface);
    uint64_t *base;
    assert(native_reserve(&arena, 8, &base));
    struct native_graph old = {base, 2, original}, current;
    base[0] = 11; base[4] = 23;
    base[1] = native_point(&old, 1, 0); base[5] = native_point(&old, 0, 0);
    base[2] = native_point(&old, 1, 3);
    uintptr_t roots[] = {native_point(&old, 0, 0), native_point(&old, 0, 0),
        native_point(&old, 1, 0), 0, native_point(&old, 0, 3), native_point(&old, 1, 24)};
    uintptr_t saved_roots[6]; memcpy(saved_roots, roots, sizeof(roots));
    struct controller controller = {0, 1, 1}; /* parent ended; callback remains */
    struct work first = {old_step, (uint64_t *)roots[0], 0};
    method outer_slot = old_step;
    ++controller.epoch; outer_slot = new_step; /* invalidate/reselect outer cache */
    assert(controller.active == 0 && !drained(&controller));
    /* Resume old work under its inherited pointer, regardless of the new rule. */
    controller.queued = 0; controller.active = 1;
    struct work child = {first.callback, first.object, 0};
    controller.queued = 1; /* callback queues inherited child before finishing */
    run(&first); controller.active = 0;
    assert(first.result == 23 && base[0] == 28 && !drained(&controller));
    controller.queued = 0; controller.active = 1;
    run(&child); controller.active = 0;
    assert(child.result == 23 && base[0] == 45 && drained(&controller));
    /* Only now move the complete current graph and all roots. */
    assert(native_prepare(&arena, &old, extended, &current));
    native_roots(&old, &current, roots, 6); ++controller.epoch;
    assert(roots[0] == roots[1] && roots[3] == 0);
    assert(roots[4] == native_point(&current, 0, 3));
    assert(roots[5] == native_point(&current, 1, 24));
    assert(current.base[0] == 45 && current.base[1] == 0 && base[0] == 45);
    assert(current.base[5] == 23 && current.base[6] == 0);
    assert(current.base[2] == native_point(&current, 1, 0));
    assert(current.base[7] == native_point(&current, 0, 0));
    assert(current.base[3] == native_point(&current, 1, 3));
    controller.active = 1;
    assert(outer_slot((uint64_t *)roots[0]) == 23);
    assert(outer_slot((uint64_t *)roots[2]) == 76);
    controller.active = 0;
    assert(current.base[0] == 76 && drained(&controller));
    size_t cursor = arena.next;
    struct native_graph failed = current;
    assert(!native_prepare(&arena, &current, extended, &failed));
    assert(arena.next == cursor && current.base[0] == 76 && failed.base == current.base);
    /* Accepted return reads current values and reuses the retained allocation. */
    native_copy(&current, &old); native_roots(&current, &old, roots, 6);
    ++controller.epoch; outer_slot = old_step;
    assert(arena.next == cursor && !memcmp(roots, saved_roots, sizeof(roots)));
    assert(base[1] == native_point(&old, 1, 0) && base[5] == native_point(&old, 0, 0));
    assert(base[2] == native_point(&old, 1, 3));
    assert(base[0] == 76 && base[4] == 54 && outer_slot((uint64_t *)roots[0]) == 54 && base[0] == 93);
    assert(storage[0] == UINT64_C(0xfeedface));
    free(storage);
    puts("late graph: inherited parent/child drain, current pointer migration, rule epochs, roots, allocation failure and allocation-free return passed");
    return 0;
}
