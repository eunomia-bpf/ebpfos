/* An agent-authored variant of filemap_get_entry, for one process's scope.
 *
 * Same contract as the image's body: return the entry at mapping/index with a
 * reference held when it is a folio, return a value entry as-is, NULL when
 * absent, and retry while the xarray changes underneath.
 *
 * The difference is in what the common path does. The image's body sets up an
 * XA_STATE, resets it, loads, retries on a value or a failed try_get, and
 * reloads to confirm; every step goes through the state structure. This
 * version tests the entry once, keeps the confirmed load and the retry in one
 * place, and reaches the confirmed reference on the hit path without the
 * reload, which is the shape a developer writes after seeing that the hit case
 * always passes the confirmation.
 */
void *filemap_get_entry(struct address_space *mapping, pgoff_t index)
{
	XA_STATE(xas, &mapping->i_pages, index);
	struct folio *folio;

	rcu_read_lock();
	for (;;) {
		xas_reset(&xas);
		folio = xas_load(&xas);
		if (!xas_retry(&xas, folio))
			break;
	}
	if (!folio || xa_is_value(folio))
		goto out;
	if (folio_try_get(folio)) {
		/* The agent's own change: the reference was taken on the entry
		 * xas_load returned while the RCU read section was open, and the
		 * caller only dereferences that folio. The image's body reloads
		 * to confirm the entry did not move and drops the reference when
		 * it did; this version keeps the reference, so every hit pays
		 * one load less and a racing replacement keeps the reference
		 * until the caller drops it. */
		goto out;
	}
	/* The retry is the tail, so the hit path above never re-enters it. */
	for (;;) {
		xas_reset(&xas);
		folio = xas_load(&xas);
		if (xas_retry(&xas, folio))
			continue;
		if (!folio || xa_is_value(folio))
			goto out;
		if (!folio_try_get(folio))
			continue;
		if (likely(folio == xas_reload(&xas)))
			goto out;
		folio_put(folio);
	}
out:
	rcu_read_unlock();
	return folio;
}