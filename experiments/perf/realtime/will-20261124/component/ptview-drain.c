#include <linux/types.h>
#include "entry_slot_instruction.h"

/* Retain each replaced per-mm mapping graph until this guest stops.
 * The drain-only version still reached a poisoned PCP node in2138. Keep
 * table pages, copied text, module and decision leases allocated together
 * instead of reclaiming that graph while the guest continues. This is a
 * lifetime-retention candidate, not proof of the earlier PCP corruptor.
 */
static __always_inline void free_mapping(struct ptview_mm *binding)
{
 (void)binding;
}

int ebpfos_ptview_bind(struct ebpfos_ptview *view)
{
	struct mm_struct *mm = current->mm;
	struct ptview_mm *old, *next = NULL;
	unsigned int i;
	int error = 0;

	/* Published together with ebpfos_rule_bind_view, the sole kernel caller,
	 * which holds mmap_lock through mapping and decision-lease replacement. */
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
	return error;
}

void ebpfos_ptview_mm_free(struct mm_struct *mm)
{
	struct ptview_mm *old = mm->context.ptview;
	unsigned int i;
	if (!old) return;
	for_each_set_bit(i, old->changed, PTRS_PER_PGD) set_pgd(mm->pgd + i, old->original[i]);
	mm->context.ptview = NULL;
	/* Drain borrowers after restoring this mm; the old graph stays allocated. */
	on_each_cpu_mask(mm_cpumask(mm), evict_lazy_borrower, mm, true);
	free_mapping(old);
}

static __always_inline void *copy_table(struct ptview_mm *binding, void *source)
{
 struct ptview_table *table;
 /* Reuse a previously copied path when changes share a page-table page. */
 list_for_each_entry(table, &binding->tables, node) if (table->page == source) return source;
 table = kmalloc(sizeof(*table), GFP_KERNEL);
 if (!table) return NULL;
 table->page = (void *)__get_free_page(GFP_KERNEL);
 if (!table->page) {kfree(table);return NULL;}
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
 pud = (pud_t *)copy + pud_index(address);
 copy = copy_table(binding, (void *)pud_pgtable(*pud));
 if (!copy) return -ENOMEM;
 set_pud(pud, __pud(__pa(copy) | (pud_val(*pud) & ~PTE_PFN_MASK)));
 pmd = (pmd_t *)copy + pmd_index(address);
 copy = copy_table(binding, (void *)pmd_page_vaddr(*pmd));
 if (!copy) return -ENOMEM;
 set_pmd(pmd, __pmd(__pa(copy) | (pmd_val(*pmd) & ~PTE_PFN_MASK)));
 pte = (pte_t *)copy + pte_index(address);
 set_pte(pte, pfn_pte(page_to_pfn(page->copy),
  __pgprot(pte_val(*pte) & ~(PTE_PFN_MASK | _PAGE_GLOBAL))));
 __set_bit(pgd_index(address), binding->changed);
 return 0;
}

/* The caller already acquired the decision reference. Keep that reference
 * through guest shutdown, as with the mapping graph, without releasing a
 * previous binding's lease after the mapping-selection lock was dropped. */
void ebpfos_ptview_mm_retain(struct mm_struct *mm, void (*release)(void *), void *lease)
{
 (void)mm;(void)release;(void)lease;
}

/* Operation slots remain in shared data. Selecting a private copy of their
 * whole page also copied unrelated mutable objects: x86_topology shares the
 * frozen Native page with pgd_list. A PGD inserted through one private head
 * could then be removed through another while its descriptor stayed shared.
 * Bind the callback's text entry using the same encoding and entry location
 * as task_view_prepare; leave the slot and every neighboring data byte in
 * their original physical page. The operation set still owns its program.
 */
int ebpfos_ptview_pointer_change(unsigned long address, const void *bytes,
 ebpfos_ptview_visit visit, void *data)
{
 unsigned long original, target, ip;
 unsigned char instruction[5];
 memcpy(&original, (const void *)address, sizeof(original));
 memcpy(&target, bytes, sizeof(target));
 ip = ebpfos_ptview_entry(original);
 entry_native_jump(ip, target, instruction);
 return visit(ip, instruction, sizeof(instruction), data);
}
