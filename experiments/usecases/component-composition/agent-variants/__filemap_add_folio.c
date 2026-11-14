/* A real upstream fix, published to one process's scope: __filemap_add_folio.
 *
 * Upstream 86da3f7e1e609e1e8bfbab198af68467c5a015a5, "mm/filemap:
 * __filemap_add_folio() restore index before retrying", merged after v7.1.8.
 * The body below is this tree's own __filemap_add_folio verbatim (mm/filemap.c
 * of the pinned 7.1.8 kernel) with that commit's one added statement.
 *
 * The bug: the split-a-conflict loop applies xas_set_order() repeatedly, which
 * rounds xas.xa_index down. If the lock is dropped for xas_nomem() and a racing
 * thread resolves the conflict meanwhile, the retry can reach xas_store() with an
 * intermediate rounded-down index and file the folio under the wrong one. The
 * author reports production SIGILLs and SIGSEGVs from executable text landing a
 * page away from where it belonged. The fix restores the original index and
 * order at the bottom of the loop, so a retry after reacquiring the lock
 * re-evaluates from the top.
 *
 * Why it belongs on nginx's path: nginx serves static files through sendfile
 * and mmap, both of which go filemap_fault -> __filemap_get_folio ->
 * filemap_add_folio -> __filemap_add_folio on a cache miss, and this is where a
 * folio is first placed in the page cache under a given index.
 */
noinline int __filemap_add_folio(struct address_space *mapping,
		struct folio *folio, pgoff_t index, gfp_t gfp, void **shadowp)
{
	XA_STATE_ORDER(xas, &mapping->i_pages, index, folio_order(folio));
	bool huge;
	long nr;
	unsigned int forder = folio_order(folio);

	VM_BUG_ON_FOLIO(!folio_test_locked(folio), folio);
	VM_BUG_ON_FOLIO(folio_test_swapbacked(folio), folio);
	VM_BUG_ON_FOLIO(folio_order(folio) < mapping_min_folio_order(mapping),
			folio);
	mapping_set_update(&xas, mapping);

	VM_BUG_ON_FOLIO(index & (folio_nr_pages(folio) - 1), folio);
	huge = folio_test_hugetlb(folio);
	nr = folio_nr_pages(folio);

	gfp &= GFP_RECLAIM_MASK;
	folio_ref_add(folio, nr);
	folio->mapping = mapping;
	folio->index = xas.xa_index;

	for (;;) {
		int order = -1;
		void *entry, *old = NULL;

		xas_lock_irq(&xas);
		xas_for_each_conflict(&xas, entry) {
			old = entry;
			if (!xa_is_value(entry)) {
				xas_set_err(&xas, -EEXIST);
				goto unlock;
			}
			/*
			 * If a larger entry exists,
			 * it will be the first and only entry iterated.
			 */
			if (order == -1)
				order = xas_get_order(&xas);
		}

		if (old) {
			if (order > 0 && order > forder) {
				unsigned int split_order = max(forder,
						xas_try_split_min_order(order));

				/* How to handle large swap entries? */
				BUG_ON(shmem_mapping(mapping));

				while (order > forder) {
					xas_set_order(&xas, index, split_order);
					xas_try_split(&xas, old, order);
					if (xas_error(&xas))
						goto unlock;
					order = split_order;
					split_order =
						max(xas_try_split_min_order(
							    split_order),
						    forder);
				}
				xas_reset(&xas);
			}
			if (shadowp)
				*shadowp = old;
		}

		xas_store(&xas, folio);
		if (xas_error(&xas))
			goto unlock;

		mapping->nrpages += nr;

		/* hugetlb pages do not participate in page cache accounting */
		if (!huge) {
			lruvec_stat_mod_folio(folio, NR_FILE_PAGES, nr);
			if (folio_test_pmd_mappable(folio))
				lruvec_stat_mod_folio(folio,
						NR_FILE_THPS, nr);
		}

unlock:
		xas_unlock_irq(&xas);

		if (!xas_nomem(&xas, gfp))
			break;

		/*
		 * Lock has been dropped: start again with the original index
		 * and order (but now with the memory reserved by xas_nomem()).
		 */
		xas_set_order(&xas, index, forder);
	}

	if (xas_error(&xas))
		goto error;

	trace_mm_filemap_add_to_page_cache(folio);
	return 0;
error:
	folio->mapping = NULL;
	/* Leave folio->index set: truncation relies upon it */
	folio_put_refs(folio, nr);
	return xas_error(&xas);
}
