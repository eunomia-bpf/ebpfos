struct timespec64 current_time(struct inode *inode)
{
	struct timespec64 now;
	u32 cns;

	ktime_get_coarse_real_ts64_mg(&now);

	if (!is_mgtime(inode))
		goto out;

	cns = smp_load_acquire(&inode->i_ctime_nsec);
	if ((cns ^ (u32)now.tv_nsec) == I_CTIME_QUERIED)
		ktime_get_real_ts64(&now);
out:
	return timestamp_truncate(now, inode);
}
