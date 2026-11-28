/* Untimed page-lifecycle recording of the frozen implementation.
 * /dev/kmsg supplies the printk-ring sequence for every PTVIEW record.
 * PFN and struct-page address allow direct correspondence with PCP registers.
 * CPU is sampled at the call site; owner is the mapping or text-view identity.
 * No lifetime repair, refusal or extra allocation is introduced here. */

static __always_inline void free_mapping(struct ptview_mm *binding)
{
 struct ptview_table *table, *next;
 struct module *owner;
 if (!binding) return;
 list_for_each_entry_safe(table, next, &binding->tables, node) {
  _printk(KERN_INFO "PTVIEW free_mapping.table pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(table->page)), (unsigned long)(virt_to_page(table->page)), raw_smp_processor_id(), (unsigned long)(binding));
  free_page((unsigned long)table->page);kfree(table);
 }
 _printk(KERN_INFO "PTVIEW free_mapping.root pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(binding->root)), (unsigned long)(virt_to_page(binding->root)), raw_smp_processor_id(), (unsigned long)(binding));
 free_page((unsigned long)binding->root);
 owner = binding->view->owner;
 ebpfos_ptview_put(binding->view);
 if (binding->release) binding->release(binding->lease);
 kfree(binding);module_put(owner);
}



static __always_inline void *copy_table(struct ptview_mm *binding, void *source)
{
 struct ptview_table *table;
 /* Reuse a previously copied path when changes share a page-table page. */
 list_for_each_entry(table, &binding->tables, node) if (table->page == source) return source;
 table = kmalloc(sizeof(*table), GFP_KERNEL);
 if (!table) return NULL;

 {
  struct page *record_page = virt_to_page(binding->root);
  struct zone *record_zone = page_zone(record_page);
  unsigned int record_cpu, record_index;
  _printk(KERN_INFO "PTVIEW_NODE table.beforepage owner=%lx page=%lx next=%lx prev=%lx\n",
   (unsigned long)binding, (unsigned long)record_page,
   (unsigned long)READ_ONCE(record_page->pcp_list.next),
   (unsigned long)READ_ONCE(record_page->pcp_list.prev));
  for_each_online_cpu(record_cpu) {
   struct per_cpu_pages *record_pcp = per_cpu_ptr(record_zone->per_cpu_pageset, record_cpu);
   for (record_index = 0; record_index < MIGRATE_PCPTYPES; ++record_index) {
    struct list_head *record_head = &record_pcp->lists[record_index];
    _printk(KERN_INFO "PTVIEW_PCP table.beforepage owner=%lx cpu=%u index=%u head=%lx first=%lx\n",
     (unsigned long)binding, record_cpu, record_index,
     (unsigned long)record_head, (unsigned long)READ_ONCE(record_head->next));
   }
  }
 }
 table->page = (void *)__get_free_page(GFP_KERNEL);
 if (!table->page) {kfree(table);return NULL;}
 _printk(KERN_INFO "PTVIEW copy_table.alloc pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(table->page)), (unsigned long)(virt_to_page(table->page)), raw_smp_processor_id(), (unsigned long)(binding));
 memcpy(table->page, source, PAGE_SIZE);list_add(&table->node, &binding->tables);
 return table->page;
}



static __always_inline int map_page(struct ptview_mm *binding, const struct ptview_page *page)
{
 unsigned long address = page->address;
 pgd_t *pgd = binding->root + pgd_index(address);
 pud_t *pud;
 pmd_t *pmd;
 pte_t *pte;
 void *copy;
 /* Four levels, folded p4d. Upper permission bits stay exactly as before. */
 copy = copy_table(binding, (void *)pgd_page_vaddr(*pgd));
 if (!copy) return -ENOMEM;
 set_pgd(pgd, __pgd(__pa(copy) | (pgd_val(*pgd) & ~PTE_PFN_MASK)));
 _printk(KERN_INFO "PTVIEW map_page.pgd pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(copy)), (unsigned long)(virt_to_page(copy)), raw_smp_processor_id(), (unsigned long)(binding));
 pud = (pud_t *)copy + pud_index(address);
 copy = copy_table(binding, (void *)pud_pgtable(*pud));
 if (!copy) return -ENOMEM;
 set_pud(pud, __pud(__pa(copy) | (pud_val(*pud) & ~PTE_PFN_MASK)));
 _printk(KERN_INFO "PTVIEW map_page.pud pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(copy)), (unsigned long)(virt_to_page(copy)), raw_smp_processor_id(), (unsigned long)(binding));
 pmd = (pmd_t *)copy + pmd_index(address);
 copy = copy_table(binding, (void *)pmd_page_vaddr(*pmd));
 if (!copy) return -ENOMEM;
 set_pmd(pmd, __pmd(__pa(copy) | (pmd_val(*pmd) & ~PTE_PFN_MASK)));
 _printk(KERN_INFO "PTVIEW map_page.pmd pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(copy)), (unsigned long)(virt_to_page(copy)), raw_smp_processor_id(), (unsigned long)(binding));
 pte = (pte_t *)copy + pte_index(address);
 set_pte(pte, pfn_pte(page_to_pfn(page->copy),
  __pgprot(pte_val(*pte) & ~(PTE_PFN_MASK | _PAGE_GLOBAL))));
 _printk(KERN_INFO "PTVIEW map_page.text pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(page->copy), (unsigned long)(page->copy), raw_smp_processor_id(), (unsigned long)(binding));
 __set_bit(pgd_index(address), binding->changed);
 return 0;
}



int ebpfos_ptview_bind(struct ebpfos_ptview *view)
{
 struct mm_struct *mm = current->mm;
 struct ptview_mm *old, *next = NULL;
 unsigned int i;
 int error = 0;
 
 mmap_write_lock(mm);
 old = mm->context.ptview;
 if ((old ? old->view : NULL) == view) goto out;
 if (view) {
  next = kzalloc(sizeof(*next), GFP_KERNEL);
  if (!next) {error = -ENOMEM;goto out;}
  INIT_LIST_HEAD(&next->tables);
  next->root = (pgd_t *)__get_free_page(GFP_KERNEL);
  if (!next->root) {kfree(next);next = NULL;error = -ENOMEM;goto out;}
  _printk(KERN_INFO "PTVIEW ebpfos_ptview_bind.root pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(next->root)), (unsigned long)(virt_to_page(next->root)), raw_smp_processor_id(), (unsigned long)(next));

 {
  struct page *record_page = virt_to_page(next->root);
  struct zone *record_zone = page_zone(record_page);
  unsigned int record_cpu, record_index;
  _printk(KERN_INFO "PTVIEW_NODE root.afteralloc owner=%lx page=%lx next=%lx prev=%lx\n",
   (unsigned long)next, (unsigned long)record_page,
   (unsigned long)READ_ONCE(record_page->pcp_list.next),
   (unsigned long)READ_ONCE(record_page->pcp_list.prev));
  for_each_online_cpu(record_cpu) {
   struct per_cpu_pages *record_pcp = per_cpu_ptr(record_zone->per_cpu_pageset, record_cpu);
   for (record_index = 0; record_index < MIGRATE_PCPTYPES; ++record_index) {
    struct list_head *record_head = &record_pcp->lists[record_index];
    _printk(KERN_INFO "PTVIEW_PCP root.afteralloc owner=%lx cpu=%u index=%u head=%lx first=%lx\n",
     (unsigned long)next, record_cpu, record_index,
     (unsigned long)record_head, (unsigned long)READ_ONCE(record_head->next));
   }
  }
 }
  refcount_inc(&view->refs);__module_get(view->owner);next->view = view;
  memcpy(next->root, mm->pgd, PAGE_SIZE);
  /* Prepare from this mm's original kernel half, never another view's. */
  if (old) for_each_set_bit(i, old->changed, PTRS_PER_PGD) next->root[i] = old->original[i];
  memcpy(next->original, next->root, PAGE_SIZE);
  for (i = 0; i < view->count; ++i) {
   error = map_page(next, &view->pages[i]);if (error) {free_mapping(next);goto out;}
  }
 }
 /* A kernel thread may already have borrowed this formerly-global mm.
  * Mark it private before draining lazy CPUs so no new borrower can enter.
  * This is cold publication work, never an ordinary call-path test. */
 if (next && !old) {
  WRITE_ONCE(mm->context.ptview, next);
  on_each_cpu_mask(mm_cpumask(mm), evict_lazy_borrower, mm, true);
 }
 /* Only root slots for changed kernel paths are published. User mappings
  * and all unaffected leaves remain the very same mappings. */
 if (old) { _printk(KERN_INFO "PTVIEW ebpfos_ptview_bind.restore pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(old->root)), (unsigned long)(virt_to_page(old->root)), raw_smp_processor_id(), (unsigned long)(old)); }
 if (old) for_each_set_bit(i, old->changed, PTRS_PER_PGD) set_pgd(mm->pgd + i, old->original[i]);
 if (next) for_each_set_bit(i, next->changed, PTRS_PER_PGD) set_pgd(mm->pgd + i, next->root[i]);
 WRITE_ONCE(mm->context.ptview, next);
 flush_tlb_mm(mm);
 free_mapping(old);
out:
 mmap_write_unlock(mm);return error;
}



void ebpfos_ptview_mm_free(struct mm_struct *mm)
{
 struct ptview_mm *old = mm->context.ptview;
 unsigned int i;
 if (!old) return;
 _printk(KERN_INFO "PTVIEW ebpfos_ptview_mm_free.root pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(virt_to_page(old->root)), (unsigned long)(virt_to_page(old->root)), raw_smp_processor_id(), (unsigned long)(old));
 for_each_set_bit(i, old->changed, PTRS_PER_PGD) set_pgd(mm->pgd + i, old->original[i]);
 mm->context.ptview = NULL;free_mapping(old);
}



struct ebpfos_ptview *ebpfos_ptview_prepare(const struct ebpfos_ptview_change *changes, unsigned int count, struct module *owner)
{
 struct ebpfos_ptview *view;
 unsigned int i, j;
 size_t capacity = 0;
 int error = -EINVAL;
 unsigned long flags, sequence;
 /* A change can span pages; reserve metadata for each touched page before
  * composing overlapping changes into the same private snapshot. */
 for (i = 0; i < count; ++i)
  capacity += DIV_ROUND_UP(offset_in_page(changes[i].address) + changes[i].size, PAGE_SIZE);
 /* Record every populated zone before the first view allocation. Guest perf
  * watches use per-CPU debug-register slots, not four VM-wide addresses. */
 {
  struct zone *record_zone;
  unsigned int record_cpu;
  for_each_populated_zone(record_zone) for_each_online_cpu(record_cpu) {
   struct per_cpu_pages *record_pcp = per_cpu_ptr(record_zone->per_cpu_pageset, record_cpu);
   _printk(KERN_INFO "PTVIEW_WATCH zone=%u cpu=%u head=%lx\n",
    zone_idx(record_zone), record_cpu, (unsigned long)&record_pcp->lists[0]);
  }
 }
 view = kvzalloc(struct_size(view, pages, capacity), GFP_KERNEL);
 if (!view) return ERR_PTR(-ENOMEM);
 refcount_set(&view->refs, 1);view->owner = owner;INIT_LIST_HEAD(&view->text);
 mutex_lock(&text_mutex);
 sequence = READ_ONCE(text_stop_sequence);
 for (i = 0; i < count; ++i) {
  size_t consumed = 0;
  while (consumed < changes[i].size) {
   unsigned long at = changes[i].address + consumed, address = at & PAGE_MASK;
   size_t offset = offset_in_page(at);
   size_t bytes = min_t(size_t, changes[i].size - consumed, PAGE_SIZE - offset);
   unsigned int level;
   pte_t *pte;
   for (j = 0; j < view->count; ++j) if (view->pages[j].address == address) break;
   if (j == view->count) {
    /* Split only this mapping; unchanged neighbours retain their global bit. */
    error = set_memory_4k(address, 1);
    if (error) goto fail;
    error = set_memory_nonglobal(address, 1);
    if (error) goto fail;
    pte = lookup_address(address, &level);
    view->pages[j].copy = alloc_page(GFP_KERNEL);
    if (!view->pages[j].copy) {error = -ENOMEM;goto fail;}
    _printk(KERN_INFO "PTVIEW ebpfos_ptview_prepare.text pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(view->pages[j].copy), (unsigned long)(view->pages[j].copy), raw_smp_processor_id(), (unsigned long)(view));
    view->pages[j].address = address;
    memcpy(page_address(view->pages[j].copy), page_address(pfn_to_page(pte_pfn(*pte))), PAGE_SIZE);
    ++view->count;
   }
   memcpy(page_address(view->pages[j].copy) + offset, changes[i].bytes + consumed, bytes);
   bitmap_set(view->pages[j].changed, offset, bytes);
   consumed += bytes;
  }
 }
 raw_spin_lock_irqsave(&text_views_lock, flags);
 list_add_tail_rcu(&view->text, &text_views);
 raw_spin_unlock_irqrestore(&text_views_lock, flags);
 if (sequence != READ_ONCE(text_stop_sequence)) refresh_text_view(view);
 mutex_unlock(&text_mutex);return view;
fail:
 mutex_unlock(&text_mutex);
 ebpfos_ptview_put(view);return ERR_PTR(error);
}



/* All inputs were prepared at link time. Compose only their changed bytes;
 * independent rules may share a physical page without replacing each other. */
struct ebpfos_ptview *ebpfos_ptview_compose(struct ebpfos_ptview **views, unsigned int count)
{
 struct ebpfos_ptview *result;
 unsigned int n, i, j, maximum = 0;
 unsigned long flags, sequence;
 for (n = 0; n < count; ++n) maximum += views[n]->count;
 if (!maximum) return NULL;
 if (count == 1) return ebpfos_ptview_get(views[0]);
 result = kvzalloc(struct_size(result, pages, maximum), GFP_KERNEL);
 if (!result) return ERR_PTR(-ENOMEM);
 refcount_set(&result->refs, 1);
 INIT_LIST_HEAD(&result->text);
 mutex_lock(&text_mutex);
 sequence = READ_ONCE(text_stop_sequence);
 for (n = 0; n < count; ++n) for (i = 0; i < views[n]->count; ++i) {
  struct ptview_page *page = &views[n]->pages[i], *target;
  unsigned long bit;
  for (j = 0; j < result->count; ++j)
   if (result->pages[j].address == page->address) break;
  target = &result->pages[j];
  if (j == result->count) {
   target->copy = alloc_page(GFP_KERNEL);
   if (!target->copy) {mutex_unlock(&text_mutex);ebpfos_ptview_put(result);return ERR_PTR(-ENOMEM);}
   _printk(KERN_INFO "PTVIEW ebpfos_ptview_compose.text pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(target->copy), (unsigned long)(target->copy), raw_smp_processor_id(), (unsigned long)(result));
   target->address = page->address;
   memcpy(page_address(target->copy), page_address(page->copy), PAGE_SIZE);
   ++result->count;
  } else for_each_set_bit(bit, page->changed, PAGE_SIZE)
   ((u8 *)page_address(target->copy))[bit] = ((u8 *)page_address(page->copy))[bit];
  bitmap_or(target->changed, target->changed, page->changed, PAGE_SIZE);
 }
 raw_spin_lock_irqsave(&text_views_lock, flags);
 list_add_tail_rcu(&result->text, &text_views);
 raw_spin_unlock_irqrestore(&text_views_lock, flags);
 if (sequence != READ_ONCE(text_stop_sequence)) refresh_text_view(result);
 mutex_unlock(&text_mutex);return result;
}



void ebpfos_ptview_put(struct ebpfos_ptview *view)
{
 unsigned int i;
 unsigned long flags;
 if (!view || !refcount_dec_and_test(&view->refs)) return;
 raw_spin_lock_irqsave(&text_views_lock, flags);
 if (!list_empty(&view->text)) list_del_rcu(&view->text);
 raw_spin_unlock_irqrestore(&text_views_lock, flags);
 for (i = 0; i < view->count; ++i) { _printk(KERN_INFO "PTVIEW ebpfos_ptview_put.text pfn=%lx page=%lx cpu=%u owner=%lx\n", page_to_pfn(view->pages[i].copy), (unsigned long)(view->pages[i].copy), raw_smp_processor_id(), (unsigned long)(view)); __free_page(view->pages[i].copy); }
 kvfree(view);
}
