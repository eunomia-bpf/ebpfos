void lruvec_stat_mod_folio(struct folio *folio, enum node_stat_item idx,
			 int val)
{
	struct mem_cgroup *memcg;
	pg_data_t *pgdat = folio_pgdat(folio);
	struct lruvec *lruvec;

	rcu_read_lock();
	memcg = folio_memcg(folio);
	if (!memcg) {
		rcu_read_unlock();
		mod_node_page_state(pgdat, idx, val);
		return;
	}

	lruvec = mem_cgroup_lruvec(memcg, pgdat);
	/* Expand the existing mod_lruvec_state wrapper, in its original order. */
	mod_node_page_state(lruvec_pgdat(lruvec), idx, val);
	if (!mem_cgroup_disabled())
		mod_memcg_lruvec_state(lruvec, idx, val);
	rcu_read_unlock();
}
