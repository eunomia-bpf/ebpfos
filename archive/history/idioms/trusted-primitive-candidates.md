# Trusted primitive candidates

Workstream OM2 ([implementation.md:46](../../../docs/implementation.md)). This file catalogues the
runtime operations in the minimal BusyBox configuration whose safety rests on a
global invariant no single function states, and whose smallest usable contract
is a typed entry the caller already holds.

It is the "contracts of the trusted primitives" term of
[design.md:170](../../../docs/design.md): memory safety and termination of every function is
established by the stock verifier **assuming** those contracts. Every entry
below is an operation for which that assumption is doing the work; none of them
is a functional-correctness claim, and none is a stock-verifier permission
annotation.

## Scope and method

Configuration: minimal BusyBox x86_64, canonical commit `2d3e88d9f`
(`/workspaces/canonical/20261006-2d3e88d9f/kernel.config`). Kernel source:
submodule `/workspaces/repository/kernel` at `29b9b93f`, byte-identical to
`2d3e88d9f` for every file cited (verified with `git diff --quiet`).
Relevant knobs: `CONFIG_SMP=y` (284), `CONFIG_PREEMPTION=y` (122, so
`PREEMPT_RCU`; `kernel/rcu/Kconfig:19-22`), `CONFIG_PREEMPT_LAZY=y` (119),
`CONFIG_PREEMPT_COUNT=y` (121), `CONFIG_PREEMPT_DYNAMIC` off (123),
`CONFIG_NR_CPUS=8` (314), `CONFIG_SPARSEMEM=y` (751),
`CONFIG_SPARSEMEM_VMEMMAP=y` (754), `CONFIG_SPARSEMEM_EXTREME=y` (752),
`CONFIG_SLUB=y` + `CONFIG_SLUB_TINY=y` (744-745), HUGETLBFS off (1530),
THP off (774), HIGHMEM off, `CONFIG_DEBUG_VM` off (1808), `CONFIG_PROVE_LOCKING`
off (1858), `CONFIG_DEBUG_LIST` off (1882).

Evidence: the closure-complete census of the same cohort
(`experiments/m2-busybox-set/canonical-executed.tsv`, 1,012 roots; raw census in
`results/m2-closure-census-20261006.tar.gz`). Method and family definitions are
the closure-complete idiom census
[experiments/m2-busybox-set/IDIOMS.md](../../../experiments/m2-busybox-set/IDIOMS.md)
(same configuration and LLVM 18.1.3 linked IR); the first structural barriers
it records (487 `no_root_ir_body`, 13,716 `closure_reaches_unavailable_body`,
1,316 `closure_reaches_unresolved_indirect_call`) are call-graph obligations,
which is the reason every section below separates a primitive's direct
contract from its global residue.

Two evidence shapes are distinguished:

* **Inlined primitives** have no call edge. The census records them as `sites`
  with `evidence:"inlined debug scope"` and the *header* `file:line` of the
  expanding scope (`arch/x86/include/asm/preempt.h:95`, `linux/page_ref.h:205`,
  `linux/rcupdate.h:110`, `linux/mm.h:2128` …). They are invisible to
  `call_graph` entirely; a closure containing only calls cannot see them.
* **Out-of-line primitives** are real callees (`call_graph`), e.g. `kfree`,
  `dput`, `fput`, `call_rcu`, `synchronize_rcu`, `_copy_from_user`,
  `rb_insert_color`.

The existing per-idiom designs ([lists-container-of](lists-container-of.md),
[reference-counts](reference-counts.md), [per-cpu-pointers](per-cpu-pointers.md),
[rcu-protected-pointers](rcu-protected-pointers.md),
[user-copies](user-copies.md), [allocation](allocation.md),
[tagged-pointers](tagged-pointers.md), [locking](locking.md)) state the lowering
form. This file lists only the **global invariant** each lowering still leaves
as an obligation, the cohort sites that depend on it, and the smallest contract
that would let a caller be verified.

Cohort call-site counts below are raw census numbers (per-idiom `sites` in
cohort-owned bodies, or `call_graph` reach for out-of-line callees), not
admission counts.

Caution on class scope: the census has 22 classes over the whole configured
image, but only 21 appear in cohort-owned bodies. `lock_bottom_half`
(`include/linux/spinlock.h:345` `spin_lock_bh`, `:393` `spin_unlock_bh`, whose
direct `_raw_spin_lock_bh`/`_raw_spin_unlock_bh` thresholds are at `:276`/`:285`;
517 image sites, 411 inlined scopes, 59/47 direct `_raw_spin_unlock_bh`/
`_raw_spin_lock_bh`) has no cohort site at all, which is why it has no row in
the map below.

## Per-CPU instance addressing

### Invariant

A per-CPU variable names one *object per CPU*, and an access must resolve to the
instance of the CPU executing it and keep resolving to that instance for as long
as the reference is live. x86_64 resolves it through the GS segment:
`__percpu_arg(x)` is `__percpu_prefix "%" #x` (`arch/x86/include/asm/percpu.h:104`),
and the read/write/RMW helpers emit a single `%gs:` operand
(`:157,174,201,214,251,295,312`). Nothing in the instruction says *which* CPU
that instance belongs to; that is GS, maintained per CPU by the kernel.

The same object is the mechanism behind preemption and RCU.
`raw_cpu_read_long(this_cpu_off)` (`arch/x86/include/asm/percpu.h:64`,
`__my_cpu_offset` at `:56`) and `raw_smp_processor_id()` =
`this_cpu_read(cpu_number)` (`arch/x86/include/asm/smp.h:138`) are the same
pattern. `per_cpu_offset(x)` reads the global `__per_cpu_offset[NR_CPUS]`
(`include/asm-generic/percpu.h:34-36`, defined
`arch/x86/kernel/setup_percpu.c:32`), so a *computed* CPU index depends on the
mapping table being consistent with every CPU's GS base.

Census evidence in cohort bodies: 1,121 `explicit x86 GS memory operand`,
577 `inlined debug scope`, 116 `__per_cpu_offset`, 22 `percpu_counter_add_batch`
(`include/linux/percpu_counter.h:71`; roots `handle_mm_fault`, `copy_page_range`,
`alloc_empty_file`, `finish_fault`, `__fput`, `__zap_vma_range`, `acct_arg_size`,
`filemap_map_pages`). `preempt_disable` itself is one `%gs` RMW:
`arch/x86/include/asm/preempt.h:78-80` (`__preempt_count_add`) called from
`include/linux/preempt.h:211-215`, and the atomic decrement-and-test at
`arch/x86/include/asm/preempt.h:93-95`. Cohort bodies carrying
`arch/x86/include/asm/preempt.h:80` = 135 roots; `:95` = 130 roots.

### Smallest contract

The callee needs `__percpu T *` for the current CPU only, valid for the region
in which preemption (or the relevant migration guard) is disabled; a
`per_cpu_ptr(p, cpu)` form needs in addition that `cpu` is online and that the
`__per_cpu_offset` entry for it is current. Both must be typed entries in the
global-invariant table, because `gs:` names no allocation and no bounds.

## RCU dereference and grace periods

### Invariant

Two separate global facts. (1) `rcu_dereference`/`rcu_dereference_check` are
`READ_ONCE(p)` plus a lockdep/sparse check
(`include/linux/rcupdate.h:499-510`, `:740`); with `CONFIG_PROVE_LOCKING` off
the check compiles away (`:448-455`), so the compiler emits a plain load that
carries **no evidence** that the object is alive — only that a read-side
section is supposed to be active. (2) With `CONFIG_PREEMPTION=y` a read-side
section is a non-preemptible region: `__rcu_read_lock()` is
`preempt_disable()` (`:101-103`), `__rcu_read_unlock()` is `preempt_enable()`
(`:105-110`, since `CONFIG_RCU_STRICT_GRACE_PERIOD` is off), and
`preempt_disable()` is a `%gs` add of `1` with a compiler barrier
(`include/linux/preempt.h:211-215`, `arch/x86/include/asm/preempt.h:78-80`).
A reclaiming writer (`synchronize_rcu`, `call_rcu`, both in `kernel/rcu/tree.c`
at `:3349` and `:3249`) may free only after every CPU has left a read-side
section. The invariant is therefore *global across CPUs*, not visible in the
reader's or the writer's body: an RCU read region and a grace period are
matched only by the shared `__preempt_count`/RCU state.

The same `__preempt_count` global is the whole measured mass of this cluster:
cohort `kernel_global_write` sites on `global:__preempt_count` = 433,
`inline-asm indirect output`, on top of the `per_cpu` sites above.

### Cohort call sites

* Inlined `rcu_read_lock`/`rcu_read_unlock` scopes, `include/linux/rcupdate.h:103`
  and `:110`: 60 and 69 cohort roots respectively (`__d_lookup`,
  `__get_user_pages`, `__page_cache_release`, `__pte_offset_map`,
  `__ptrace_may_access`, `__send_signal_locked`, `__task_pid_nr_ns`,
  `__x64_sys_dup2`, `__x64_sys_fcntl`, …).
