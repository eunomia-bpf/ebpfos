bool atime_needs_update(const struct path *path, struct inode *inode)
{
	struct vfsmount *mnt = path->mnt;
	struct timespec64 now, atime;

	if (inode->i_flags & S_NOATIME)
		return false;
	if (mnt->mnt_flags & MNT_NOATIME)
		return false;
	if (IS_NOATIME(inode))
		return false;
	if (S_ISDIR(inode->i_mode) &&
	    ((inode->i_sb->s_flags & SB_NODIRATIME) ||
	     (mnt->mnt_flags & MNT_NODIRATIME)))
		return false;
	if (HAS_UNMAPPED_ID(mnt_idmap(mnt), inode))
		return false;

	now = current_time(inode);
	if (!relatime_need_update(mnt, inode, now))
		return false;
	atime = inode_get_atime(inode);
	return !timespec64_equal(&atime, &now);
}
