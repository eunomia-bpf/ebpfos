/*
 * Copies of ext4_mb_pa_assert_overlap and ext4_mb_pa_adjust_overlap that take
 * the inode and sb info the caller has already checked, so the verified tier
 * sees no unchecked reload of ac->ac_inode or ac->ac_sb.  Bodies unchanged.
 */
static __always_inline void
ext4_mb_policy_assert_overlap(struct ext4_allocation_context *ac,
			  struct inode *inode, struct ext4_sb_info *sbi,
			  ext4_lblk_t start, loff_t end)
{
	struct ext4_inode_info *ei = EXT4_I(inode);
	struct ext4_prealloc_space *tmp_pa;
	ext4_lblk_t tmp_pa_start;
	loff_t tmp_pa_end;
	struct rb_node *iter;

	read_lock(&ei->i_prealloc_lock);
	for (iter = ei->i_prealloc_node.rb_node; iter;
	     iter = ext4_mb_pa_rb_next_iter(start, tmp_pa_start, iter)) {
		tmp_pa = rb_entry(iter, struct ext4_prealloc_space,
				  pa_node.inode_node);
		tmp_pa_start = tmp_pa->pa_lstart;
		tmp_pa_end = pa_logical_end(sbi, tmp_pa);

		spin_lock(&tmp_pa->pa_lock);
		if (tmp_pa->pa_deleted == 0)
			BUG_ON(!(start >= tmp_pa_end || end <= tmp_pa_start));
		spin_unlock(&tmp_pa->pa_lock);
	}
	read_unlock(&ei->i_prealloc_lock);
}


