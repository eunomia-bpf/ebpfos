/* Upstream 55a0c9100064 ("vfs: preserve subsecond timestamps at filesystem
 * time limits"), merged 2026-11-05, after v7.1.8. The frozen image c6426300d8
 * still clears tv_nsec whenever the clamped seconds equal either filesystem
 * limit, so a timestamp exactly at s_time_max/s_time_min loses its fraction
 * even though the filesystem can store it. Everything else is the frozen body. */
struct timespec64 timestamp_truncate(struct timespec64 t, struct inode *inode)
{
	struct super_block *sb = inode->i_sb;
	unsigned int gran = sb->s_time_gran;
	time64_t seconds = t.tv_sec;

	t.tv_sec = clamp(t.tv_sec, sb->s_time_min, sb->s_time_max);
	if (unlikely(t.tv_sec != seconds))
		t.tv_nsec = 0;

	/* Avoid division in the common cases 1 ns and 1 s. */
	if (gran == 1)
		; /* nothing */
	else if (gran == NSEC_PER_SEC)
		t.tv_nsec = 0;
	else if (gran > 1 && gran < NSEC_PER_SEC)
		t.tv_nsec -= t.tv_nsec % gran;
	else
		WARN(1, "invalid file time granularity: %u", gran);
	return t;
}
