static void kernel_init_pages(struct page *page, int numpages)
{
	kasan_disable_current();
#if defined(CONFIG_X86_64) && !defined(CONFIG_HIGHMEM) && \
	!defined(CONFIG_KMAP_LOCAL) && !defined(CONFIG_KASAN) && !defined(CONFIG_KMSAN)
	/* Legal allocator ranges are contiguous, direct mapped and page aligned. */
	if (numpages > 0) {
		volatile u64 *cursor = kasan_reset_tag(page_address(page));
		unsigned long groups = (unsigned long)numpages *
			(PAGE_SIZE / (8 * sizeof(*cursor)));

		do {
			cursor[0] = 0;
			cursor[1] = 0;
			cursor[2] = 0;
			cursor[3] = 0;
			cursor[4] = 0;
			cursor[5] = 0;
			cursor[6] = 0;
			cursor[7] = 0;
			cursor += 8;
		} while (--groups);
	}
#else
	int i;

	for (i = 0; i < numpages; i++)
		clear_highpage_kasan_tagged(page + i);
#endif
	kasan_enable_current();
}
