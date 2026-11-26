/*
 * Initial readahead window for a stream that starts cold, one rung larger.
 *
 * get_init_ra_size() is static and inlined into both of its callers, so a
 * version of it alone is not a bindable component. The whole caller is the
 * component instead, and the only thing it chooses differently is the first
 * window: where mainline multiplies the rounded-up request by 4 below max/32
 * and by 2 below max/4, this multiplies by 8 below max/32 and by 4 below
 * max/8. The result never exceeds max_pages, which is the same ceiling
 * mainline clamps to, and ra->async_size is then derived from the chosen
 * size exactly as before. ra->start, ra->order, the forced/random paths, the
 * contig_count branch and the alignment step are the original text. No field,
 * call, lock or allocation is added.
 */
void page_cache_sync_ra(struct readahead_control *ractl,
		unsigned long req_count)
{
	pgoff_t index = readahead_index(ractl);
	bool do_forced_ra = ractl->file && (ractl->file->f_mode & FMODE_RANDOM);
	struct file_ra_state *ra = ractl->ra;
	unsigned long max_pages, contig_count;
	pgoff_t prev_index, miss;

	trace_page_cache_sync_ra(ractl->mapping->host, index, ra, req_count);
	/*
	 * Even if readahead is disabled, issue this request as readahead
	 * as we'll need it to satisfy the requested range. The forced
	 * readahead will do the right thing and limit the read to just the
	 * requested range, which we'll set to 1 page for this case.
	 */
	if (!ra->ra_pages || blk_cgroup_congested()) {
		if (!ractl->file)
			return;
		req_count = 1;
		do_forced_ra = true;
	}

	/* be dumb */
	if (do_forced_ra) {
		force_page_cache_ra(ractl, req_count);
		return;
	}

	max_pages = ractl_max_pages(ractl, req_count);
	prev_index = (unsigned long long)ra->prev_pos >> PAGE_SHIFT;
	/*
	 * A start of file, oversized read, or sequential cache miss:
	 * trivial case: (index - prev_index) == 1
	 * unaligned reads: (index - prev_index) == 0
	 */
	if (!index || req_count > max_pages || index - prev_index <= 1UL) {
		unsigned long newsize = roundup_pow_of_two(req_count);

		/*
		 * The whole change: the first window is one rung larger
		 * than mainline's, under the same ceiling.
		 */
		if (newsize <= max_pages / 32)
			newsize = newsize * 8;
		else if (newsize <= max_pages / 8)
			newsize = newsize * 4;
		else
			newsize = max_pages;
		if (newsize > max_pages)
			newsize = max_pages;
		ra->start = index;
		ra->size = newsize;
		ra->async_size = ra->size > req_count ? ra->size - req_count :
							ra->size >> 1;
		goto readit;
	}

	/*
	 * Query the page cache and look for the traces(cached history pages)
	 * that a sequential stream would leave behind.
	 */
	rcu_read_lock();
	miss = page_cache_prev_miss(ractl->mapping, index - 1, max_pages);
	rcu_read_unlock();
	contig_count = index - miss - 1;
	/*
	 * Standalone, small random read. Read as is, and do not pollute the
	 * readahead state.
	 */
	if (contig_count <= req_count) {
		do_page_cache_ra(ractl, req_count, 0);
		return;
	}
	/*
	 * File cached from the beginning:
	 * it is a strong indication of long-run stream (or whole-file-read)
	 */
	if (miss == ULONG_MAX)
		contig_count *= 2;
	ra->start = index;
	ra->size = min(contig_count + req_count, max_pages);
	ra->async_size = 1;
readit:
	ra->order = 0;
	ractl->_index = ra->start;
	page_cache_ra_order(ractl, ra);
}