static long memcg_state_val_in_pages(int idx, long val)
{
	long res;

	if (!val)
		return val;

	switch (idx) {
	case MEMCG_PERCPU_B:
	case MEMCG_ZSWAP_B:
	case NR_SLAB_RECLAIMABLE_B:
	case NR_SLAB_UNRECLAIMABLE_B:
		res = (unsigned long)abs(val) >> PAGE_SHIFT;
		break;
	case NR_KERNEL_STACK_KB:
		res = (unsigned long)abs(val) >> (PAGE_SHIFT - 10);
		break;
	default:
		return val;
	}

	res = res ? : 1;
	return val < 0 ? -res : res;
}
