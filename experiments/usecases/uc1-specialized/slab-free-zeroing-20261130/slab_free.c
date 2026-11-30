/* Same init-on-free eligibility and zeroing path; enable for these entry copies. */
static __fastpath_inline
void slab_free(struct kmem_cache *s, struct slab *slab, void *object,
	       unsigned long addr)
{
	memcg_slab_free_hook(s, slab, &object, 1);
	alloc_tagging_slab_free_hook(s, slab, &object, 1);

	if (unlikely(!slab_free_hook(s, object, !(s->ctor || (s->flags & (SLAB_TYPESAFE_BY_RCU | SLAB_POISON))), false)))
		return;

	if (likely(can_free_to_pcs(slab)) && likely(free_to_pcs(s, object, true)))
		return;

	__slab_free(s, slab, object, object, 1, addr);
	stat(s, FREE_SLOWPATH);
}
