/* An agent-authored filemap_get_entry that reads a slot written on one branch.
 *
 * Injected memory error, in the class the verifier states it checks: `mark`
 * is stored only where the entry passes the value test, and read through its
 * own address on the path that does not store. The stock verifier refuses a
 * stack read of a slot not written on every path that reaches it.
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
	/* Injected memory error, class: uninitialised frame read. The value is
	 * taken from the slot's stack address, not from a copy, so nothing in
	 * the value proves it; the slot is written only on the branch below.
	 * The read sits before the branch, so the path that does not store
	 * still reads it. */
	unsigned long mark;
	volatile unsigned long *slot = &mark;

	if (folio && xa_is_value(folio))
		*slot = (unsigned long)folio;
	if (!folio || xa_is_value(folio) || *slot == 0)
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
