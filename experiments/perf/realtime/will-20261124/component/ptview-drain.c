/* One fixed version of the per-mm view functions of kernel/ebpfos/ptview.c.
 *
 * The defect (case 3, five reproductions): ebpfos_ptview_bind drains CPUs that
 * borrow this mm lazily only when it creates the first binding. A rebind
 * rewrites the root slots the previous binding installed and then
 * free_mapping() frees every page-table page that binding copied; a CPU still
 * walking this mm lazily reads and writes those freed pages, and the pagetable
 * page comes back from the allocator with a poisoned free list, which is the
 * __rmqueue_pcplist oops reached from copy_table.
 *
 * The fixed version drains in both directions, and it also drains on unbind
 * and on mm teardown, where the binding is freed with no replacement to
 * install. free_mapping itself is unchanged: it frees the pages it owns, and
 * the fix is that no CPU borrows them any more when it does.
 */
static void free_mapping(struct ptview_mm *binding)
{
	struct ptview_table *table, *next;
	struct module *owner;
	if (!binding) return;
	list_for_each_entry_safe(table, next, &binding->tables, node) {
		free_page((unsigned long)table->page);kfree(table);
	}
	free_page((unsigned long)binding->root);
	owner = binding->view->owner;
	ebpfos_ptview_put(binding->view);
	if (binding->release) binding->release(binding->lease);
	kfree(binding);module_put(owner);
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
		refcount_inc(&view->refs);__module_get(view->owner);next->view = view;
		memcpy(next->root, mm->pgd, PAGE_SIZE);
		/* Prepare from this mm's original kernel half, never another view's. */
		if (old) for_each_set_bit(i, old->changed, PTRS_PER_PGD) next->root[i] = old->original[i];
		memcpy(next->original, next->root, PAGE_SIZE);
		for (i = 0; i < view->count; ++i) {
			error = map_page(next, &view->pages[i]);if (error) {free_mapping(next);goto out;}
		}
	}
	/* A kernel thread may already have borrowed this mm. Mark a formerly-global
	 * mm private before draining, so no new borrower can enter. A rebind also
	 * rewrites the root slots a previous binding installed, so a CPU still
	 * walking this mm lazily would reach the tables this call is about to
	 * replace and free; drain it in both directions. Cold publication work,
	 * never an ordinary call-path test. */
	if (old || next) {
		if (next && !old) WRITE_ONCE(mm->context.ptview, next);
		on_each_cpu_mask(mm_cpumask(mm), evict_lazy_borrower, mm, true);
	}
	/* Only root slots for changed kernel paths are published. User mappings
	 * and all unaffected leaves remain the very same mappings. */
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
	for_each_set_bit(i, old->changed, PTRS_PER_PGD) set_pgd(mm->pgd + i, old->original[i]);
	mm->context.ptview = NULL;
	/* Same window as the unbind above: the root slots just went back to the
	 * shared tables and old's copies are about to be freed. */
	on_each_cpu_mask(mm_cpumask(mm), evict_lazy_borrower, mm, true);
	free_mapping(old);
}