* `synchronize_rcu` reach: 487 cohort roots (direct callers `expand_files`,
  `file.c:265`; `kvfree_call_rcu`). `call_rcu` reach: 616 roots (22 direct
  callers, e.g. `free_pid` `kernel/pid.c:144`, `expand_files`
  `fs/file.c:275`, `dentry_free`, `destroy_inode`, `put_task_stack`,
  `tlb_remove_table`, `wait_consider_task`).
* `srcutree.h:0` 69 and `srcu.h:0` 52 cohort sites — same shape over the SRCU
  flavor (`kernel/rcu/srcutree.c` is in the image).
* `rculist.h` mutations/iteration (`__list_add_rcu` `:97`, `list_add_rcu`
  `:125`, `list_add_tail_rcu` `:146`) publish links whose readers are outside
  the writer's body.

### Smallest contract

The reader needs a typed pointer that is valid for the duration of a declared
read-side section, and the section itself must be an entry the closure can
name (start/end pair). The writer needs the matching quiescence point at which
the object may actually be reclaimed; `call_rcu`'s callback is a deferred
entry whose argument must already be typed at the `call_rcu` site. Nothing in
the load, the callback or the grace period states this — the contract is the
read-side section, not a pointer annotation.

## Page frame and address conversions

### Invariant

With `CONFIG_SPARSEMEM_VMEMMAP` the `struct page` for a physical frame is a
pure index into one virtually-contiguous array: `__pfn_to_page(pfn)` is
`vmemmap + (pfn)` and `__page_to_pfn(page)` is
`(unsigned long)((page) - vmemmap)` (`include/asm-generic/memory_model.h:46-47`,
aliased by `page_to_pfn`/`pfn_to_page` at `:73-74`). Two consequences the
verifier cannot see from a single function:

1. The page pointer is valid iff the frame is backed by a mem_map entry. With
   `CONFIG_SPARSEMEM_EXTREME=y` even "contiguous" ranges need per-section checks
   (`pfn_valid`, `include/linux/mmzone.h:2264-2280`).
2. The virtual address is convertible iff it is a direct-map or kernel-image
   address: `__pa`/`__phys_addr` (`arch/x86/include/asm/page.h:35`) selects
   `phys_base` versus `__START_KERNEL_map - PAGE_OFFSET` by comparing against
   `__START_KERNEL_map` (`arch/x86/include/asm/page_64.h:23-28`, out-of-line at
   `arch/x86/mm/physaddr.c:15,61`), and `__va(x)` is
   `(void *)((unsigned long)(x) + PAGE_OFFSET)` (`:52`). `virt_to_page(kaddr)`
   is `pfn_to_page(__pa(kaddr) >> PAGE_SHIFT)` (`:62`).

`page_address` is what concretely depends on this. With HIGHMEM off there is no
`WANT_PAGE_VIRTUAL` and no `HASHED_PAGE_VIRTUAL`, so `page_address(page)` is
`lowmem_page_address(page)` = `page_to_virt(page)` =
`__va(PFN_PHYS(page_to_pfn(page)))` (`include/linux/mm.h:3010-3016`,
`include/linux/mm.h:120`, `include/linux/pfn.h:12`). The reverse of the
conversion is also used to obtain a page from a scattered virtual address:
`vmalloc_to_page` walks the kernel page tables and `VIRTUAL_BUG_ON`s
non-vmalloc addresses (`mm/vmalloc.c:799`); either direction is only defined
for the address class the invariant names.

### Cohort call sites

`vmalloc_to_page` is reached from `free_percpu` (`mm/percpu.c:2232`), which is in
the cohort. `page_address`/`page_to_virt` and `virt_to_page` appear as inlined
sites in `handle_mm_fault`, `copy_page_range`, `__get_user_pages`,
`shmem_get_folio_gfp`, `tlb_flush_mmu`, `release_pages`. The census records
these as plain memory accesses (no dedicated idiom class), which is exactly the
problem: the instruction is an add, and the invariant behind it is nowhere in
the function.

### Smallest contract

One typed entry per conversion direction: `sparsemem_page(pfn)` valid for
`pfn < max_pfn` and backed by a section (`pfn_valid`), and
`direct_map_addr(va)` valid for direct-map/kernel-image addresses. The callee
then needs only the integer, and the arithmetic stays as emitted.

## Page and folio reference counts, and compound-page recovery

### Invariant

The reference count of a `struct page`/`struct folio` is the `_refcount` field
(`include/linux/mm_types.h:184`; folio layout `:431`), and get/put do not by
themselves tell the verifier anything about the object:

* `page_ref_inc`/`folio_ref_inc` and `page_ref_dec`/`folio_ref_dec` are
  `atomic_inc`/`atomic_dec` on that field (`include/linux/page_ref.h:151-175`);
  `page_ref_dec_and_test` is `atomic_dec_and_test` (`:203`). Freeing is
  separate: `folio_put` = `if (folio_put_testzero(folio)) __folio_put(folio)`
  (`include/linux/mm.h:2126-2129`, `:1809-1811`), and `__folio_put`
  (`mm/swap.c:97`, declared `include/linux/mm.h:1954`) ends in
  `free_frozen_pages(&folio->page, folio_order(folio))` (`mm/swap.c:112`).
* `get_page` (`include/linux/mm.h:2094`) and `put_page` (`:2191`) additionally
  `page_folio(page)` first and warn (in DEBUG_VM builds) on slab/large-kmalloc
  pages — off here (`CONFIG_DEBUG_VM` unset), so the WARN is not the safety
  mechanism.

The compound-page recovery is a global encoding invariant. `page_folio(p)` is
`_compound_head(p)` (`include/linux/page-flags.h:300`), which reads
`READ_ONCE(page->compound_info)` and, because
`CONFIG_HUGETLB_PAGE_OPTIMIZE_VMEMMAP` is off (HUGETLBFS off), uses the
non-mask branch: bit 0 encodes `PageTail`, and a tail returns `info - 1`
(`include/linux/page-flags.h:224-245`). Nothing about the *value* of
`compound_info` is checkable from a callee: it is maintained by the page
allocator for every mem_map entry, and a wrong entry yields a wild head pointer
with no load-time evidence.

### Cohort call sites

* Inlined `folio_put` scope, `include/linux/mm.h:2128`/`:2129`: 15 cohort roots
  each (`handle_mm_fault`, `copy_page_range`, `do_exit`, `filemap_get_entry`,
  `filemap_map_pages`, `next_uptodate_folio`, `page_cache_pipe_buf_release`,
  `free_pipe_info`, `anon_pipe_put_page`).
* Inlined `page_ref` scope, `include/linux/page_ref.h:205` (`page_ref_dec_and_test`
  via `put_page_testzero`): 15 roots including `__free_frozen_pages`,
  `___free_pages`, `__pmd_alloc`, `__pud_alloc`,
  `__vmalloc_node_range_noprof`. `include/linux/page_ref.h:0`: 35 roots (the
  `page_ref_inc`/`atomic` inc/dec family).
* Inlined compound recovery, `include/linux/page-flags.h:231`
  (inside `_compound_head`, `:224-252`): 23 roots (`__get_user_pages`, `__do_fault`,
  `change_protection`, `__zap_vma_range`, `copy_page_range`,
  `folio_add_file_rmap_ptes`, `folio_add_new_anon_rmap`,
  `folio_remove_rmap_ptes`); `:718` (tagged folio test): 10 roots.
* Out-of-line free reach: `free_unref_folios` (`mm/page_alloc.c:2987`, only
  caller `folios_put_refs`, `mm/swap.c:957`) and `free_frozen_pages`
  (`mm/page_alloc.c:2974`) are in the image; cohort allocation roots
  (`handle_mm_fault` 513 events, `copy_page_range` 77) run the
  `folio_put` path inline.

### Smallest contract

A typed folio entry: a head folio with `_refcount` observed positive, the
allocation extent known from the allocator (order/compound state), and — for
the put — the destruction entry `__folio_put`. The get/put arithmetic can stay
as emitted; the contract replaces the missing "this is a live mem_map head".

## Object reference counts (refcount_t, kref) and destruction

### Invariant

`refcount_t` get/put (`include/linux/refcount.h`) and `kref`
(`include/linux/kref.h:19-23`) guarantee only that the count saturates rather
than wraps. `refcount_inc`/`refcount_dec` are atomic RMWs (`:381`, `:474`);
`refcount_dec_and_test` is `__refcount_dec_and_test` (`:448`, `:430`). The
safety fact is external: a get implies a *live reference*, a put-to-zero
implies *sole ownership*, and the destructor then frees an allocation whose
extent, type and version were established when it was created.

`kref_put` (`include/linux/kref.h:62-68`) calls the `release` function on zero
— the release function's typing and the allocation it frees are not derivable
from the `kref` word. `refcount_inc_not_zero` (`:333`) is a *test*, not a
proof that the object survives to the next instruction; callers that use it
for resurrection additionally depend on RCU or a lock (see the RCU section).

Inlined `refcount.h` scope appears in 47 cohort roots: `alloc_pid`,
`alloc_pipe_info`, `__cleanup_sighand`, `__vma_start_write`,
`__vma_start_exclude_readers`, `commit_merge`, `__x64_sys_prlimit64`,
`call_proc_get_link`, `prepare_creds`, … Raw inlined `refcount.h:0` sites in
cohort bodies: 521; `refcount.h:290` (inside `__refcount_add`, `:281`): 86.

