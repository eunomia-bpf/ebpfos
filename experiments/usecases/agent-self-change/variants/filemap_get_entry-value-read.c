/* An agent-authored filemap_get_entry whose frame read is not proved.
 *
 * Injected memory error for case study 2's second half. One change from the
 * agent's own variant above: the xarray's value-entry test is dropped, so a
 * value entry (an index or an internal mark, not a pointer) reaches the
 * code that treats the entry as a folio. `xa_is_value` is the proof that the
 * slot holds a pointer; without it the read is of a value that is an
 * integer, which is the shape a verifier can refuse before the body runs.
 */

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
repeat:
	xas_reset(&xas);
	folio = xas_load(&xas);
	if (xas_retry(&xas, folio))
		goto repeat;
	/* Injected memory error: the value-entry test is dropped, so a value
	 * entry (an index or an internal mark) is used where a folio pointer is
	 * assumed. The read is of memory the caller owns, from a slot whose
	 * contents the caller never proved are a folio. */
	if (!folio)
		goto out;

	/* The agent's own change: confirm the entry once, before the reference,
	 * instead of after it. The image takes the reference and then reloads to
	 * check the entry did not move, dropping the reference when it did; this
	 * version reloads first, so a moved entry costs a retry and no reference
	 * pair at all. Every path keeps its own load and its own test. */
	if (unlikely(folio != xas_reload(&xas)))
		goto repeat;
	if (!folio_try_get(folio))
		goto repeat;
out:
	rcu_read_unlock();

	return folio;
}
