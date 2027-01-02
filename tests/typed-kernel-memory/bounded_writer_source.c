// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Private pointer representations are never dereferenced. This checks the
// selected NULL write and neighboring words, not a kernel pointer contract.
typedef unsigned long word;
struct node { int *volatile pointer; volatile word marker; };
struct slots { struct node nodes[2]; };
static struct slots storage;
static __attribute__((noinline)) void clear_slot(struct slots *p, unsigned index)
{
    p->nodes[index & 1].pointer = 0;
}
#ifdef BPF
#define SECTION(name) __attribute__((section(name), used))
char _license[] SECTION("license") = "GPL";
#else
#define SECTION(name)
#endif
int SECTION("syscall") bounded_writer(void *context)
{
    word *data = context;
    storage.nodes[0].pointer = (int *)data[1];
    storage.nodes[1].pointer = (int *)data[2];
    storage.nodes[0].marker = data[3];
    storage.nodes[1].marker = data[4];
    clear_slot(&storage, (unsigned)data[0]);
    data[5] = (word)storage.nodes[0].pointer;
    data[6] = (word)storage.nodes[1].pointer;
    data[7] = storage.nodes[0].marker;
    data[8] = storage.nodes[1].marker;
    return 0;
}