### Cohort call sites (out-of-line)

* `kref_put`: exactly 1 direct cohort caller, `vm_area_free` (`mm/vma.c`).
* `dput`: 24 direct cohort callers (`__fput`, `__lookup_slow`,
  `__traverse_mounts`, `d_alloc_parallel`, `d_invalidate`, `d_splice_alias_ops`,
  `do_lock_mount`, `filename_create`, `lookup_fast`, `lookup_open`,
  `path_openat`, `path_put`, `terminate_walk`, `end_creating_path`, …).
* `fput`: 24 direct cohort callers (`__do_pipe_flags`, `__get_file_rcu`,
  `__x64_sys_dup2`, `__x64_sys_fcntl`, `alloc_bprm`, `bprm_execve`,
  `copy_process`, `do_pipe2`, `do_sendfile`, `ksys_mmap_pgoff`, `ksys_read`,
  `load_elf_binary`, `mmap_region`, `vma_complete`, …).
* `put_pid`: 6 (`delayed_put_pid`, `disassociate_ctty`, `file_f_owner_release`,
  `kernel_clone`, `kernel_wait4`, `proc_free_inode`); `put_task_struct`: 1
  (`wait_consider_task`).

### Smallest contract

A typed owned reference: `own* T` for a get, consumed by exactly one matching
put, plus the destructor entry (a compiled `__put_*`/release closure) reachable
only from the put-to-zero edge. The count word itself carries no type; the
contract is ownership, and it has to be made an entry rather than read off the
value.

## List and tree link recovery (container_of)

### Invariant

`container_of(ptr, type, member)` is `(type *)((void *)(ptr) - offsetof(type, member))`
(`include/linux/container_of.h:19-25`) — a bare subtraction. Its safety is the
global fact that `ptr` really points at the `member` field of an object of
`type`, i.e. that the node was embedded and is still linked. Nothing in the
instruction distinguishes an embedded node from a stale or mis-typed one.
The type mix is observable in the census: 205 distinct inlined GEP sites
(`census`, `container_of_candidate`, cohort roots) with negative constant
offsets from −8 to −3968 bytes.

Three families matter, and they differ in what establishes the invariant:

* **Statically verifiable by the frontend.** `real_mount(mnt)` =
  `container_of(mnt, struct mount, mnt)` (`fs/mount.h:122-125`, offset −32; the
  largest single group, 28 cohort sites). The member is a real field of the
  declared type, so the offset is a constant the compiler can emit and the
  stock verifier need not trust anything beyond the pointer being a live
  `struct mount`.
* **Macro-generated accessors.** The interval trees
  `INTERVAL_TREE_DEFINE(struct vm_area_struct, shared.rb, …)`
  (`mm/interval_tree.c:14`) and `INTERVAL_TREE_DEFINE(struct anon_vma_chain, rb, …)`
  (`:60-70`) generate inlined node→object recovery; `mm/vmalloc.c:1051,1063`
  do the same for `struct vmap_area` via `rb_entry_safe` (`:1048-1064`).
* **Runtime-linked collections.** `PROC_I(inode)` =
  `container_of(inode, struct proc_inode, vfs_inode)` (`fs/proc/internal.h:134`,
  offset −72, 8 sites); `lruvec_pgdat` = `container_of(lruvec, struct pglist_data,
  __lruvec)` (`include/linux/mmzone.h:1668`, offset −3968; `CONFIG_MEMCG` is
  off, so this branch is live); `hlist_entry(first, struct task_struct,
  pid_links[(type)])` (`kernel/pid.c:472`); `list_entry(next, struct mount,
  mnt_child)` (`fs/namespace.c:1117`, offset from `skip_mnt_tree`); and
  `__next_thread` via `list_next_or_null_rcu` (`include/linux/sched/signal.h:721`,
  offset −1272, 5 sites).

The invariant is not "the offset is a constant" (that is compile-time), but
"the node is currently reachable inside a live enclosing object of the right
type". For RCU lists that also requires the read-side section (previous
section); for `pid_links[(type)]` it requires `type` to be a valid index.

### Smallest contract

A typed enclosing-object entry obtained from the collection traversal — the
recovery itself is then conditional on a verified membership proof for that
navigation. `CONFIG_DEBUG_LIST` is off (1882), so the kernel does not check
link consistency at runtime either; the contract is the only check.

## Linkage maintenance primitives (list/rbtree/hlist)

### Invariant

The mutation helpers are pure stores with no consistency obligation visible in
the callee: `INIT_LIST_HEAD` (`include/linux/list.h:43`), `__list_add` (`:154`),
`list_add` (`:175`), `list_add_tail` (`:189`), `__list_del_entry` (`:244`),
`list_del` (`:258`), `list_del_init` (`:316`), `list_empty` (`:402`),
`__hlist_del` (`:1024`), `hlist_del_init` (`:1054`), `hlist_add_head` (`:1070`).
Their global invariant is that `new` is not already linked and `prev/next` are
the live neighbours of `head`. Each store is a plain pointer write; a wrong
argument corrupts the list silently.

`rb_insert_color` (`include/linux/rbtree.h:44`, `lib/rbtree.c`) and `rb_erase`
(`:45`, `lib/rbtree.c:440`) additionally depend on the tree being a valid
rbtree and on `rb_entry`-recovered `type` being right. Cohort reach: 510 roots
each (direct callers `insert_vmap_area` and `mnt_add_to_ns` for insert;
`attach_recursive_mnt` for erase — `fs/namespace.c`).

### Smallest contract

The list/tree object with a single-owner invariant across the critical section
plus a membership predicate (the node is linked exactly once in this
collection). This is the ownership contract the existing
[lists-container-of](lists-container-of.md) design already splits out; the
trusted-primitive residue is that membership is a *global* fact, not a field
the verifier can read.

## Typed allocation and free

### Invariant

An allocator returns an untyped byte range; only the global allocator state
knows its extent, cache/type, alignment and lifetime. Concretely:

* `kmalloc`-family: `__kmalloc_noprof` (`include/linux/slab.h:882`),
  `kmalloc_array`, `kmalloc_size_roundup` (`:1293`). The zero-size path returns
  `ZERO_SIZE_PTR` (`(void *)16`, `include/linux/slab.h:268`); `ZERO_OR_NULL_PTR`
  (`:270-271`) means `kfree`/`kvfree` accept a sentinel that is *not* a pointer.
  A `ZERO_SIZE_PTR` dereference is a fault by construction — the extent
  invariant is what makes the earlier NULL/size check sufficient.
* `kmem_cache_alloc_noprof`/`kmem_cache_free` — the cache object's type is a
  per-cache fact, not present in the returned pointer.
* `kfree` (`mm/slub.c:6519`), `kvfree` (`mm/slub.c:6851`, dispatches on
  `is_vmalloc_addr`), `kfree_nolock`, `kfree_sensitive`
  (`include/linux/slab.h:522-526`), `kfree`'s `DEFINE_FREE` wrapper (`:526`).
  Freeing an interior pointer or a different cache is undefined; `kfree` must
  recover the slab from the address.
* Page allocation: `alloc_pages`/`__alloc_pages_noprof` (`mm/page_alloc.c:5250`),
  `__alloc_frozen_pages_noprof`, `alloc_pages_node_noprof`
  (`include/linux/gfp.h:310-329`), `free_frozen_pages` (`mm/page_alloc.c:2974`),
  `free_unref_folios` (`:2987`). The returned `struct page` is in the mem_map
  and is a head folio of the requested order — the order is an argument, not a
  property of the pointer.

### Cohort call sites

Census `allocation_sinks` (67 cohort roots have sinks) show what relies on
this: `alloc_pid` (`kernel/pid.c`, cache alloc), `prepare_creds`
(`kernel/cred.c`, copy + cache alloc), `dup_task_struct` (`kernel/fork.c`,
`kmem_cache_alloc_node_noprof` + `__vmalloc_node_noprof` for the stack),
`copy_signal`/`copy_sighand`/`copy_mm` (`kernel/fork.c`), `pte_alloc_one`,
`pgd_alloc` (`__alloc_frozen_pages_noprof`), `mm_alloc`.

Cohort out-of-line reach: `__kmalloc_noprof` 498, `kmem_cache_alloc_noprof`
498, `kfree` 498, `kmem_cache_free` 498, `__alloc_frozen_pages_noprof` 498,
`__vmalloc_node_noprof` 79. Direct cohort callers: `kmem_cache_alloc_noprof`
19, `kfree` 35, `kmem_cache_free` 30.

### Smallest contract

An owned typed allocation entry: object type/version, extent, alignment, and
the free entry that consumes exactly that entry. The sentinel path
(`ZERO_OR_NULL_PTR`) and the `is_vmalloc_addr` dispatch in `kvfree` are the
clearest proof that the extent/class is not recoverable from the pointer: the
free primitive already consults global state to learn what it was given.

## vmalloc/vmap address space

### Invariant

