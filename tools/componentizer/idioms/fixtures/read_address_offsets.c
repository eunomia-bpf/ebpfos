// SPDX-License-Identifier: GPL-2.0-only
// Generic full-width address-offset control; source-owned storage in both VMs.
typedef unsigned long word;
struct view { const void *base; };
static word data[8];
static struct view middle, first;
static volatile word stride;

__attribute__((noinline)) word v_read_add(const struct view *p, word bytes)
{
    return *(const volatile word *)((word)p->base + bytes);
}

__attribute__((noinline)) word v_read_sub(const struct view *p, word bytes)
{
    return *(const word *)((word)p->base - bytes);
}

__attribute__((noinline)) word v_read_join(const struct view *p, word bytes, word choose)
{
    word address=(word)p->base;
    address=choose ? address+bytes : address-bytes;
    return *(const word *)address;
}

__attribute__((noinline)) word v_read_walk(const struct view *p, word count)
{
    word address=(word)p->base;
    count &= 7;
    while(count--)address+=stride;
    return *(const volatile word *)address;
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    for(word i=0;i<8;++i)data[i]=input[1] + i*input[2] + (i^5)*input[3];
    middle.base=&data[4];first.base=&data[0];stride=sizeof(word);
    word offset=(input[0]&3)*sizeof(word);
    input[2]=v_read_add(&middle,offset);
    input[3]=v_read_sub(&middle,offset);
    input[4]=v_read_join(&middle,offset,input[0]&4);
    input[5]=v_read_walk(&first,input[0]);
    return 0;
}
