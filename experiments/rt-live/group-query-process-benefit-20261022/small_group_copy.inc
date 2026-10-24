/* Included inside Linux groups_to_user after count and user_ns are read.
 * Preserve each ID conversion and ordered user store, including first fault.
 * Other list lengths continue through the original loop below this block.
 */
if (count == RT_GROUP_COPY_COUNT) {
#pragma clang loop unroll(full)
	for (i = 0; i < RT_GROUP_COPY_COUNT; ++i) {
		gid_t gid = from_kgid_munged(user_ns, group_info->gid[i]);
		if (put_user(gid, grouplist + i))
			return -EFAULT;
	}
	return 0;
}
