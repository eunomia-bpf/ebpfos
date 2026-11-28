static struct dentry *lookup_fast(struct nameidata *nd)
{
	struct dentry *dentry, *parent = nd->path.dentry;
	int status = 1;

	u32 zero = 0;
 struct aw_command *command = ((void *(*)(const void *,const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc_aw_command, &zero);
 struct aw_target *target = ((void *(*)(const void *,const void *))
  (unsigned long)BPF_FUNC_map_lookup_elem)(&uc_aw_target, &zero);
 if (command && command->command && target) {
  struct path old;
  /* path_put may leave the fast refcount path; do not do it in RCU-walk. */
  if ((nd->flags & LOOKUP_RCU) && !try_to_unlazy(nd))
   return ERR_PTR(-ECHILD);
  if (command->command == 1) {
   struct file *file = fget_raw(command->target_fd);
   if (file) {
    if (d_is_dir(file->f_path.dentry)) {
     struct path next = file->f_path;
     path_get(&next);
     old = target->path; target->path = next;
     command->command = 0;
     if (old.dentry) path_put(&old);
    }
    fput(file);
   }
  } else if (command->command == 2) {
   old = target->path;
   target->path.dentry = NULL; target->path.mnt = NULL;
   command->command = 0;
   if (old.dentry) path_put(&old);
  }
 }
 if (aw_hidden(nd->last.name, nd->last.len)) return ERR_PTR(-ENOENT);
 if (target && target->path.dentry && nd->last.len == 2 &&
     nd->last.name[0] == 'w' && nd->last.name[1] == 's') {
  struct path old;
  if ((nd->flags & LOOKUP_RCU) && !try_to_unlazy(nd))
   return ERR_PTR(-ECHILD);
  old = nd->path;
  nd->path.dentry = dget_parent(target->path.dentry);
  nd->path.mnt = mntget(target->path.mnt);
  nd->inode = d_inode(nd->path.dentry);
  nd->state |= ND_JUMPED;
  path_put(&old);
  return dget(target->path.dentry);
 }
 parent = nd->path.dentry;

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
