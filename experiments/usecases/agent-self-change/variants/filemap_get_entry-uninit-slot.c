/* An agent-authored filemap_get_entry that reads a slot before its only store.
 *
 * Injected memory error, in the class the verifier states it checks: the
 * load of `mark` precedes the store to it on the path that reaches it, and
 * the slot is chosen at a branch the verifier explores both ways. The stock
 * verifier refuses a stack read of a slot not yet written.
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
	/* Injected memory error, class: uninitialised frame read. The load
	 * happens before the only store to the slot, and the pointer used is
	 * chosen by the entry's own test, so the optimizer can not drop the
	 * load and the verifier sees a read of a slot written later. */
	unsigned long mark, other = 0;
	unsigned long *slot = (folio && xa_is_value(folio)) ? &other : &mark;
	unsigned long before = *slot;

	if (folio && xa_is_value(folio))
		mark = (unsigned long)folio;
	if (!folio || xa_is_value(folio) || before == 0x5a5a5a5a)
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