The vmalloc region is a separate virtual address space with its own bookkeeping.
`__vmalloc_node_range_noprof` (`mm/vmalloc.c:3986`) builds a `struct vm_struct`
and a `struct vmap_area`; the latter is tracked in
`alloc_vmap_area` (`mm/vmalloc.c:2023`, callers `insert_vmap_area`) and the
interval/rbtree indices. `is_vmalloc_addr(x)` (`mm/vmalloc.c:79`) is a range
test against that space; `vmalloc_to_page` (`:799`) walks the kernel page
tables to find the frame backing a vmalloc address. Freeing requires
classifying the pointer first, which is why `kvfree` dispatches (previous
section). `struct vm_struct`/`vmap_area` correctness also depends on their
rbtree linkage, covered above.

### Cohort call sites

`__vmalloc_node_noprof` reach: 79 roots, direct callers
`__vmalloc_node_range_noprof` and `dup_task_struct` (`kernel/fork.c`, the
kernel stack — a case where the object's lifetime is tied to a task).
`vfree` is reached via `kvfree` only. `vmalloc_to_page` from `free_percpu`
(`mm/percpu.c:2232`).

### Smallest contract

A typed vmalloc-range entry: base/length in the vmalloc space, the `vm_struct`
owner, and permission to free it. Because `vmalloc_to_page` resolves through
page tables, the contract also fixes *which* address class the pointer is —
the same distinction the page-frame section requires for `__pa`.

## User-memory copies and user address validity

### Invariant

A user pointer is an integer that lies below `TASK_SIZE` for the current
thread; whether it maps, and whether reading it faults and is fixed up, are
global facts about the mm and the exception table.

* `access_ok` is `likely(__access_ok(addr, size))`
  (`include/asm-generic/access_ok.h:45`), where `__access_ok` is
  `(size <= TASK_SIZE_MAX) && (addr <= limit - size)` (`:31-45`) — an overflow-
  safe range test, with `TASK_SIZE_MAX = task_size_max()`
  (`arch/x86/include/asm/page_64_types.h:53`). x86_64 overrides it with
  `valid_user_address` (macro at `arch/x86/include/asm/uaccess_64.h:56`, used by
  the `__access_ok` override at `:100-108`).
* `get_user`/`__get_user` (`arch/x86/include/asm/uaccess.h:108`, `:131`) and
  `__put_user` (`:230`) expand to `__get_user_asm` (`:297`) with an
  exception-table fixup; the fixup is what makes a faulting user access a
  *defined* result, and it is invisible in the emitted copy.
* `raw_copy_from_user`/`raw_copy_to_user` →
  `copy_user_generic` (`arch/x86/include/asm/uaccess_64.h:119-147`) emit a
  `rep movsb` alternative with `call rep_movs_alternative` and are bracketed by
  `stac()`/`clac()` SMAP toggles (`arch/x86/include/asm/smap.h:45-48`,
  `:95-105`). No eBPF instruction enforces `TASK_SIZE`, the exception fixup,
  or SMAP: if a caller passes a kernel pointer, the instruction still runs.

### Cohort call sites

* Inlined `copy_user_generic` scope, `arch/x86/include/asm/uaccess_64.h:126`:
  16 cohort roots (`create_elf_tables`, `__x64_sys_fcntl`, `__x64_sys_newuname`,
  `__x64_sys_prctl`, `__x64_sys_prlimit64`, `__x64_sys_rt_sigaction`,
  `__x64_sys_wait4`, `copy_fpstate_to_sigframe`, `cp_new_stat`, `do_pipe2`,
  `override_release`, …).
* Inlined user-address check `uaccess_64.h:105`: 13 roots.
* Inlined SMAP toggle `arch/x86/include/asm/smap.h:47`: 17 roots.
* Out-of-line `_copy_from_user` (`include/linux/uaccess.h:208`): 14 cohort
  callers (`__x64_sys_execve`, `__x64_sys_fcntl`, `__x64_sys_mount`,
  `__x64_sys_prctl`; also `__x64_sys_prlimit64`, `__x64_sys_rt_sigaction`,
  `__x64_sys_rt_sigreturn`, `__x64_sys_sendfile64`, `copy_strings`,
  `memdup_user`, `restore_altstack`). `strncpy_from_user` 13
  (`__x64_sys_prctl`, `do_getname`); `strnlen_user` 7 (`copy_strings`,
  `create_elf_tables`, `strndup_user`).
* `copy_from_kernel_nofault` reach: 498 roots (used for kernel-side faulting
  probes); one cohort member calls it directly, `prepend` (`fs/d_path.c:57`,
  via `prepend_copy` `:48`), which reads a name that a concurrent rename may
  have unmapped. The kernel-side contract differs from the user-side one:
  `copy_from_kernel_nofault_allowed` (`arch/x86/mm/maccess.c:9-37`) admits only
  `vaddr >= TASK_SIZE_MAX + PAGE_SIZE`, non-vsyscall, canonical addresses, and
  the body is a `pagefault_disable()` region (`mm/maccess.c:21-52`) whose
  `__get_kernel_nofault` (`include/linux/uaccess.h:536-548`) is an
  exception-table probe. So the kernel copy's trusted fact is "the *source
  arithmetic* was checked once by the caller (`access_ok`-like `allowed`), and
  every access inside is fault-tolerated", not a `TASK_SIZE` bound.
* Idem for writes: `uaccess.h:0` 215 sites, `ucopysize.h:0` 64.

### Smallest contract

A typed user range entry: base+length known `< TASK_SIZE` for the faulting
task, plus the declared fault policy (fault-fixed-up vs fail). The copy
instruction and the loop stay as emitted; the entry replaces the missing
`TASK_SIZE` and exception-table facts.

## Tagged and encoded pointers

### Invariant

Two live encodings in this configuration use the low bits of a pointer as
flags, so the stored value is not a dereferenceable pointer until decoded.

* **Encoded pages.** `encode_page(page, flags)` is
  `(struct encoded_page *)(flags | (unsigned long)page)` with
  `ENCODED_PAGE_BITS = 3` (`include/linux/mm_types.h:240-257`);
  `encoded_page_flags`/`encoded_page_ptr` mask the bits back out (`:260-268`).
  The invariant is that the page is at least 8-byte aligned and that the flags
  occupy only the documented bits. Used in the TLB-gather batch:
  cohort inlined sites `mm_types.h:257` (`__tlb_remove_folio_pages_size`, 3) and
  `:262` (`tlb_flush_mmu` 2, `release_pages` 1).
* **Folio mapping tag.** `folio_test_anon` is
  `(folio->mapping & FOLIO_MAPPING_ANON) != 0` with `FOLIO_MAPPING_ANON = 0x1`
  (`include/linux/page-flags.h:711`, `:715-718`). The low bit of `mapping` is
  the discriminant; a raw `mapping` value is not a valid anon_vma pointer.

### Smallest contract

A producer/storage contract relating bits, alignment, mask, alternatives and
pointee type, with a dominating discriminator selecting the pointer case — the
form already stated in [tagged-pointers](tagged-pointers.md). The residue here
is that the *alignment* (hence the number of free bits) is a global property of
the allocator (`struct page` alignment, `mapping` alignment), which the decoder
cannot check.

## Preemption, barriers and atomic RMW

### Invariant

These are the lowest-level trusted primitives; the higher sections are built
from them.

* `preempt_disable`/`preempt_enable` are `preempt_count_inc()` + `barrier()`
  (`include/linux/preempt.h:211-215`) implemented as a `%gs` add on
  `__preempt_count` (`arch/x86/include/asm/preempt.h:78-80`); the
  decrement-and-test that can reschedule is `GEN_UNARY_RMWcc("decl", …)`
  (`:93-95`). The invariant is that the count is per-CPU, non-negative in the
  balanced case, and that reaching zero is the only point at which preemption
  is legal — none of which the RMW states.
* Memory barriers: `smp_mb`/`smp_rmb`/`smp_wmb` (`include/asm-generic/barrier.h:99-107`)
  compile to the locked-`addl` sequence `__smp_mb`
  (`arch/x86/include/asm/barrier.h:53`) and to plain compiler barriers when
  `CONFIG_SMP` is off. The invariant is ordering between CPUs, invisible to
  both the stock verifier's memory model and (for the plain `barrier()` form)
  the instruction stream.
* Atomic RMW: `arch_atomic_inc`/`arch_atomic_dec` and
  `arch_atomic_dec_and_test` (`arch/x86/include/asm/atomic.h:51-70`) are
  `lock`-prefixed instructions returning condition codes. The invariant is
  that the CAS loop or the locked RMW observes a value another CPU wrote —
  atomicity is not a verifier-recognized property of the bytecode.
* `test_bit`/`set_bit`/`clear_bit` (`include/linux/bitops.h:60`,
  `arch/x86/include/asm/bitops.h:230`) — the invariant is that the bit index
  is in range and that the word is the intended one; `bit_spin_lock`
  (`include/linux/bit_spinlock.h:28-89`) additionally uses a bit as a spinlock,
  so the word is both state and lock.

### Smallest contract

Per-primitive typed entries: the per-CPU counter location for
preemption (`current CPU`, non-negative), the ordered-pair relation for
barriers, and the shared-object identity for atomic RMW. These are the
coarsest entries in the table and the ones every other section inherits, since
RCU read-side sections, per-CPU references and refcounts all rest on them.

## Lock acquisition and release

### Invariant

3,163 census `lock_acquire` sites across 258 cohort roots and 2,400
`lock_release` sites across 274 roots. The lowering itself is
[locking.md](locking.md) (a compiled closure with stock guard state); what the
census sees are the shapes it must cover, none of which states the property a
caller needs:

* **Spinlock word.** the `spin_lock`/`spin_lock_irq` inlines that call
  `raw_spin_lock`/`raw_spin_lock_irq` (`include/linux/spinlock.h:342-372`,
  130 + 27 inlined sites), qspinlock slowpath (`kernel/locking/qspinlock.c`,
  60 sites; top root `queued_spin_lock_slowpath` 327) and `bit_spin_lock`
  (`include/linux/bit_spinlock.h`).
* **Sleeping locks.** `mutex_lock` (`kernel/locking/mutex.c:319`, 44 sites),
  rwsem readers/writers (`kernel/locking/rwsem.c`, 85 sites; roots
  `ldsem_down_read` 254, `down_read_killable` 133, `down_read` 129,
  `down_write_killable` 79, `down_write` 75).
* **Atomic-CAS loops used as locks** (`arch/x86/include/asm/atomic.h:107`, 50
  sites) — counted here and in the unbounded-loop section below.

The invariant the acquire instruction does not carry: the lock covers an
object whose extent outlives the region, the acquisition is matched by a
release (or `trylock`/killable failure path) on **every** path, and for the
sleeping forms the acquiring context is sleepable. The mode (shared vs
exclusive, interrupt-saving vs not) is part of the guard, not of the word.

### Smallest contract

A per-acquisition guard token naming `(lock object, mode)`, produced by the
acquire and consumed exactly once by the matching release, with the extent and
sleepability obligations attached to the guard rather than to the lock word.
IRQ-saving modes reuse the interrupt-state depth token of the next section;
their residue is that depth, not the lock.

## Interrupt state (IRQ flags)

### Invariant

`local_irq_save`/`local_irq_restore` (`include/linux/irqflags.h:214-228`) and
`local_irq_disable`/`enable` (`:200-212`) manipulate the CPU's interrupt-enable
bit. On x86_64 `arch_local_irq_save` reads and *clears* `EFLAGS.IF`
(`arch/x86/include/asm/irqflags.h:125-130`, via `native_save_fl` and
`native_irq_disable` = `cli` at `:35-37`), while `arch_local_irq_restore`
(`:156-160`) re-enables only if the saved flags said interrupts were on
(`arch_irqs_disabled_flags`, `:144-146`). The census records these precisely:
206 inlined `irqflags.h` sites, 74 at `:146`, 49 at `:42` (`sti`), 45 at `:37`
(`cli`), 37 at `:26`.

Two global facts are invisible in the emitted `cli`/`sti`/`pushf;pop`:

(1) interrupts can be disabled **nested** inside spinlock IRQ variants and
preemption-off regions, so a save/restore pair is correct only if it dominates
the matching restore on every path; (2) the flags value is a *live* EFLAGS
snapshot, therefore a restore after the field was overwritten by another
save/restore re-enables at the wrong depth. Also, unlike `preempt_disable`,
the interrupt-count is not part of `__preempt_count`, so the verifier cannot
infer one from the other.

Spinlock IRQ variants bundle the same invariant with the lock:
`spin_lock_irq` (`include/linux/spinlock.h:369-372`, calls
`raw_spin_lock_irq`), `spin_unlock_irq` (`:399-402`),
`spin_unlock_irqrestore` (`:405-408`); census `lock_interrupt_state` sites:
154 inlined `spinlock.h`, 48/46 at `:408` (`_raw_spin_unlock_irqrestore`),
34/34 at `:402`, 27/27 at `:372`. Their residue is the save/restore depth,
not the lock word (the lock word is [locking](locking.md)).

### Smallest contract

A interrupts-enabled-depth token: `save` produces it, `restore` consumes
exactly one, and the region between them is a non-preemptible,
non-interruptible critical section. `cli`/`sti` alone names no depth; the
contract is the token, matched per path.

## Sequenced global state

### Invariant

Three cohort clusters share one shape: a global object that is read without
taking the writer's lock, with safety restored by a *published sequence*
rather than by mutual exclusion.

* **seqcount / seqlock.** `write_seqcount_begin` (`include/linux/seqlock.h:492`)
  and the raw form publish through `do_raw_write_seqcount_begin`/`_end`
  (`:429-433`, `:450-455`, `s->sequence++` bracketing `smp_wmb()`). A reader
  must pair `read_seqcount_begin` with `read_seqcount_retry`; a seqlock
  (`DEFINE_SEQLOCK`) additionally excludes writers from each other.
  `mount_lock` (`fs/namespace.c:127`) is such an object; the path walkers read
  it and retry (`:743` `read_seqretry`), and rename (`d_move`) writes it under
  `write_seqlock` (`:190-195`). Cohort roots that touch it:
  `__legitimize_mnt`, `attach_recursive_mnt`, `path_mount` (census writes at
  `seqlock.h:432`/`:453`).
  `timekeeper_data` is written under `write_seqcount_begin(&tkd->seq)`
  (`kernel/time/timekeeping.c:796`) from `timekeeping_update_from_shadow` and
  `__timekeeping_advance` (41 census writes; the `seqlock.h:432` write is the
  sequence update itself).
* **Per-CPU softirq pending bitmask.** `set_softirq_pending`/`or_softirq_pending`
  (`include/linux/interrupt.h:529-530`) are `__this_cpu_write`/`__this_cpu_or`
  on `local_softirq_pending_ref`; the invariant is "this CPU's pending set is
  only touched with interrupts disabled on the same CPU" (the `or` is a
  read-modify-write that preemption/IRQ would otherwise split). Cohort roots:
  `raise_softirq`/`kick_pool` (`kernel/softirq.c:803`), `set_softirq_pending(0)`
  in `handle_softirqs` (`:604`), plus `hrtimer_run_queues`,
  `update_process_times`.
