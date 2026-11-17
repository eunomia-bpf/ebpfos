/* An agent-authored filemap_get_entry whose logic error stays in its scope.
 *
 * Injected logic error for case study 2's second half. One change from the
 * agent's own variant above: the confirmation re-reads the slot instead of
 * reloading the entry the xarray handed back, so an entry that moved between
 * the load and the confirmation is accepted as confirmed.
 *
 * The variant is published for the agent's own cgroup, so the peer's reads
 * still run the image's body: what a phase measures is that the difference
 * stays in the agent's scope.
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
	if (!folio || xa_is_value(folio))
		goto out;

	/* The agent's own change: confirm the entry once, before the reference,
	 * instead of after it. The image takes the reference and then reloads to
	 * check the entry did not move, dropping the reference when it did; this
	 * version reloads first, so a moved entry costs a retry and no reference
	 * pair at all. Every path keeps its own load and its own test. */
	/* Injected logic error: the confirmation compares the entry with itself
	 * on a re-read, so a moved entry is treated as confirmed. Only entries
	 * the agent's own cgroup reads take this path. */
	if (unlikely(folio != xas_load(&xas)))
		goto repeat;
	if (!folio_try_get(folio))
		goto repeat;
out:
	rcu_read_unlock();

	return folio;
}
