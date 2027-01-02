// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Sequential constructor observations only. These private address words
// supply no pointee, lifetime, publication or non-null reader capability.
typedef unsigned long word;
struct node { int *volatile pointer; volatile word marker; };
struct slots { struct node nodes[2]; };
static struct slots storage;
static __attribute__((noinline)) void construct(struct slots *p,int *value)
{
    p->nodes[0].pointer=value;
    p->nodes[1].pointer=0;
}
#ifdef BPF
#define SECTION(name) __attribute__((section(name),used))
char _license[] SECTION("license")="GPL";
#else
#define SECTION(name)
#endif
int SECTION("syscall") constructor_writer(void *context)
{
    word *data=context;
    storage.nodes[0].pointer=(int *)data[1];
    storage.nodes[1].pointer=(int *)data[2];
    storage.nodes[0].marker=data[3];
    storage.nodes[1].marker=data[4];
    construct(&storage,(int *)data[0]);
    data[5]=(word)storage.nodes[0].pointer;
    data[6]=(word)storage.nodes[1].pointer;
    data[7]=storage.nodes[0].marker;
    data[8]=storage.nodes[1].marker;
    return 0;
}
