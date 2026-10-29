#define _XOPEN_SOURCE 700
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

struct context { unsigned task, cgroup, object, netns, sample; };
struct object { uint64_t value; };
typedef uint64_t (*method)(const struct object *);
/* Ordinary version bodies contain no rule, epoch or context test. */
static uint64_t original(const struct object *object) { return object->value + 1; }
static uint64_t replacement(const struct object *object) { return object->value + 2; }
struct table { method read, inner; };
static const struct table tables[] = {{original, original}, {replacement, replacement}};
typedef const struct table *(*rule_fn)(const struct context *);
static unsigned evaluations, frees;
static const struct table *sample_rule(const struct context *context)
{
    ++evaluations;
    return &tables[context->sample % 2];
}
static const struct table *updated_rule(const struct context *context)
{
    ++evaluations;
    return &tables[1 - context->sample % 2];
}
static const struct table *default_rule(const struct context *context)
{
    (void)context; ++evaluations; return &tables[0];
}
struct policy { unsigned epoch; rule_fn choose; };
struct decision { atomic_uint refs; unsigned epoch; const struct table *table; };
struct cache { unsigned epoch; struct context context; struct decision *decision; const struct table *slot; };
static struct decision *get(struct decision *decision)
{
    atomic_fetch_add_explicit(&decision->refs, 1, memory_order_relaxed);
    return decision;
}
static void put(struct decision *decision)
{
    if (atomic_fetch_sub_explicit(&decision->refs, 1, memory_order_acq_rel) == 1) {
        ++frees; free(decision);
    }
}
/* Cold outer boundary, protected by the caller's existing operation lock. */
static void quiescent(struct cache *cache, const struct policy *policy)
{
    if (cache->epoch != policy->epoch) {
        if (cache->decision) put(cache->decision);
        cache->decision = NULL; cache->slot = NULL; cache->epoch = policy->epoch;
    }
}
static struct decision *outer(struct cache *cache, const struct policy *policy)
{
    if (!cache->slot) {
        struct decision *decision = malloc(sizeof(*decision));
        assert(decision);
        atomic_init(&decision->refs, 1);
        decision->epoch = policy->epoch;
        decision->table = policy->choose(&cache->context);
        cache->decision = decision; cache->slot = decision->table;
    }
    return get(cache->decision);
}
struct work {
    struct decision *decision;
    method callback;
    const struct object *object;
    uint64_t result;
};
static struct work queue(struct decision *decision, const struct object *object)
{
    return (struct work){get(decision), decision->table->inner, object, 0};
}
static void *run_work(void *input)
{
    struct work *work = input;
    /* Existing callback function pointer; no rule evaluation on the worker. */
    work->result = work->callback(work->object);
    return NULL;
}
int main(void)
{
    struct policy policy = {1, sample_rule};
    struct context first = {101, 10, 7, 2, 0}, other = {202, 10, 7, 2, 1};
    struct cache a = {1, first, NULL, NULL}, b = {1, other, NULL, NULL};
    struct object object = {40};
    struct decision *parent = outer(&a, &policy), *peer = outer(&b, &policy);
    assert(a.slot->read(&object) == 41 && b.slot->read(&object) == 42);
    assert(evaluations == 2); /* same cgroup/object, different rule context */
    struct decision *again = outer(&a, &policy);
    assert(evaluations == 2 && again == parent); put(again);
    struct work pending = queue(parent, &object);
    put(parent); put(peer); /* originating operations finish first */
    policy = (struct policy){2, updated_rule};
    quiescent(&a, &policy); quiescent(&b, &policy);
    assert(frees == 1); /* old A decision is still owned by queued work */
    struct decision *next = outer(&a, &policy);
    assert(a.slot->read(&object) == 42 && evaluations == 3);
    assert(next->table->inner(&object) == 42);
    /* An inner context that would choose a different result does not replace
     * the outer choice. The queued callback also keeps its original choice. */
    assert(pending.decision->table == &tables[0] && next->table == &tables[1]);
    struct work child = queue(pending.decision, &object);
    policy = (struct policy){3, default_rule}; /* rule removal */
    put(next); quiescent(&a, &policy);
    object.value = 91; /* callback reads current shared memory, not a snapshot */
    pthread_t thread;
    assert(!pthread_create(&thread, NULL, run_work, &pending));
    assert(!pthread_join(thread, NULL));
    assert(pending.result == 92 && evaluations == 3);
    put(pending.decision);
    assert(child.decision->table == &tables[0]);
    assert(!pthread_create(&thread, NULL, run_work, &child));
    assert(!pthread_join(thread, NULL));
    assert(child.result == 92 && evaluations == 3); put(child.decision);
    /* Work with no origin begins at its own outer binding point/context. */
    quiescent(&b, &policy);
    struct decision *unrelated = outer(&b, &policy);
    assert(b.slot->read(&object) == 92); put(unrelated);
    policy.epoch++; quiescent(&b, &policy);
    puts("late rules: cache reuse, update/removal, inherited inner and queued decisions, current shared data and independent work passed");
    return 0;
}
