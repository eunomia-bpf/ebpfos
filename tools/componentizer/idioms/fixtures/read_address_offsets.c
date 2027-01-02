// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Generic address-offset/encoded-word control; source-owned storage in both VMs.
typedef unsigned long word;
struct view { const void *base; };
struct encoded { word bits; word restore; };
static word data[8];
static struct view middle, first;
static struct view tagged;
static struct encoded masked, tail;
#ifdef MASKED_ADDRESS_CONTROL
static struct encoded split, keyed;
#define ADDRESS_MASK 0x000ffffffffffff8UL
__attribute__((noinline)) word v_read_address_word(const struct view *p)
{
    return (word)p->base;
}
__attribute__((noinline)) word v_read_split(const struct encoded *p)
{
    word bits=*(const volatile word *)&p->bits;
    if (!bits) return 9;
    word address=(bits & ADDRESS_MASK) | p->restore;
    return *(const volatile word *)address;
}
__attribute__((noinline)) word v_read_keyed(const struct encoded *p)
{
    word bits=*(const volatile word *)&p->bits;
    return *(const word *)(bits ^ p->restore);
}
#endif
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

__attribute__((noinline)) word v_read_tagged(const struct view *p)
{
    word bits=(word)p->base;
    if((bits&7)!=3 || bits==3)return bits&7;
    return *(const volatile word *)(bits&~7UL);
}

__attribute__((noinline)) word v_read_encoded(const struct encoded *p)
{
    word bits=*(const volatile word *)&p->bits;
    if((bits&7)!=3 || bits==3)return bits&7;
    return *(const word *)(bits&~7UL);
}

__attribute__((noinline)) word v_read_tail(const struct encoded *p)
{
    word bits=p->bits;
    if(bits<=1)return bits;
    word address=(bits&1) ? bits-1 : bits;
    return *(const volatile word *)address;
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    for(word i=0;i<8;++i)data[i]=input[1] + i*input[2] + (i^5)*input[3];
    middle.base=&data[4];first.base=&data[0];stride=sizeof(word);
#ifdef MASKED_ADDRESS_CONTROL
    middle.base=&data[input[0]&7];
    word address=v_read_address_word(&middle);
    // Separate VMs have different addresses. Restore their own original high
    // bits after decoding identical tag/payload inputs; observe loaded values.
    split.bits=(address & ADDRESS_MASK) | (input[0]&7) | ((input[2]&0xfff)<<52);
    split.restore=address & ~ADDRESS_MASK;
    if(input[0]&8) split.bits=0;
    keyed.bits=address ^ input[1];keyed.restore=input[1];
    input[2]=v_read_split(&split);
    input[3]=v_read_keyed(&keyed);
    input[4]=data[(input[0]&7)^3];
    input[5]=input[2]*17 + input[3]*257 + input[4]*4099;
    return 0;
#endif
    // Aligned source storage makes these bounded offsets the same tag bytes.
    word bits=(input[0]&16 ? 0 : (word)&data[2]) + (input[0]&7);
    tagged.base=(const void *)bits;masked.bits=bits;
    tail.bits=(input[0]&32 ? 0 : (word)&data[6]) + (input[0]&1);
    word offset=(input[0]&3)*sizeof(word);
    if(input[0]&64) {
        input[2]=v_read_tagged(&tagged);
        input[3]=v_read_encoded(&masked);
        input[4]=v_read_tail(&tail);
    } else {
        input[2]=v_read_add(&middle,offset);
        input[3]=v_read_sub(&middle,offset);
        input[4]=v_read_join(&middle,offset,input[0]&4);
    }
    input[5]=v_read_walk(&first,input[0]);
    return 0;
}
