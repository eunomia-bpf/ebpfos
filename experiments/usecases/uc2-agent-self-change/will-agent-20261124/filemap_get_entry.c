void *filemap_get_entry(struct address_space *mapping, pgoff_t index)
{
	XA_STATE(xas, &mapping->i_pages, index);
	struct folio *folio;

	rcu_read_lock();
	for (;;) {
		/* XA_STATE already starts in the state established by xas_reset. */
		folio = xas_load(&xas);
		if (xas_retry(&xas, folio))
			goto retry;
		if (!folio || xa_is_value(folio))
			break;
		if (!folio_try_get(folio))
			goto retry;
		if (likely(folio == xas_reload(&xas)))
			break;
		folio_put(folio);
retry:
		xas_reset(&xas);
	}
	rcu_read_unlock();
	return folio;
}
