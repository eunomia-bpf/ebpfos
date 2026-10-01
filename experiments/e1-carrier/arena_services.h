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
        bpf_arena_free_pages(&arena, p, E1_PAGE_ALLOC_PAGES);
}
noinline void e1_free_pipe(struct pipe_inode_info __arena __arg_arena *p)
{
    E1_CAST_KERN(p);
    struct pipe_buffer __arena *bufs = p->bufs;
    E1_CAST_KERN(bufs);
    if (bufs) {
        for (unsigned int i = 0; i < p->ring_size; i++) {
            E1_COND_BREAK();
            struct page __arena *page = bufs[i].page;
            E1_CAST_KERN(page);
            if (bufs[i].ops && page) e1_put_page(page);
        }
        bpf_arena_free_pages(&arena, bufs, 1);
    }
    for (unsigned int i = 0; i < 2; i++) {
        struct page __arena *page = p->tmp_page[i];
        E1_CAST_KERN(page);
        if (page) e1_put_page(page);
    }
    bpf_arena_free_pages(&arena, p, 1);
}
#endif
