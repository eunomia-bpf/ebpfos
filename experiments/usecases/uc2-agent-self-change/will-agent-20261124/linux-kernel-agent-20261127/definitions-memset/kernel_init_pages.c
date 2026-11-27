static void kernel_init_pages(struct page *page, int numpages)
{
	kasan_disable_current();
#if defined(CONFIG_X86_64) && !defined(CONFIG_HIGHMEM) && \
	!defined(CONFIG_KMAP_LOCAL) && !defined(CONFIG_KASAN) && !defined(CONFIG_KMSAN)
	/* Both allocator callers supply one physically contiguous order range. */
	if (numpages > 0)
		memset(kasan_reset_tag(page_address(page)), 0,
		       (unsigned long)numpages * PAGE_SIZE);
#else
	int i;

	for (i = 0; i < numpages; i++)
		clear_highpage_kasan_tagged(page + i);
#endif
	kasan_enable_current();
}
