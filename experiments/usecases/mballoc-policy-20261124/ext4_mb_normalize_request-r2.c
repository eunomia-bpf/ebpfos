static noinline_for_stack void
ext4_mb_normalize_request(struct ext4_allocation_context *ac,
				struct ext4_allocation_request *ar)
{
	struct super_block *sb = ac->ac_sb;
	struct inode *inode = ac->ac_inode;
	struct ext4_sb_info *sbi;
	struct ext4_super_block *es;
	int bsbits, max;
	loff_t size, start_off, end;
	loff_t orig_size __maybe_unused;
	ext4_lblk_t start;
	projid_t projid;

	/* do normalize only data requests, metadata requests
	   do not need preallocation */
	if (!(ac->ac_flags & EXT4_MB_HINT_DATA))
		return;

	/* sometime caller may want exact blocks */
	if (unlikely(ac->ac_flags & EXT4_MB_HINT_GOAL_ONLY))
		return;

	/* caller may indicate that preallocation isn't
	 * required (it's a tail, for example) */
	if (ac->ac_flags & EXT4_MB_HINT_NOPREALLOC)
		return;

	if (ac->ac_flags & EXT4_MB_HINT_GROUP_ALLOC) {
		ext4_mb_normalize_group_request(ac);
		return ;
	}

	/*
	 * The allocator always supplies these.  Checking them once, and
	 * using the checked copies below, lets the verified tier accept
	 * every dereference; a missing one leaves the request unnormalized.
	 */
	if (unlikely(!sb || !inode))
		return;
	sbi = EXT4_SB(sb);
	if (unlikely(!sbi))
		return;
	es = sbi->s_es;
	if (unlikely(!es))
		return;

	bsbits = sb->s_blocksize_bits;

	/* first, let's learn actual file size
	 * given current request is allocated */
	size = extent_logical_end(sbi, &ac->ac_o_ex);
	size = size << bsbits;
	if (size < i_size_read(inode))
		size = i_size_read(inode);
	orig_size = size;

	/* max size of free chunks */
	max = 2 << bsbits;

#define NRL_CHECK_SIZE(req, size, max, chunk_size)	\
		(req <= (size) || max <= (chunk_size))

	/* first, try to predict filesize */
	start_off = 0;
	if (size <= SZ_1M) {
		/*
		 * For files up to 1MB, round up the preallocation size to
		 * the next power of two, with a minimum of 16KB.
		 */
		if (size <= (unsigned long)SZ_16K)
			size = SZ_16K;
		else
			size = roundup_pow_of_two(size);
	} else if (NRL_CHECK_SIZE(size, 4 * 1024 * 1024, max, 2 * 1024)) {
		start_off = ((loff_t)ac->ac_o_ex.fe_logical >>
						(21 - bsbits)) << 21;
		size = 2 * 1024 * 1024;
	} else if (NRL_CHECK_SIZE(size, 8 * 1024 * 1024, max, 4 * 1024)) {
		start_off = ((loff_t)ac->ac_o_ex.fe_logical >>
							(22 - bsbits)) << 22;
		size = 4 * 1024 * 1024;
	} else if (NRL_CHECK_SIZE(EXT4_C2B(sbi, ac->ac_o_ex.fe_len),
					(8<<20)>>bsbits, max, 8 * 1024)) {
		start_off = ((loff_t)ac->ac_o_ex.fe_logical >>
							(23 - bsbits)) << 23;
		size = 8 * 1024 * 1024;
	} else {
		start_off = (loff_t) ac->ac_o_ex.fe_logical << bsbits;
		size	  = (loff_t) EXT4_C2B(sbi,
					      ac->ac_o_ex.fe_len) << bsbits;
	}
	size = size >> bsbits;
	start = start_off >> bsbits;

	/*
	 * Per-file placement policy (eBPFOS mballoc-policy version).
	 *
	 * Publication of this version in a cgroup scope selects which callers
	 * run it; the inode's ext4 project ID selects the file class, so an
	 * administrator marks a directory once (chattr +P -p N) and every file
	 * created beneath it inherits the class.  Mainline mballoc never
	 * consults either key: it has only mount options and global sysfs
	 * tunables.
	 *
	 *  - project 1, relation files: the window grows to whole relation
	 *    units that start on a unit boundary.  The unit is 16 MiB rounded
	 *    up to a multiple of the filesystem stripe (s_stripe), so the goal
	 *    length is a stripe multiple and the regular allocator takes its
	 *    stripe-aligned scan.  A slowly growing relation then receives one
	 *    large contiguous preallocation instead of the 16 KiB..8 MiB
	 *    size-class windows.
	 *  - project 2, log files: the window is the whole 16 MiB segment
	 *    that contains the request, so one WAL segment maps to one
	 *    preallocation and never extends into the next segment.
	 *  - every other file keeps the original window.
	 *
	 * The new window always contains the original window, which contains
	 * the request; the clamps, neighbour trimming and preallocation
	 * overlap adjustment below are unchanged.
	 */
#define EXT4_MB_POLICY_RELATION_PROJID	1
#define EXT4_MB_POLICY_LOG_PROJID	2
	projid = __kprojid_val(EXT4_I(inode)->i_projid);
	if (projid == EXT4_MB_POLICY_RELATION_PROJID ||
	    projid == EXT4_MB_POLICY_LOG_PROJID) {
		ext4_lblk_t unit = SZ_16M >> bsbits;
		u64 window_end = (u64)start + size;

		if (projid == EXT4_MB_POLICY_RELATION_PROJID && sbi->s_stripe) {
			ext4_lblk_t stripe = EXT4_C2B(sbi, sbi->s_stripe);

			unit = ((unit + stripe - 1) / stripe) * stripe;
		}
		if (unit > sbi->s_blocks_per_group)
			unit = sbi->s_blocks_per_group;
		start -= start % unit;
		window_end = div_u64(window_end + unit - 1, unit) * unit;
		size = window_end - start;
	}

