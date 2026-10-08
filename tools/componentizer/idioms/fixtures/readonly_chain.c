// SPDX-License-Identifier: GPL-2.0-only
// Generic read-only address graph with volatile links and full barriers.
typedef unsigned long word;
struct node { struct node *volatile next; word value; };
static struct node head, tail;

__attribute__((noinline)) word v_read_volatile_chain(const struct node *p)
{
    const struct node *next = p->next;
    return next ? next->value + p->value : p->value ^ 0x13579UL;
}

__attribute__((noinline)) word v_read_ordered_chain(const struct node *p)
{
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    const struct node *next = p->next;
    word value = next ? *(const volatile word *)&next->value : p->value;
    __atomic_thread_fence(__ATOMIC_SEQ_CST);
    return value;
}

__attribute__((noinline,optnone,section("syscall"))) int __v_scalar_driver(word *input)
{
    head.next = &tail;
    if (!(input[0] & 1))
        head.next = (void *)0;
    head.value = input[2];
    tail.next = (void *)0;
    tail.value = input[1];
    input[2] = v_read_volatile_chain(&head);
    input[3] = v_read_ordered_chain(&head);
    input[4] = head.value;
    return 0;
}
