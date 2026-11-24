int vfs_getattr_nosec(const struct path *path, struct kstat *stat,
		      u32 request_mask, unsigned int query_flags)
{
	struct mnt_idmap *idmap;
	struct inode *inode = d_backing_inode(path->dentry);
	u32 result_mask = STATX_BASIC_STATS;
	u64 attributes = 0;

	memset(stat, 0, sizeof(*stat));
	query_flags &= AT_STATX_SYNC_TYPE;
	if (inode->i_sb->s_flags & SB_NOATIME)
		result_mask &= ~STATX_ATIME;
	if (IS_AUTOMOUNT(inode))
		attributes |= STATX_ATTR_AUTOMOUNT;
	if (IS_DAX(inode))
		attributes |= STATX_ATTR_DAX;
	stat->result_mask = result_mask;
	stat->attributes = attributes;
	stat->attributes_mask = STATX_ATTR_AUTOMOUNT | STATX_ATTR_DAX;

	idmap = mnt_idmap(path->mnt);
	if (inode->i_op->getattr) {
		int ret = inode->i_op->getattr(idmap, path, stat, request_mask,
					     query_flags);
		if (ret)
			return ret;
	} else {
		generic_fillattr(idmap, request_mask, inode, stat);
	}
	if (S_ISBLK(stat->mode))
		bdev_statx(path, stat, request_mask);
	return 0;
}
