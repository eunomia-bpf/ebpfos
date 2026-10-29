#define _XOPEN_SOURCE 700
#include <assert.h>
#include <cpuid.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>

/* Two compiled, unmodified native versions. No version test, wrapper or
 * forwarding table is present in these ordinary function bodies. */
static uint64_t old_read(const uint64_t *object) { return *object + 1; }
static uint64_t new_read(const uint64_t *object) { return *object + 2; }
typedef uint64_t (*entry)(const uint64_t *);
static entry slots[2] = {old_read, old_read};
static uint64_t data[2] = {41, 73};
static const uint64_t *root = &data[0];
static pthread_barrier_t stopped, resumed, completed;
static atomic_uint finished;
static const unsigned rounds = 4096;

static void wait_at(pthread_barrier_t *barrier)
{
    int result = pthread_barrier_wait(barrier);
    assert(result == 0 || result == PTHREAD_BARRIER_SERIAL_THREAD);
}
/* Architectural instruction serialization, separate from x86-TSO data
 * ordering. The product kernel uses SERIALIZE or IRET in sync_core(). */
static void sync_core_example(void)
{
    unsigned a, b, c, d;
    __cpuid(0, a, b, c, d);
    __asm__ __volatile__("" ::: "memory");
}
static void *worker(void *unused)
{
    (void)unused;
    for (unsigned round = 0; round < rounds; ++round) {
        wait_at(&stopped); /* previous logical operation has ended */
        wait_at(&resumed);
        while (atomic_load_explicit(&finished, memory_order_acquire) != round + 1) { }
        sync_core_example();
        /* This is the logical operation, with raw native calls and memory. */
        uint64_t first = slots[0](root), second = slots[1](root);
        unsigned generation = round % 2;
        assert(first == data[generation] + generation + 1 && second == first);
        wait_at(&completed);
    }
    return NULL;
}
int main(void)
{
    pthread_t readers[2];
    assert(!pthread_barrier_init(&stopped, NULL, 3));
    assert(!pthread_barrier_init(&resumed, NULL, 3));
    assert(!pthread_barrier_init(&completed, NULL, 3));
    for (unsigned i = 0; i < 2; ++i) assert(!pthread_create(&readers[i], NULL, worker, NULL));
    for (unsigned round = 0; round < rounds; ++round) {
        wait_at(&stopped);
        unsigned generation = round % 2;
        root = &data[generation];
        slots[0] = generation ? new_read : old_read;
        slots[1] = generation ? new_read : old_read;
        atomic_store_explicit(&finished, round + 1, memory_order_release);
        sync_core_example();
        wait_at(&resumed);
        wait_at(&completed);
    }
    for (unsigned i = 0; i < 2; ++i) assert(!pthread_join(readers[i], NULL));
    assert(!pthread_barrier_destroy(&stopped));
    assert(!pthread_barrier_destroy(&resumed));
    assert(!pthread_barrier_destroy(&completed));
    puts("x86 publication: stopped release/acquire, serialization, direct calls and return passed");
    return 0;
}
