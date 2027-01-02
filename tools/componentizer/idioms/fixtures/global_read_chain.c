// SPDX-License-Identifier: GPL-2.0-only OR MIT
// Source global pointer cells retain their loads and ordering.
typedef unsigned long word;
struct node { struct node *volatile next; word value; };
static word values[16], limit;
static const word *volatile current;
static struct node head, tail;
static const struct node *volatile current_node;

#ifdef GLOBAL_SCALAR_ARRAY_CONTROL
struct counter { volatile word value; volatile unsigned int other; unsigned int padding; };
static struct counter counters[16];
__attribute__((noinline)) word v_global_scalar_array(unsigned int index)
{
    word first=counters[index].value;
    unsigned int second=counters[index+1].other;
    return first ^ ((word)second << 17);
}
#endif

#ifdef GLOBAL_INDEXED_ADDRESS_CONTROL
struct indexed_entry { word guard; const struct node *volatile root; word suffix; };
struct indexed_directory { word prefix; struct indexed_entry entries[2]; word suffix; };
struct indexed_directory indexed;
__attribute__((noinline)) word v_global_indexed_chain(word selection)
{
    const struct node *p=indexed.entries[selection&1].root;
    __asm__ volatile("" : : : "memory");
    if (!p) return 0x13579UL;
    const struct node *next=p->next;
    return next ? *(const volatile word *)&next->value ^ p->value : p->value;
}
#endif

#ifdef GLOBAL_RECORD_ADDRESS_CONTROL
struct global_entry { word guard; const word *volatile values; word limit; };
struct global_directory {
    word prefix;
    struct global_entry entries[2];
    const struct node *volatile current;
    volatile word encoded;
    word suffix;
};
struct global_directory directory;
__attribute__((noinline)) word v_global_record_lookup(word index)
{
    const word *map=directory.entries[1].values;
    __asm__ volatile("" : : : "memory");
    if (!map || index>=directory.entries[1].limit) return 0;
    return map[index];
}
__attribute__((noinline)) word v_global_record_chain(void)
{
    const struct node *p=directory.current;
    if (!p) return 0;
    const struct node *next=p->next;
    return next ? *(const volatile word *)&next->value ^ p->value : p->value;
}
__attribute__((noinline)) word v_global_record_encoded(word index)
{
    word bits=directory.encoded;
    if (!bits) return 0x13579UL;
    return *(const word *)((bits&~7UL)+(index&15)*sizeof(word));
}
#endif

__attribute__((noinline)) word v_global_lookup(word index)
{
    const word *map = current;
    __asm__ volatile("" : : : "memory");
    if (!map || index >= limit)
        return 0;
    return map[index];
}

__attribute__((noinline)) word v_global_chain(void)
{
    const struct node *p = current_node;
    if (!p)
        return 0;
    const struct node *next = p->next;
    return next ? *(const volatile word *)&next->value ^ p->value : p->value;
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    for (word i = 0; i < 16; ++i)
        values[i] = input[2] ^ (i * 0x12345UL);
    limit = input[0] & 15;
    current = values;
    current_node = &head;
    if (!(input[0] & 1)) {
        current = (void *)0;
        current_node = (void *)0;
    }
    head.value = input[2];
    tail.value = input[1];
    head.next = &tail;
    if (input[0] & 2)
        head.next = (void *)0;
#ifdef GLOBAL_SCALAR_ARRAY_CONTROL
    for(word i=0;i<16;++i) {
        counters[i].value=input[1]^(input[2]+i*0x1020304050607UL);
        counters[i].other=(unsigned int)(input[3]+i*0x10203UL);
        counters[i].padding=(unsigned int)input[4];
    }
    unsigned int index=(unsigned int)(input[0]%15);
    input[2]=v_global_scalar_array(index);
    input[3]=v_global_scalar_array(14-index);
    input[4]=index;
    input[5]=14-index;
#elif defined(GLOBAL_INDEXED_ADDRESS_CONTROL)
    indexed.prefix=input[3];
    indexed.entries[0].guard=input[4];
    indexed.entries[0].root=current_node;
    indexed.entries[0].suffix=input[5];
    indexed.entries[1].guard=input[5];
    indexed.entries[1].root=&tail;
    indexed.entries[1].suffix=input[4];
    indexed.suffix=input[1];
    tail.next=(void *)0;
    input[2]=v_global_indexed_chain(input[0]);
    input[3]=v_global_indexed_chain(input[0]^1);
    input[4]=indexed.prefix^indexed.entries[0].guard^indexed.suffix;
    input[5]=indexed.entries[0].suffix^indexed.entries[1].guard^indexed.entries[1].suffix;
#elif defined(GLOBAL_RECORD_ADDRESS_CONTROL)
    directory.prefix=input[3];
    directory.entries[0].guard=input[4];
    directory.entries[0].values=values+1;
    directory.entries[0].limit=15;
    directory.entries[1].guard=input[5];
    directory.entries[1].values=current;
    directory.entries[1].limit=limit;
    directory.current=current_node;
    directory.encoded=current ? (word)current | (input[0]&7) : 0;
    directory.suffix=input[1];
    input[2]=v_global_record_lookup(input[1]&15);
    input[3]=v_global_record_chain();
    input[4]=v_global_record_encoded(input[1]);
    input[5]=directory.prefix^directory.entries[1].guard^directory.suffix;
#else
    input[3] = v_global_lookup(input[1] & 15);
    input[4] = v_global_chain();
    input[5] = v_global_lookup(~0UL);
#endif
    return 0;
}