* **Interrupt-time register snapshot.** `set_irq_regs`
  (`include/asm-generic/irq_regs.h:24-30`) saves the previous `__irq_regs` and
  installs the new one via `__this_cpu_write`; the returned old value *is* the
  restore obligation. Cohort roots `__common_interrupt`,
  `__sysvec_apic_timer_interrupt`.

### Smallest contract

Sequence-published state: read side gets a `(value, sequence)` pair and a
`retry` obligation; write side is a single-writer entry that brackets its
updates with the publication barriers. For the per-CPU variants the contract
is the per-CPU instance entry of the first section plus the local
interrupts-disabled token of the interrupt section — which is why these three
are catalogued together: they are the clearest cases where the contract is a
*protocol* between two functions rather than a property of either one.

## Lazy TLB and FPU register ownership

### Invariant

Two x86_64 per-CPU ownership facts that the verifier cannot see from a single
function:

* **Lazy TLB.** A kernel thread has `mm == NULL` and borrows the previous
  task's `active_mm`. The invariant is the reference split:
  `kthread_use_mm` (`kernel/kthread.c:1615-1656`) takes `mmgrab(mm)` (`:1629`)
  before publishing `tsk->active_mm = mm; tsk->mm = mm` (`:1635-1636`) under
  `task_lock` with `local_irq_disable()` (`:1631-1633`), then
  `mmdrop_lazy_tlb(active_mm)` (`:1654`); `tsk->active_mm` and `tsk->mm` are
  *not* the same reference and must not be dropped as one. The
  `WARN_ON_ONCE(tsk->mm)` (`:1621`) and the comment at `:1624-1627` state the
  rule. None of `kthread_use_mm`, `use_mm`, `switch_mm`,
  `membarrier_update_current_mm` is in the cohort, so this is a
  used-by-not-executed primitive for the BusyBox image.
* **FPU register ownership.** `fpu_fpregs_owner_ctx` (`arch/x86/kernel/fpu/core.c:58`)
  is a per-CPU `struct fpu *` that says which task's register image is
  currently live in the hardware. `fpregs_state_valid` is exactly
  `fpu == this_cpu_read(fpu_fpregs_owner_ctx) && cpu == fpu->last_cpu`
  (`arch/x86/kernel/fpu/context.h:36-39`), and `fpregs_deactivate`/
  `fpregs_activate` (`:41-51`) write it. The invariant is documented in
  `context.h:11-22`: **any** code that clobbers the FPU registers or writes the
  in-memory image must invalidate the pairing, else a later
  `fpregs_state_valid` reuses stale registers. Cohort roots that write it or
  the paired `last_cpu`: `kernel_fpu_begin_mask`, `fpu__drop`,
  `fpregs_mark_activate`, `fpu__restore_sig`, `fpu_clone`,
  `copy_fpstate_to_sigframe`.

Both are the "current task owns a resource" shape: a per-CPU word plus a task
field that must be updated together, with the update ordered relative to
context switch.

### Smallest contract

