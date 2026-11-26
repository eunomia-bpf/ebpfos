u32 map_id_range_up(struct uid_gid_map *map, u32 id, u32 count)
{
	unsigned extents = map->nr_extents;
	struct uid_gid_extent *extent;

	smp_rmb();

	if (extents == 1) {
		u32 first = map->extent[0].lower_first;
		u32 last = first + map->extent[0].count - 1;

		if (id < first || id > last)
			return (u32)-1;
		if (count != 1) {
			u32 id2 = id + count - 1;

			if (id2 < first || id2 > last)
				return (u32)-1;
		}
		return (id - first) + map->extent[0].first;
	}

	if (extents <= UID_GID_MAP_MAX_BASE_EXTENTS) {
		extent = map_id_range_up_base(extents, map, id, count);
	} else {
		struct uid_gid_extent *base = map->reverse;
		size_t num = extents;
		u32 id2 = id + count - 1;

		extent = NULL;
		/* Original bsearch pivot and cmp_map_id logic, without a callback. */
		while (num > 0) {
			struct uid_gid_extent *pivot = base + (num >> 1);
			u32 first = pivot->lower_first;
			u32 last = first + pivot->count - 1;

			if (id >= first && id <= last &&
			    (id2 >= first && id2 <= last)) {
				extent = pivot;
				break;
			}
			if (!(id < first || id2 < first)) {
				base = pivot + 1;
				num--;
			}
			num >>= 1;
		}
	}

	if (extent)
		id = (id - extent->lower_first) + extent->first;
	else
		id = (u32)-1;

	return id;
}
