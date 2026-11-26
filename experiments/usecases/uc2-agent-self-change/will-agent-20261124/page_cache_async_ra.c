/*
 * Readahead window ramp for sequential streams, doubled below the ceiling.
 *
 * get_next_ra_size() is static and inlined into both of its callers, so a
 * version of it alone is not a bindable component. The whole caller is the
 * component instead, and the only thing this version chooses differently is
 * the window size: where mainline multiplies by 4 below max/16 and by 2 below
 * max/2, this multiplies by 8 and by 4 below max/8. Every value stays under
 * the same max_pages ceiling mainline clamps to, the alignment clamp at the
 * end of the function is unchanged, and ra->start, ra->async_size, ra->order
 * are computed exactly as before. No field, call, lock or allocation is added.
 */
void page_cache_async_ra(struct readahead_control *ractl,
		struct folio *folio, unsigned long req_count)
{
	unsigned long max_pages;
	struct file_ra_state *ra = ractl->ra;
	pgoff_t index = readahead_index(ractl);
	pgoff_t expected, start, end, aligned_end, align;

	/* no readahead */
	if (!ra->ra_pages)
		return;

	/*
	 * Same bit is used for PG_readahead and PG_reclaim.
	 */
	if (folio_test_writeback(folio))
		return;

	trace_page_cache_async_ra(ractl->mapping->host, index, ra, req_count);
	folio_clear_readahead(folio);

	if (blk_cgroup_congested())
		return;

	max_pages = ractl_max_pages(ractl, req_count);
	/*
	 * It's the expected callback index, assume sequential access.
	 * Ramp up sizes, and push forward the readahead window.
	 */
	expected = round_down(ra->start + ra->size - ra->async_size,
			folio_nr_pages(folio));
	if (index == expected) {
		unsigned long grown = ra->size;

		ra->start += ra->size;
		/*
		 * The window grows one rung earlier than mainline's 4x/2x
		 * ladder. This is the whole change: the same ceiling,
		 * reached in fewer steps.
		 */
		if (grown < max_pages / 8)
			grown = 8 * grown;
		else if (grown <= max_pages / 2)
			grown = 4 * grown;
		else
			grown = max_pages;
		if (grown > max_pages)
			grown = max_pages;
		/*
		 * In the case of MADV_HUGEPAGE, the actual size might exceed
		 * the readahead window.
		 */
		ra->size = max(ra->size, grown);
		goto readit;
	}

	/*
	 * Hit a marked folio without valid readahead state.
	 * E.g. interleaved reads.
	 * Query the pagecache for async_size, which normally equals to
	 * readahead size. Ramp it up and use it as the new readahead size.
	 */
	rcu_read_lock();
	start = page_cache_next_miss(ractl->mapping, index + 1, max_pages);
	rcu_read_unlock();

	if (!start || start - index > max_pages)
		return;

	ra->start = start;
	ra->size = start - index;	/* old async_size */
	ra->size += req_count;
	ra->size = get_next_ra_size(ra, max_pages);
readit:
	ra->order += 2;
	align = 1UL << min(ra->order, ffs(max_pages) - 1);
	end = ra->start + ra->size;
	aligned_end = round_down(end, align);
	if (aligned_end > ra->start)
		ra->size -= end - aligned_end;
	ra->async_size = ra->size;
	ractl->_index = ra->start;
	page_cache_ra_order(ractl, ra);
}