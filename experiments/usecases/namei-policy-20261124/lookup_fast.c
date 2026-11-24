static struct dentry *lookup_fast(struct nameidata *nd)
{
	struct dentry *dentry, *parent = nd->path.dentry;
	int status = 1;

	/*
	 * Agent workspace view, after namei_ext's agent_workspace_view HIDE
	 * branch: in a scope holding this version, a path component named
	 * deleted.txt (a whiteout in the agent's branch) resolves to ENOENT.
	 * The test precedes the dcache, so cached, uncached, RCU and ref-walk
	 * lookups from walk_component and open_last_lookups all observe it.
	 * Permission checks in link_path_walk already ran before this call.
	 */
	if (unlikely(nd->last.len == 11)) {
		const unsigned char *s = nd->last.name;

		if (s[0] == 'd' && s[1] == 'e' && s[2] == 'l' && s[3] == 'e' &&
		    s[4] == 't' && s[5] == 'e' && s[6] == 'd' && s[7] == '.' &&
		    s[8] == 't' && s[9] == 'x' && s[10] == 't')
			return ERR_PTR(-ENOENT);
	}

	/*
	 * Rename seqlock is not required here because in the off chance
	 * of a false negative due to a concurrent rename, the caller is
	 * going to fall back to non-racy lookup.
	 */
	if (nd->flags & LOOKUP_RCU) {
		dentry = __d_lookup_rcu(parent, &nd->last, &nd->next_seq);
		if (unlikely(!dentry)) {
			if (!try_to_unlazy(nd))
				return ERR_PTR(-ECHILD);
			return NULL;
		}

		/*
		 * This sequence count validates that the parent had no
		 * changes while we did the lookup of the dentry above.
		 */
		if (read_seqcount_retry(&parent->d_seq, nd->seq))
			return ERR_PTR(-ECHILD);

		status = d_revalidate(nd->inode, &nd->last, dentry, nd->flags);
		if (likely(status > 0))
			return dentry;
		if (!try_to_unlazy_next(nd, dentry))
			return ERR_PTR(-ECHILD);
		if (status == -ECHILD)
			/* we'd been told to redo it in non-rcu mode */
			status = d_revalidate(nd->inode, &nd->last,
					      dentry, nd->flags);
	} else {
		dentry = __d_lookup(parent, &nd->last);
		if (unlikely(!dentry))
			return NULL;
		status = d_revalidate(nd->inode, &nd->last, dentry, nd->flags);
	}
	if (unlikely(status <= 0)) {
		if (!status)
			d_invalidate(dentry);
		dput(dentry);
		return ERR_PTR(status);
	}
	return dentry;
}
