/* SPDX-License-Identifier: GPL-2.0 */
/* Arena-local page reference service; caller must hold its component lock. */
#ifndef E1_ARENA_SERVICES_H
#define E1_ARENA_SERVICES_H
noinline int e1_page_count(struct page __arena __arg_arena *p)
{
    E1_CAST_KERN(p);
    volatile unsigned int *refs = (volatile unsigned int *)(unsigned long)&p->refs;
    return *refs;
}
noinline void e1_put_page(struct page __arena __arg_arena *p)
{
    E1_CAST_KERN(p);
    volatile unsigned int *refs = (volatile unsigned int *)(unsigned long)&p->refs;
    if (--*refs == 0)
        bpf_arena_free_pages(&arena, p, 1);
}
#endif
