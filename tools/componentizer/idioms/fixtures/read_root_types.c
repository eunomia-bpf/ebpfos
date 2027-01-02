// SPDX-License-Identifier: GPL-2.0-only OR MIT
typedef unsigned long word;
struct node { word value; };
static struct node nodes[2];
static const struct node *links[2];
static word words[2];

__attribute__((noinline)) word v_read_void_root(const void *p)
{
    const struct node *next=*(const struct node *const volatile *)p;
    return next ? *(const volatile word *)&next->value : 0x13579UL;
}

__attribute__((noinline)) word v_read_indirect_root(const struct node *const (*p)[2], word n)
{
    const struct node *next=(*p)[n & 1];
    return next ? next->value : n ^ 0x2468UL;
}

__attribute__((noinline)) word v_read_array_root(const word (*p)[2], word n)
{
    return (*p)[n & 1];
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    nodes[0].value=input[1];
    nodes[1].value=input[2];
    links[0]=&nodes[0];
    links[1]=&nodes[1];
    if (!(input[0] & 1))links[0]=(void *)0;
    if (!(input[0] & 2))links[1]=(void *)0;
    words[0]=input[3];
    words[1]=input[4];
    input[2]=v_read_void_root(&links[input[0] & 1]);
    input[3]=v_read_indirect_root(&links,input[0]);
    input[4]=v_read_array_root(&words,input[0]);
    return 0;
}
