/* Remove the selected first entry through the head supplied by the caller.
 * In retained2255, the465.589171 first-node removal has next=head but a
 * different prev. list_del follows that backlink and leaves head->next
 * pointing at the returned page;465.589318 then selects the poisoned node.
 * The caller protects this list, and list_first_entry already identifies
 * the predecessor as list. Use that known edge for every first removal.
 * This changes no valid-list result and introduces no validation branch.
 * It repairs stale-head propagation, not the still-unidentified first write
 * that made the old backlink differ from the head.
 */
static inline
struct page *__rmqueue_pcplist(struct zone *zone, unsigned int order,
                             int migratetype, unsigned int alloc_flags,
                             struct per_cpu_pages *pcp, struct list_head *list)
{
 struct page *page;
 do {
  if (list_empty(list)) {
   int batch = nr_pcp_alloc(pcp, zone, order);
   int alloced;
   if (alloc_flags & ALLOC_HIGHATOMIC) return NULL;
   alloced = rmqueue_bulk(zone, order, batch, list, migratetype, alloc_flags);
   pcp->count += alloced << order;
   if (unlikely(list_empty(list))) return NULL;
  }
  page = list_first_entry(list, struct page, pcp_list);
  __list_del(list, page->pcp_list.next);
  page->pcp_list.next = LIST_POISON1;
  page->pcp_list.prev = LIST_POISON2;
  pcp->count -= 1 << order;
 } while (check_new_pages(page, order));
 return page;
}
