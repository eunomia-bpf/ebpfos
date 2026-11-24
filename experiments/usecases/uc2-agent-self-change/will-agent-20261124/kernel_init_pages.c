static void kernel_init_pages(struct page *page, int numpages)
{
	int i = 0;

	/* Preserve page order and the original KASAN disable/enable interval. */
	kasan_disable_current();
	for (; numpages - i >= 4; i += 4) {
		clear_highpage_kasan_tagged(page + i);
		clear_highpage_kasan_tagged(page + i + 1);
		clear_highpage_kasan_tagged(page + i + 2);
		clear_highpage_kasan_tagged(page + i + 3);
	}
	for (; i < numpages; i++)
		clear_highpage_kasan_tagged(page + i);
	kasan_enable_current();
}
