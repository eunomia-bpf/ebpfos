// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Private pointer representations are never dereferenced. The source NULL
// check tests store-site address evidence, not a kernel pointee or lifetime.
typedef unsigned long word;
struct node { int *volatile pointer; volatile word marker; };
struct slots { struct node nodes[2]; };
static struct slots storage;
static __attribute__((noinline)) void guarded_store(struct slots *p,
                                                  unsigned index, int *value)
{
    if (value)
        p->nodes[index & 1].pointer = value;
}
#ifdef BPF
#define SECTION(name) __attribute__((section(name), used))
char _license[] SECTION("license") = "GPL";
#else
#define SECTION(name)
#endif
int SECTION("syscall") guarded_writer(void *context)
{
    word *data = context;
    storage.nodes[0].pointer = (int *)data[1];
    storage.nodes[1].pointer = (int *)data[2];
    storage.nodes[0].marker = data[3];
    storage.nodes[1].marker = data[4];
    guarded_store(&storage, (unsigned)data[0], (int *)data[0]);
    data[5] = (word)storage.nodes[0].pointer;
    data[6] = (word)storage.nodes[1].pointer;
    data[7] = storage.nodes[0].marker;
    data[8] = storage.nodes[1].marker;
    return 0;
}