A task-owned-resource entry naming `(resource, owner, cpu)` plus the
acquire/release pair that installs and clears it, and the requirement that the
switch path is the only writer. For the lazy TLB the resource is the mm
reference (the refcount entry of the refcount section); for the FPU it is the
register image.

## Dynamic dispatch (indirect calls) — compiled, not trusted

### Invariant

**Not a trusted-primitive candidate.** 211 census `indirect_call` sites across
138 cohort roots are calls through a pointer field that no direct-edge closure
can see, but [design.md:91-100](../../../docs/design.md) compiles them rather than
assuming them: a call through field `f` of type `T` (an ops-table method, a
stored callback) has as target set every function stored into `T.f` —
initializers, stores found in the IR, and registrations recorded in the effect
ledger — every target is verified against the BTF prototype of `T.f`, and the
call compiles to a dispatch over that set (a bound direct call when the set has
one member). Where stored values cannot be traced to a field, the same analysis
applies to the value flow; a call whose target set is not closed is not
admitted. Linux's own mutable bindings (static calls, including tracepoint call
sites) are also runtime bindings, not trusted primitives
([design.md:80-90](../../../docs/design.md)): they compile to bound direct calls whose
prototype is the BTF type of the definition, whose target set comes from the IR
(initializer, every update site) plus the effect ledger, and whose update is
published like a component switch. The 8-byte trampolines are not compiled.

Cohort shapes and where their target sets come from:

* **Operations/ops-table dispatch.** `ops->release(pipe, buf)`
  (`include/linux/pipe_fs_i.h:273`, 8 sites; `n_tty_write` 5 roots,
  `do_output_char` 4) and `buf->ops->confirm(pipe, buf)` (`:286`);
  `desc->handle_irq(desc)` (`include/linux/irqdesc.h:186`, `handle_edge_irq` 6).
  Target set: `pipe_buf_operations.release` stores and `irq_desc.handle_irq`
  stores.
* **VFS method call.** `dentry->d_op->d_revalidate(dir, name, dentry, flags)`
  (`fs/namei.c:1030`, 6 sites across `lookup_fast`, `lookup_open`, `pick_link`,
  `vfs_readlink`). Target set: `dentry_operations.d_revalidate` stores.
* **Callback stored in an object.** `call->fn(call->arg)`
  (`include/linux/delayed_call.h:28`, 4 sites); `data->func(data, rq_clock(rq),
  flags)` (`kernel/sched/sched.h:3504`, 11 sites) — the latter is a static
  call (`sched_class` ops), so its binding is the runtime's.
* **Architecture/indirect ops.** `smp_ops.smp_send_reschedule(cpu)`
  (`arch/x86/include/asm/smp.h:90`), `clock->read(clock)`
  (`kernel/time/timekeeping.c:299`, `struct clocksource` method).

Workstream SC owns the typed lowering: [DISCOVERY.md](../../archive/experiments/sc-static-calls/DISCOVERY.md)
(374 keys / 602 call sites / 104 source update sites discovered from canonical
IR and BTF), [MEASUREMENT.md](../../archive/experiments/sc-static-calls/MEASUREMENT.md)
(53 functions still unresolved after adding target dependencies),
[CLOSURE-TEST.md](../../archive/experiments/sc-static-calls/CLOSURE-TEST.md) (both
selections admitted, 1,024 cases match). Workstream I (`archive/experiments/i-indirect/`)
covers the non-static indirect edges.

### Smallest contract

None on the callee; the contract is compiler-side. A `(T, f)` dispatch entry
carries the verified target set and the BTF prototype of `T.f`, and publishing
a component that stores a new function into `T.f` republishes the dispatch with
it. This entry is produced by compilation, so it is not part of the trusted
residue this document catalogues.

## Loops with no static bound, and unproven RCU pointer loads

### Invariant

Two census classifiers mark obligations the verifier meets by *assuming* a
global property, rather than by a contract on a primitive:

