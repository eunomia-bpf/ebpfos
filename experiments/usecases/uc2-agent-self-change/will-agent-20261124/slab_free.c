static __fastpath_inline
void slab_free(struct kmem_cache *s, struct slab *slab, void *object,
	       unsigned long addr)
{
	/*
	 * The two accounting hooks only read the object's identity; the
	 * debugging hook below may consume the free (kfence) and may poison
	 * the object, so it keeps its place. A cache that frees to its percpu
	 * sheaves does not use either accounting hook's result, so the fast
	 * path can free first and account afterwards. Whenever the sheaf free
	 * fails, the original order runs unchanged, so hooks, poison and
	 * statistics see exactly the frees they saw before.
	 */
	if (likely(can_free_to_pcs(slab)) && likely(free_to_pcs(s, object, true))) {
		memcg_slab_free_hook(s, slab, &object, 1);
		alloc_tagging_slab_free_hook(s, slab, &object, 1);
		return;
	}

	memcg_slab_free_hook(s, slab, &object, 1);
	alloc_tagging_slab_free_hook(s, slab, &object, 1);

	if (unlikely(!slab_free_hook(s, object, slab_want_init_on_free(s), false)))
		return;

	__slab_free(s, slab, object, object, 1, addr);
	stat(s, FREE_SLOWPATH);
}
