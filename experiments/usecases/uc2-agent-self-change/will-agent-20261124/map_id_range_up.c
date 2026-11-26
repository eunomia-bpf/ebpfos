/* Single-extent ID mapping; preserve the original unsigned range predicates. */
u32 map_id_range_up(struct uid_gid_map *map, u32 id, u32 count)
{
	struct uid_gid_extent *extent;
	unsigned extents = map->nr_extents;

	smp_rmb();

	if (extents == 1) {
		u32 first = map->extent[0].lower_first;
		u32 last = first + map->extent[0].count - 1;
		u32 id2 = id + count - 1;

		if (id >= first && id <= last &&
		    (id2 >= first && id2 <= last))
			return (id - first) + map->extent[0].first;
		return (u32)-1;
	}

	if (extents <= UID_GID_MAP_MAX_BASE_EXTENTS)
		extent = map_id_range_up_base(extents, map, id, count);
	else
		extent = map_id_range_up_max(extents, map, id, count);

	if (extent)
		id = (id - extent->lower_first) + extent->first;
	else
		id = (u32)-1;

	return id;
}