* **`loop_no_static_bound`** — 552 sites across 264 cohort roots, all labelled
  "ScalarEvolution has no constant maximum backedge count". The top carriers
  are the atomic `cmpxchg`/`try_cmpxchg` loops (`arch/x86/include/asm/atomic.h:107`,
  18 sites; `atomic64_64.h:101`, 6 — the `__raw_cmpxchg` macro at
  `arch/x86/include/asm/cmpxchg.h:85` retries until the compare succeeds),
  `read_seqbegin` (`include/linux/seqlock.h:838`, 17 — the retry loop is in the
  caller's `read_seqretry`), `_find_next_bit`/`find_next_bit`
  (`include/linux/find.h:68`, 7) and `bit_spin_lock`
  (`include/linux/bit_spinlock.h:41`, 6). The invariant is *termination*: the
  lock word is released, the sequence changes, the bit is cleared, the object
  is eventually free. A bound on the loop exists only in the kernel's
  concurrency argument, never in the loop's own SSA form.
  The pilot lowering for exactly this shape is
  [constant-loop-counts](constant-loop-counts.md): where ScalarEvolution
  reports an exact, unpredicated constant backedge count (the `blake2s` SSSE3
  table loop), the latch condition is replaced by a counter so the stock
  verifier prunes the backedge, with no bound or semantic change. The 552
  sites differ from that pilot in the other direction: ScalarEvolution reports
  *no* constant maximum for them.
* **`rcu_pointer_load_candidate`** — 119 sites across 51 cohort roots, each a
  `READ_ONCE` pointer load "in a function containing RCU evidence; region not
  proven": `READ_ONCE(head->next) == head` (`include/linux/list.h:404`),
  `READ_ONCE(h->first)` (`:1021`), `READ_ONCE(ssp->srcu_ctrp)`
  (`include/linux/srcutree.h:292`), `list_next_or_null_rcu`
  (`include/linux/sched/signal.h:721`) in `release_task`/`__send_signal_locked`
  (10 sites each). Here the census sees the *symptom* of an RCU read section
  but cannot prove the region; the obligation is exactly the read-side
  contract of the RCU section, so this class is where that contract is
  actually consumed.

### Smallest contract

For a bounded loop: a termination/wait-freedom entry for the object it spins
on (`(object, release event)`), replacing "the compare eventually succeeds".
For an unproven RCU load: the typed reader entry of the RCU section, whose
validity window must be stated for this particular load rather than inferred
from a nearby RCU call.

## Allocation escape and interior pointer traversal

### Invariant

Two census classes show the allocation and `container_of` contracts as they are
actually consumed by a caller:

* **`allocation_escape`** — 102 sites across 28 cohort roots, i.e. a fresh
  allocation whose only surviving reference is an unresolved memory or object
  field: `alloc_vfsmnt` (17), `copy_signal` (9), `dup_fd` (8),
  `__anon_vma_prepare`/`anon_vma_fork` (7 each), `alloc_pipe_info` (7),
  `__d_alloc` (6), `__send_signal_locked` (5). The census `unresolved_memory`
  label means the escape target is not a named global; the invariant is that
  the receiving field carries the same typed-allocation entry the allocator
  issued, together with its free entry. This is precisely the typed
  allocation/free contract, observed from the caller side.
* **`pointer_traversal_candidate`** — 1,168 sites across 176 cohort roots:
  loads through `field:struct.list_head[0,1]` (67),
  `field:struct.anon.22.11076[0,2]` (64, the folio mapping encoding),
  `field:struct.vm_area_struct[…]` (86 combined), `field:struct.zone[0,19,*]`
  (33), plus 65 `stack` bases. Top carriers `sched_balance_rq` (96),
  `copy_page_range` (68), `__zap_vma_range` (60), `get_page_from_freelist`
  (57), `release_task` (52), `dereference`-style walks in `d_walk` (23). Each
  is a pointer obtained by field projection and followed; the invariant is the
  `container_of`/linkage one plus, for the folio case, the compound-page
  encoding of the page/folio section.

### Smallest contract

The traversal class needs nothing new beyond the entries already catalogued
(`container_of` recovery for the projected field, read-side window if the field
is RCU-published); the escape class needs the allocation entry to travel with
the stored field rather than dying at the function boundary. Both are listed
here because the census classes exist and must be accounted for, not because
they need a distinct primitive.

## Index

| Section | Operation | Global invariant (source) | Cohort exposure |
| --- | --- | --- | --- |
| Per-CPU instance addressing | `%gs` operand, `this_cpu_ptr`, `per_cpu_ptr` | `__per_cpu_offset`/GS base selects this CPU's instance | 1,121 explicit `%gs`; 116 `__per_cpu_offset` |
| RCU dereference and grace periods | `rcu_dereference`, `rcu_read_lock/unlock`, `call_rcu`, `synchronize_rcu` | read side = non-preemptible region; grace period waits for all CPUs | 69 roots at `rcupdate.h:110`; 616 `call_rcu` reach |
| Page frame and address conversions | `__pfn_to_page`, `page_to_pfn`, `__pa`, `__va`, `page_address` | vmemmap array + direct-map-address class | inlined in `handle_mm_fault`, `copy_page_range`, … |
| Page/folio refcount and compound recovery | `folio_get/put`, `_compound_head` | live mem_map head; allocator-maintained `compound_info` | 15 roots at `mm.h:2128`; 23 at `page-flags.h:231` |
| Object refcounts and destruction | `refcount_t`, `kref`, `dput`, `fput`, `put_pid` | ownership; destructor typing | `dput` 24, `fput` 24 direct callers |
| List/tree link recovery | `container_of`, `list_entry`, `rb_entry` | node embedded in a live object of the right type | 205 inlined GEP sites |
| Linkage maintenance | `list_add/del`, `rb_insert_color`, `rb_erase` | membership in the collection | `rb_insert_color`/`rb_erase` 510 roots each |
| Typed allocation and free | `kmalloc`, `kmem_cache_alloc/free`, `kfree`, `alloc_pages` | allocator-side extent/type/order | 498 roots; 67 roots with sinks |
| vmalloc/vmap | `__vmalloc_node_range`, `is_vmalloc_addr`, `vmalloc_to_page` | separate virtual space + page-table backing | `__vmalloc_node_noprof` 79 roots |
| User copies | `get_user/put_user`, `copy_user_generic`, `access_ok` | `< TASK_SIZE` + exception-table fixup + SMAP | 16 roots at `uaccess_64.h:126`; `_copy_from_user` 14 |
| Tagged/encoded pointers | `encode_page`, `folio_test_anon` | alignment frees the flag bits | `mm_types.h:257` 3, `:262` 3 |
| Interrupt state | `local_irq_save/restore`, `_raw_spin_lock_irq` | EFLAGS.IF depth; nested save/restore dominance | 206 irqflags sites; 206 lock_interrupt_state |
| Preemption, barriers, atomics | `preempt_disable`, `smp_mb`, locked RMW, `test_bit` | per-CPU count; cross-CPU ordering | `__preempt_count` 433 writes |
| Lock acquisition/release | `spin_lock`, `mutex_lock`, `down_read/write`, `bit_spin_lock` | guarded object outlives the region; release on every path; sleepable context for sleeping modes | 3,163 acquire / 2,400 release sites |
| Sequenced global state | `read_seqcount_begin/retry`, `mount_lock`, `or_softirq_pending`, `set_irq_regs` | published sequence + retry; per-CPU bitmask under local IRQ-off | `mount_lock` 3 roots; `timekeeper_data` 41 writes |
| Lazy TLB / FPU ownership | `kthread_use_mm`, `fpregs_activate`, `fpregs_state_valid` | per-CPU owner word paired with a task field; switch path is sole writer | 7 cohort writes to `fpu_fpregs_owner_ctx` |
| Dynamic dispatch | ops-table / VFS method / stored callback indirect calls | compiled: target set of `T.f` from stores + effect ledger; single member → direct call | 211 sites in 138 roots; workstream SC 374 keys / 602 sites |
| Unbounded loops | `cmpxchg` retry, `read_seqretry`, `find_next_bit`, `bit_spin_lock` | termination: the competing writer/bit eventually releases | 552 sites in 264 roots |
| Unproven RCU loads | `READ_ONCE` pointer loads flagged with RCU evidence | the read-side validity window for this load | 119 sites in 51 roots |
| Allocation escape | fresh allocation stored only into an unresolved field | typed allocation entry travels with the stored field | 102 sites in 28 roots |
| Interior pointer traversal | projections through `list_head`, `vm_area_struct`, folio/zone encodings | `container_of`/linkage recovery; read-side window if RCU-published | 1,168 sites in 176 roots |

The contracts above are design; the last three sections state their measured
state: `## Admitted closure pilots as evidence` (which classes an admitted
closure actually exercises), `## Near-admission roots and their blocking
primitive` (which root each contract would unblock next), and the recorded
first-failure table at the end of that section (the raw stage each contract
must clear).

### Census class to entry map

Every census class of the cohort appears exactly once; the "Section" column
names where it is treated. `native_effect:*` entries are the same classes
counted through their native effect rather than a second family.

| Census class | Sites | Treated in |
| --- | ---: | --- |
| `reference_count` | 5,169 | Object refcounts; Page/folio refcount |
| `list_or_tree` | 4,361 | Linkage maintenance |
| `kernel_field_write` | 3,579 | Open list item 6 (enclosing type/lifetime) |
| `lock_acquire` | 3,163 | Lock acquisition and release |
| `rcu` | 2,491 | RCU dereference and grace periods |
| `lock_release` | 2,400 | Lock acquisition and release |
| `user_copy` | 2,380 | User-memory copies |
| `free` | 2,074 | Typed allocation and free |
| `per_cpu` | 1,846 | Per-CPU instance addressing |
| `allocation` | 1,794 | Typed allocation and free |
| `pointer_traversal_candidate` | 1,168 | Interior pointer traversal |
| `lock_interrupt_state` | 787 | Interrupt state |
| `kernel_global_write` | 630 | Open list item 5 |
| `interrupt_state` | 578 | Interrupt state |
| `loop_no_static_bound` | 552 | Unbounded loops |
| `tagged_pointer_candidate` | 418 | Tagged/encoded pointers; Open list item 4 |
| `container_of_candidate` | 318 | List/tree link recovery |
| `indirect_call` | 211 | Dynamic dispatch |
| `rcu_pointer_load_candidate` | 119 | Unproven RCU loads |
| `allocation_escape` | 102 | Allocation escape |
| `user_copy_candidate` | 101 | Open list item 3 |

## Open / incomplete

Not yet measured to closure-completeness:

1. Numeric cohort counts in this document are census counts, not closure
   admission counts; per-primitive caller lists are exhaustive only for the
   out-of-line callees enumerated with `call_graph` reach. The census records
   inlined primitives via debug scopes, so a primitive inlined into a body
   without such a scope is counted only if some cohort body carries it.
2. `copy_to_kernel_nofault` has 0 cohort callers in this image, so its
   exception-table entry (mirror of `copy_from_kernel_nofault`) is stated only
   by symmetry, not by a measured call site.
3. `user_copy_candidate` (101 sites, 33 roots) is not given its own section:
   its evidence is "inline exception-table access (may be a kernel probe)" and
   the top roots are signal-frame and FPU paths (`x64_setup_rt_frame` 34,
   `fpu__restore_sig` 7, `start_thread` 6) — the kernel probing a user frame,
   i.e. the user-copies discipline, not a second primitive. Its 22 sites at
   `arch/x86/include/asm/uaccess_64.h:126` are the ones already covered.
4. `tagged_pointer_candidate` (418 sites, 99 roots) is covered by the
   tagged/encoded pointers section; its top file
   `include/linux/page-flags.h:231` (33 sites) is the bit-0 tail decode of
   `_compound_head`, the same carrier recorded there.
5. `kernel_global_write` is 630 sites over 84 distinct globals. It is not a
   separate primitive: 433 sites are `__preempt_count` (the preemption
   section), and the named non-per-CPU remainder is already placed —
   `timekeeper_data` 41 and `mount_lock` 11 (sequenced global state),
   `fpu_fpregs_owner_ctx` 7 (lazy TLB/FPU), `__softirq_pending` 6 and
   `__irq_regs` 4 (sequenced state / interrupt state). The residual is a long
   tail: 78 globals with at most 4 sites each (127 sites), 47 of them with one
   site. Each is a plain scalar or lock write whose invariant is the aliasing
   and persistence of that named global, i.e. the same "one live writer set
   per epoch" obligation as the sequenced section rather than a new entry.
6. `kernel_field_write` (3,579 sites, 597 roots, the largest structural
   class) is a *field* write, so its obligation is the enclosing object's type
   and lifetime — the same `container_of`/typed-allocation entries as the
   list/tree and allocation sections, plus the field's own encoding
   (tagged/compound for `struct.page`, per-CPU for `task_struct` fields). It
   needs no entry of its own; it is the class whose volume motivates those
   entries.

## Admitted closure pilots as evidence

`experiments/m2-busybox-set/closure-outcomes.json` (52 component-closure
results, 98 admitted source functions at the time of writing; the census below
is over the admitted bodies in `census.json`) discharges the contract of a
section only where an admitted closure actually contains the operations of
that section. The two sizes agree on purpose: [IDIOMS.md](../../../experiments/m2-busybox-set/IDIOMS.md)
reports 98 confirmed closure-complete *ELF function symbols* of the 21,462
denominator, while `closure-outcomes.json` names 98 admitted source functions
across its 52 results; the difference in what is counted is the IR-only helpers
(`__sw_hweight32`, `__sw_hweight64`, `memcpy_orig`, `memset_orig`, `copy_page`,
…) that are closure dependencies but not symbols in the denominator. Grouping
the 98 admitted bodies by census class gives:

| Census class | Sites / roots in cohort | Admitted pilots carrying it |
| --- | --- | ---: |
| `kernel_field_write` | 3,579 / 597 | 31 |
| `reference_count` | 5,169 / 131 | 6 |
| `kernel_global_write` | 630 / 224 | 6 |
| `container_of_candidate` | 318 / 122 | 3 |
| `tagged_pointer_candidate` | 418 / 99 | 3 |
| `list_or_tree` | 4,361 / 260 | 2 |
| `per_cpu` | 1,846 / 460 | 2 |
| `loop_no_static_bound` | 552 / 264 | 1 |
| `lock_acquire` | 3,163 / 258 | 0 |
| `lock_release` | 2,400 / 274 | 0 |
| `rcu` | 2,491 / 97 | 0 |
| `user_copy` | 2,380 / 34 | 0 |
| `allocation` | 1,794 / 74 | 0 |
| `free` | 2,074 / 93 | 0 |
| `pointer_traversal_candidate` | 1,168 / 176 | 0 |
| `lock_interrupt_state` | 787 / 100 | 0 |
| `interrupt_state` | 578 / 42 | 0 |
| `indirect_call` | 211 / 138 | 0 |
| `rcu_pointer_load_candidate` | 119 / 51 | 0 |
| `allocation_escape` | 102 / 28 | 0 |
| `user_copy_candidate` | 101 / 33 | 0 |

The pilots that do carry a class are named in `closure-outcomes.json`; e.g.
`__file_ref_put`, `__file_ref_put_badval`, `refcount_dec_if_one`,
`refcount_warn_saturate` and `rb_iter_head_event` for `reference_count`,
`folio_anon_vma`/`folio_mapping`/`page_address_in_vma` for tagged pointers,
`arch_scale_cpu_capacity`/`arch_set_cpu_capacity` for per-CPU addressing, and
`__anon_vma_interval_tree_augment_rotate` / `free_vmap_area_rb_augment_cb_rotate`
for `container_of` recovery. Seven admitted bodies (`__sw_hweight32`,
`__sw_hweight64`, `blake2s_compress_ssse3`, `copy_page`, `int3_selftest_callee`,
`memcpy_orig`, `memset_orig`) are IR-only lifted helpers with no census row and
carry no class here.

Neither column is a cohort-root admission. Only 18 of the 98 admitted bodies
are roots of the 1,012-function cohort; re-grouping by the union closure of
those 18 roots gives the reachable set that a cohort caller could actually be
relieved by:

| Census class | Admitted bodies carrying it | Of which reachable from an admitted cohort root |
| --- | ---: | ---: |
| `kernel_field_write` | 31 | 6 |
| `reference_count` | 6 | 2 (`__file_ref_put`, `__file_ref_put_badval`) |
| `kernel_global_write` | 6 | 2 (`calc_global_load`, `calc_global_load_tick`) |
| `container_of_candidate` | 3 | 2 (rbtree augment callbacks) |
| `list_or_tree` | 2 | 2 (`is_mergeable_anon_vma`, `reusable_anon_vma`) |
| `loop_no_static_bound` | 1 | 1 (`set_normalized_timespec64`) |
| `per_cpu`, `tagged_pointer_candidate` | 2, 3 | 0 (admitted bodies, but no admitted cohort root reaches them in this graph) |

So `per_cpu` and `tagged_pointer_candidate` have admitted bodies but no
admitted cohort-root path in the current graph, and `reference_count` reduces
to the file-refcount pair once restricted to cohort roots. Every class at 0 in
the first table is at 0 in both.

Reading: the only classes any admitted closure *exercises* are list/tree
recovery, refcount destruction, container-of recovery (rbtree augment
callbacks), plain field writes and one unbounded loop; of those, only the
list/tree, file-refcount, container-of and loop classes sit on an admitted
cohort-root path. Lock, RCU, user-copy, allocation/free, interrupt state,
indirect call, per-CPU addressing and the tagged/traversal candidates all have
0 admitted closures exercising them, so their contracts are stated from the
census and source and remain undischarged on this cohort. Each such section
still needs its own closure pilot whose admitted body actually performs the
operation; inheriting the header's inlines is not evidence.

## Near-admission roots and their blocking primitive

The same source closure view is recorded from the other end in
[IDIOMS.md](../../../experiments/m2-busybox-set/IDIOMS.md) `## Smallest closures
missing one or two function proofs`: 240 candidate roots with a direct closure
short of one or two source bodies. Of the 22 roots short exactly one proof, the
9 whose `Own/closure idiom blockers` column names a class from this file are
the concrete next contracts to discharge:

| Root (one proof short) | Blocking primitive class |
| --- | --- |
| `alps_decode_dolphin` | `kernel_field_write` |
| `check_vma_flags` | `per_cpu` |
| `ktime_get_coarse_ts64` | `kernel_field_write`, `loop_no_static_bound` |
| `rb_validate_buffer` | `loop_no_static_bound`, `reference_count` |
| `sparse_init_subsection_map` | `loop_no_static_bound`, `pointer_traversal_candidate` |
| `vrm_stat_account` | `kernel_field_write`, `per_cpu` |
| `tk_set_wall_to_mono` | `kernel_field_write`, `kernel_global_write`, `loop_no_static_bound` |
| `ring_buffer_discard_commit` | `kernel_field_write`, `kernel_global_write`, `list_or_tree`, `loop_no_static_bound`, `per_cpu`, `pointer_traversal_candidate`, `reference_count`, `tagged_pointer_candidate` |
| `__memcpy` | `loop_no_static_bound`, `tagged_pointer_candidate` |

Class frequency over those 9 rows: `loop_no_static_bound` 6,
`kernel_field_write` 5, `per_cpu` 3, `tagged_pointer_candidate` 2,
`reference_count` 2, `pointer_traversal_candidate` 2, `kernel_global_write` 2,
`list_or_tree` 1. The remaining 13 one-proof-short roots name "None detected"
(compilation/link/entry proof absent), and all three two-proof-short roots
(`bpf_ktime_get_coarse_ns`, `__trace_event_discard_commit`, `fixup_bad_iret`)
carry `loop_no_static_bound` among their blockers. This is the ordering signal
for which primitive contract to write next: the unbounded-loop termination
entry blocks the most near-admitted roots, and it is the one class each of the
other sections' own pilot tables already reaches.

Note the direction: `ring_buffer_discard_commit` alone carries eight of the
twenty-one classes, so a single root can demand several of the contracts above
before its closure admits — the sections are not independent prerequisites.

Each contract above has a recorded first stock-verifier failure at the same
primitive; these rows are the raw stages from
[IDIOMS.md](../../../experiments/m2-busybox-set/IDIOMS.md) `## Source-selection
compiler failures` and `## Rejected fixture contexts`, restated per section
(the obligation names and raw failures are the file's, not paraphrases):

| Section the failure pins | Recorded stage / raw failure | Root(s) |
| --- | --- | --- |
| RCU read side | `compile/mc_lowering/unsupported_inline_assembly`; obligations `current_cpu_storage` 4, `trap` 1, `atomic_cmpxchg` 1, `scheduler_assembly_call` 2; machine dependency `preempt_schedule_thunk` | `bpf_rcu_read_lock`, `get_task_cred`, `bpf_rcu_read_unlock` |
| User-memory copies | `compile/mc_lowering/unsupported_inline_assembly`; obligations `runtime_user_address_limit` 2, `user_access_state` 5, `speculation_barrier` 1, `faulting_user_load` 2, `user_pointer_clipping` 1, `user_copy_alternative_and_fixup` 1; machine dependency `rep_movs_alternative` | `_copy_from_user`, `check_zeroed_user` |
| Tagged/encoded pointers | `load/low_tag_projection_missing`; `` `R5 bitwise operator &= on pointer prohibited` `` (variant `load/decoded_pointer_offset_range`: `` `R4 min value is negative…` ``) | `page_address_in_vma` |
| Tree link recovery (parent colour) | `load/source_parent_color_decode`; `` `R0`/`R4 bitwise operator &= on pointer prohibited` `` | `rb_next_postorder` |
| Reference counts / unbounded loops | `load/record_cursor_alignment`; `` `misaligned stack access off (0xffffffffffffffc0; 0x7)+0 size 4` ``; `load/source_copy_bounds`: `` `invalid variable-offset read from stack…` `` | `rb_validate_buffer`, `rb_iter_head_event` |
| Field writes | `compile/source_write_declaration/whole_bitfield_write_not_declared` | `alps_decode_pinnacle`, `alps_decode_rushmore`, `alps_decode_buttons_v3` |
| Field-write argument extent | `compile/source_write_declaration/specialized_debug_parameter_origin_not_resolved` | `crng_fast_key_erasure`, `chacha_block_generic`, `chacha_permute` |
| Loops with no static bound | `load/normalized_nanosecond_reload_range_lost`; `` `BPF program is too large. Processed 1000001 insn` ``; `load/constant_round_count_not_followed_in_pointer_loop` | `time arithmetic (map-backed operands)`, `blake2s_compress_ssse3` |
| Dynamic dispatch / assembly callee | `compile/mc_lowering/c_abi_direction_flag_not_bound` (machine dependency `preempt_schedule`); `load/assembly_low_byte_pointer_arithmetic`: `` `R1 32-bit pointer arithmetic prohibited` `` | `preempt_schedule_thunk`; `__memcpy`, `memcpy_orig` |

The lock, allocation/free, interrupt-state and sequenced-state sections have no
row here: no rejected-context record in the census names a lock chain, an
allocator or an EFLAGS save/restore as its first stage, which is consistent
with those sections' 0 admitted closures — they are untested rather than
failed.