static __always_inline void
ext4_mb_policy_adjust_overlap(struct ext4_allocation_context *ac,
			  struct inode *inode, struct ext4_sb_info *sbi,
			  ext4_lblk_t *start, loff_t *end)
{
	struct ext4_inode_info *ei = EXT4_I(inode);
	struct ext4_prealloc_space *tmp_pa = NULL, *left_pa = NULL, *right_pa = NULL;
	struct rb_node *iter;
	ext4_lblk_t new_start, tmp_pa_start, right_pa_start = -1;
	loff_t new_end, tmp_pa_end, left_pa_end = -1;

	new_start = *start;
	new_end = *end;

	/*
	 * Adjust the normalized range so that it doesn't overlap with any
	 * existing preallocated blocks(PAs). Make sure to hold the rbtree lock
	 * so it doesn't change underneath us.
	 */
	read_lock(&ei->i_prealloc_lock);

	/* Step 1: find any one immediate neighboring PA of the normalized range */
	for (iter = ei->i_prealloc_node.rb_node; iter;
	     iter = ext4_mb_pa_rb_next_iter(ac->ac_o_ex.fe_logical,
					    tmp_pa_start, iter)) {
		tmp_pa = rb_entry(iter, struct ext4_prealloc_space,
				  pa_node.inode_node);
		tmp_pa_start = tmp_pa->pa_lstart;
		tmp_pa_end = pa_logical_end(sbi, tmp_pa);

		/* PA must not overlap original request */
		spin_lock(&tmp_pa->pa_lock);
		if (tmp_pa->pa_deleted == 0)
			BUG_ON(!(ac->ac_o_ex.fe_logical >= tmp_pa_end ||
				 ac->ac_o_ex.fe_logical < tmp_pa_start));
		spin_unlock(&tmp_pa->pa_lock);
	}

	/*
	 * Step 2: check if the found PA is left or right neighbor and
	 * get the other neighbor
	 */
	if (tmp_pa) {
		if (tmp_pa->pa_lstart < ac->ac_o_ex.fe_logical) {
			struct rb_node *tmp;

			left_pa = tmp_pa;
			tmp = rb_next(&left_pa->pa_node.inode_node);
			if (tmp) {
				right_pa = rb_entry(tmp,
						    struct ext4_prealloc_space,
						    pa_node.inode_node);
			}
		} else {
			struct rb_node *tmp;

			right_pa = tmp_pa;
			tmp = rb_prev(&right_pa->pa_node.inode_node);
			if (tmp) {
				left_pa = rb_entry(tmp,
						   struct ext4_prealloc_space,
						   pa_node.inode_node);
			}
		}
	}

	/* Step 3: get the non deleted neighbors */
	if (left_pa) {
		for (iter = &left_pa->pa_node.inode_node;;
		     iter = rb_prev(iter)) {
			if (!iter) {
				left_pa = NULL;
				break;
			}

			tmp_pa = rb_entry(iter, struct ext4_prealloc_space,
					  pa_node.inode_node);
			left_pa = tmp_pa;
			spin_lock(&tmp_pa->pa_lock);
			if (tmp_pa->pa_deleted == 0) {
				spin_unlock(&tmp_pa->pa_lock);
				break;
			}
			spin_unlock(&tmp_pa->pa_lock);
		}
	}

	if (right_pa) {
		for (iter = &right_pa->pa_node.inode_node;;
		     iter = rb_next(iter)) {
			if (!iter) {
				right_pa = NULL;
				break;
			}

			tmp_pa = rb_entry(iter, struct ext4_prealloc_space,
					  pa_node.inode_node);
			right_pa = tmp_pa;
			spin_lock(&tmp_pa->pa_lock);
			if (tmp_pa->pa_deleted == 0) {
				spin_unlock(&tmp_pa->pa_lock);
				break;
			}
			spin_unlock(&tmp_pa->pa_lock);
		}
	}

	if (left_pa) {
		left_pa_end = pa_logical_end(sbi, left_pa);
		BUG_ON(left_pa_end > ac->ac_o_ex.fe_logical);
	}

	if (right_pa) {
		right_pa_start = right_pa->pa_lstart;
		BUG_ON(right_pa_start <= ac->ac_o_ex.fe_logical);
	}

	/* Step 4: trim our normalized range to not overlap with the neighbors */
	if (left_pa) {
		if (left_pa_end > new_start)
			new_start = left_pa_end;
	}

	if (right_pa) {
		if (right_pa_start < new_end)
			new_end = right_pa_start;
	}
	read_unlock(&ei->i_prealloc_lock);

	/* XXX: extra loop to check we really don't overlap preallocations */
	ext4_mb_policy_assert_overlap(ac, inode, sbi, new_start, new_end);

	*start = new_start;
	*end = new_end;
}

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
	unsigned long policy_flags;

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

	if (ac->ac_flags & EXT4_MB_HINT_GROUP_ALLOC) {
		/* ext4_mb_normalize_group_request with the checked sb info */
		BUG_ON(ac->ac_lg == NULL);
		ac->ac_g_ex.fe_len = sbi->s_mb_group_prealloc;
		mb_debug(sb, "goal %u blocks for locality group\n",
			 ac->ac_g_ex.fe_len);
		return ;
	}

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
	 * run it; two inheritable inode flags select the file class, so an
	 * administrator marks a directory once and every file created beneath
	 * it inherits the class.  The flags are EXT4_NODUMP_FL for relation
	 * files and EXT4_UNRM_FL for log files: ext4 carries both from a
	 * directory to new files (EXT4_FL_INHERITED) and attaches kernel
	 * behaviour to neither, and both work on kernels built without
	 * CONFIG_QUOTA, where project IDs stay unavailable (r3 used project
	 * IDs).  Mainline mballoc consults only mount options and global sysfs
	 * tunables.
	 *
	 *  - EXT4_NODUMP_FL, relation files: the window grows to whole relation
	 *    units that start on a unit boundary.  The unit is 16 MiB rounded
	 *    up to a multiple of the filesystem stripe (s_stripe), so the goal
	 *    length is a stripe multiple and the regular allocator takes its
	 *    stripe-aligned scan.  A slowly growing relation then receives one
	 *    large contiguous preallocation instead of the 16 KiB..8 MiB
	 *    size-class windows.
	 *  - EXT4_UNRM_FL, log files: the window is the whole 16 MiB segment
	 *    that contains the request, so one WAL segment maps to one
	 *    preallocation and never extends into the next segment.
	 *  - every other file keeps the original window.
	 *
	 * The new window always contains the original window, which contains
	 * the request; the clamps, neighbour trimming and preallocation
	 * overlap adjustment below are unchanged.
	 */
#define EXT4_MB_POLICY_RELATION_FL	EXT4_NODUMP_FL
#define EXT4_MB_POLICY_LOG_FL		EXT4_UNRM_FL
	policy_flags = EXT4_I(inode)->i_flags &
		       (EXT4_MB_POLICY_RELATION_FL | EXT4_MB_POLICY_LOG_FL);
	if (policy_flags) {
		ext4_lblk_t unit = SZ_16M >> bsbits;
		u64 window_end = (u64)start + size;

		if ((policy_flags & EXT4_MB_POLICY_RELATION_FL) && sbi->s_stripe) {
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

	ext4_mb_policy_adjust_overlap(ac, inode, sbi, &start, &end);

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