	/*
	 * For tiny groups (smaller than 8MB) the chosen allocation
	 * alignment may be larger than group size. Make sure the
	 * alignment does not move allocation to a different group which
	 * makes mballoc fail assertions later.
	 */
	start = max(start, rounddown(ac->ac_o_ex.fe_logical,
			(ext4_lblk_t)sbi->s_blocks_per_group));

	/* avoid unnecessary preallocation that may trigger assertions */
	if (start + size > EXT_MAX_BLOCKS)
		size = EXT_MAX_BLOCKS - start;

	/* don't cover already allocated blocks in selected range */
	if (ar->pleft && start <= ar->lleft) {
		size -= ar->lleft + 1 - start;
		start = ar->lleft + 1;
	}
	if (ar->pright && start + size - 1 >= ar->lright)
		size -= start + size - ar->lright;

	/*
	 * Trim allocation request for filesystems with artificially small
	 * groups.
	 */
	if (size > sbi->s_blocks_per_group)
		size = sbi->s_blocks_per_group;

	end = start + size;

	ext4_mb_pa_adjust_overlap(ac, &start, &end);

	size = end - start;

	/*
	 * In this function "start" and "size" are normalized for better
	 * alignment and length such that we could preallocate more blocks.
	 * This normalization is done such that original request of
	 * ac->ac_o_ex.fe_logical & fe_len should always lie within "start" and
	 * "size" boundaries.
	 * (Note fe_len can be relaxed since FS block allocation API does not
	 * provide gurantee on number of contiguous blocks allocation since that
	 * depends upon free space left, etc).
	 * In case of inode pa, later we use the allocated blocks
	 * [pa_pstart + fe_logical - pa_lstart, fe_len/size] from the preallocated
	 * range of goal/best blocks [start, size] to put it at the
	 * ac_o_ex.fe_logical extent of this inode.
	 * (See ext4_mb_use_inode_pa() for more details)
	 */
	if (start + size <= ac->ac_o_ex.fe_logical ||
			start > ac->ac_o_ex.fe_logical) {
		ext4_msg(sb, KERN_ERR,
			 "start %lu, size %lu, fe_logical %lu",
			 (unsigned long) start, (unsigned long) size,
			 (unsigned long) ac->ac_o_ex.fe_logical);
		BUG();
	}
	BUG_ON(size <= 0 || size > sbi->s_blocks_per_group);

	/* now prepare goal request */

	/* XXX: is it better to align blocks WRT to logical
	 * placement or satisfy big request as is */
	ac->ac_g_ex.fe_logical = start;
	ac->ac_g_ex.fe_len = EXT4_NUM_B2C(sbi, size);
	ac->ac_orig_goal_len = ac->ac_g_ex.fe_len;

	/* define goal start in order to merge */
	if (ar->pright && (ar->lright == (start + size)) &&
	    ar->pright >= size &&
	    ar->pright - size >= le32_to_cpu(es->s_first_data_block)) {
		/* merge to the right */
		ext4_get_group_no_and_offset(sb, ar->pright - size,
						&ac->ac_g_ex.fe_group,
						&ac->ac_g_ex.fe_start);
		ac->ac_flags |= EXT4_MB_HINT_TRY_GOAL;
	}
	if (ar->pleft && (ar->lleft + 1 == start) &&
	    ar->pleft + 1 < ext4_blocks_count(es)) {
		/* merge to the left */
		ext4_get_group_no_and_offset(sb, ar->pleft + 1,
						&ac->ac_g_ex.fe_group,
						&ac->ac_g_ex.fe_start);
		ac->ac_flags |= EXT4_MB_HINT_TRY_GOAL;
	}

	mb_debug(sb, "goal: %lld(was %lld) blocks at %u\n", size,
		 orig_size, start);
}
