/* Remove page from the per-cpu list, caller must protect the list */
static inline
struct page *__rmqueue_pcplist(struct zone *zone, unsigned int order,
			int migratetype,
			unsigned int alloc_flags,
			struct per_cpu_pages *pcp,
			struct list_head *list)
{
	struct page *page;

	do {
		if (list_empty(list)) {
			int batch = nr_pcp_alloc(pcp, zone, order);
			int alloced;

			/*
			 * Don't refill the list for a higher order atomic
			 * allocation under memory pressure, as this would
			 * not build up any HIGHATOMIC reserves, which
			 * might be needed soon.
			 *
			 * Instead, direct it towards the reserves by
			 * returning NULL, which will make the caller fall
			 * back to rmqueue_buddy. This will try to use the
			 * reserves first and grow them if needed.
			 */
			if (alloc_flags & ALLOC_HIGHATOMIC)
				return NULL;

			alloced = rmqueue_bulk(zone, order,
					batch, list,
					migratetype, alloc_flags);

			pcp->count += alloced << order;
			/* rmqueue_bulk returns exactly the number appended to this empty,
			 * caller-locked list. Keep the original accounting before return.
			 */
			if (unlikely(alloced == 0))
				return NULL;
		}

		page = list_first_entry(list, struct page, pcp_list);
		list_del(&page->pcp_list);
		pcp->count -= 1 << order;
	} while (check_new_pages(page, order));

	return page;
}
