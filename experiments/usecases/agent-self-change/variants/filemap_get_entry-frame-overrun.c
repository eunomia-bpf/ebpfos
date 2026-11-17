/* An agent-authored filemap_get_entry whose frame exceeds the stack the
 * verifier grants.
 *
 * Injected memory error, in the class the verifier states it checks: with
 * CONFIG_BPF_STACK_SHIFT = 13 the budget is 8 KiB, and this body's own frame
 * plus an 8,704-byte array is more than that.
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
	if (!folio || xa_is_value(folio)) {
		/* Injected frame growth: a local array larger than the configu-
		 * red 8 KiB frame (CONFIG_BPF_STACK_SHIFT = 13), so the frame the
		 * verifier sizes exceeds the stack it grants. */
		unsigned char pad[8704];
		unsigned long i, sum = 0;

		for (i = 0; i < sizeof(pad); i += 512)
			pad[i] = (unsigned char)i;
		for (i = 0; i < sizeof(pad); i += 512)
			sum += pad[i];
		volatile unsigned long touch = sum;

		(void)touch;
		goto out;
	}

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
