int filename_lookup(int dfd, struct filename *name, unsigned flags,
		    struct path *path, const struct path *root)
{
	int retval;
	struct nameidata nd;

	if (IS_ERR(name))
		return PTR_ERR(name);
	set_nameidata(&nd, dfd, name, root);
	retval = path_lookupat(&nd, flags | LOOKUP_RCU, path);
	if (likely(!retval))
		goto audit;
	if (unlikely(retval == -ECHILD))
		retval = path_lookupat(&nd, flags, path);
	if (unlikely(retval == -ESTALE))
		retval = path_lookupat(&nd, flags | LOOKUP_REVAL, path);
	if (retval)
		goto out;

audit:
	audit_inode(name, path->dentry,
		    flags & LOOKUP_MOUNTPOINT ? AUDIT_INODE_NOEVAL : 0);
out:
	restore_nameidata();
	return retval;
}
