// SPDX-License-Identifier: GPL-2.0-only
// Source global pointer cells retain their loads and ordering.
typedef unsigned long word;
struct node { struct node *volatile next; word value; };
static word values[16], limit;
static const word *volatile current;
static struct node head, tail;
static const struct node *volatile current_node;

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
    input[3] = v_global_lookup(input[1] & 15);
    input[4] = v_global_chain();
    input[5] = v_global_lookup(~0UL);
    return 0;
}
