# One refusal family split by mechanism

Family: `math between <type> pointer and register with unbounded min value`. Definitions: 1121. Each definition is counted once, by the state of the operand the verifier refused.

| Mechanism | Operation | Pointer class | Definitions | Examples |
|---|---|---|---:|---|
| signed minimum dropped | add | (any) | 333 | x86_pmu_stop; intel_pmu_enable_event_ext; bts_buffer_setup_aux |
| other scalar | add | percpu_untrusted_ptr_or_null_ | 294 | perf_trace_workqueue_execute_start; irq_matrix_assign_system; perf_trace_softirq |
| unknown word | add | (any) | 112 | strcasecmp; ds_update_cea; pt_config_buffer |
| unknown word | sub | (any) | 111 | alloc_pmd_page; __set_pages_p; dma_alloc_pages |
| unknown word | add | percpu_untrusted_ptr_or_null_ | 104 | bdev_count_inflight_rw; perf_trace_sched_process_wait; irq_matrix_alloc |
| state-not-printed | op2f | (any) | 64 | task_clear_jobctl_trapping; work_busy; bpf_selem_link_map |
| other scalar | add | (any) | 39 | __bpf_dynptr_read; bpf_fd_array_map_lookup_elem; flush_buffer |
| unknown word | add | percpu_ptr_ | 24 | switch_hrtimer_base; acpi_processor_osc; cpu_init_exception_handling |
| other scalar | op2f | (any) | 8 | inode_insert5; ilookup; ilookup5_nowait |
| state-not-printed | op5f | (any) | 8 | xas_find_marked; xas_find_conflict; xas_find |
| state-not-printed | add | (any) | 6 | init_hybrid_pmu; early_ioremap_init; insn_get_addr_ref |
| signed minimum dropped | add | percpu_ptr_ | 6 | reevaluate_vector; __common_interrupt; x86_perf_event_set_period |
| other scalar | add | percpu_ptr_ | 2 | bts_event_add; intel_bts_interrupt |
| signed minimum dropped | add | percpu_untrusted_ptr_or_null_ | 2 | __srcu_read_unlock; tcp_oow_rate_limited |
| unknown word | op5f | (any) | 2 | trace_pid_list_is_set; ring_buffer_discard_commit |
| other scalar | sub | (any) | 2 | bpf_prog_pack_free; ext4_journalled_zero_new_buffers |
| unknown word | op2f | (any) | 2 | find_inode_rcu; find_inode_by_ino_rcu |
| state-not-printed | sub | (any) | 1 | free_percpu |
| other scalar | op5f | (any) | 1 | vrealloc_node_align_noprof |

The two mechanisms this table separates are refused by the same test but need
different repairs:

- **signed minimum dropped (333, add).** A signed shift right then a left shift
  (`r2 s>>= 6; r2 <<= 3`, the `PERF_METRICS` index in x86_pmu_stop) loses
  `smin`: `__scalar64_min_max_lsh` sets `smin = S64_MIN` for every shift other
  than the `<<32` case, and the left operand's `smin` is not carried forward.
  The value is a non-negative index; the verifier only stopped tracking it.
- **unknown word (240 add, 111 sub).** The scalar is the result of a full
  64-bit load (`r6 = *(u64 *)(percpu + off)` → `scalar()`), i.e. an unnamed
  word read out of kernel memory, and the next instruction adds it to the
  per-cpu base. `check_reg_sane_offset_scalar` requires a finite `smin` for
  every pointer type.
- **other scalar, percpu (294).** `r0 = *(u64 *)(percpu + off)` then
  `r6 += r1` where r1 is a `percpu_untrusted_ptr_or_null_`: the same shape with
  the word kept as a distinct register.

No repair is in this table; it is the split that decides which one to write.

## What skipping offset tracking guarantees (fix 4)

An untrusted pointer's loads are already probe reads. In `check_mem_access`
the address-word/untrusted branch sets `insn_aux_data[insn_idx].probe_load`
when the offset is not a linked-image constant (verifier.c:10234), and
`fixups.c:970` turns that instruction into `BPF_PROBE_MEM`, whose faulting
access yields zero. The guarantee is therefore exactly this: **the access does
not fault**. An offset the verifier no longer tracks is not proven to stay
inside its object, so it can land on another mapped object and read that
object's bytes without faulting; the load then returns those bytes rather than
zero. What the JIT fixup rules out is an unmapped-address fault, not a read of
the wrong object — the source's own invariant is what says the offset names the
object the native function meant (option B). Trusted pointers keep their
`check_reg_sane_offset_scalar`/`_ptr` checks unchanged, and a write through an
untrusted pointer stays a plain store, exactly as Native's was.

Corrected 2026-11-18 after the six-hour audit: this file previously said an
untracked offset "cannot make the load read a different object". That is
stronger than the mechanism proves; the verified tier is reported with the
"does not fault" guarantee.

## Measured split of the unbounded-min family, twelve batches

892 rows in census `raw/verified-census-20261117T122029Z` batches 000-011
(an earlier pass counted 1,121 over ten batches including `*=`; this count is
by retained diagnostic text).

By the pointer named in the refusal:

| Rows | Pointer | Covered by |
|---:|---|---|
| 327 | `percpu_untrusted_ptr_or_null_` and friends | fix 4 (`PTR_UNTRUSTED` early return) |
| 189 | `untrusted_ptr_` / `untrusted_ptr_or_null_` | fix 4 |
| 108 | `trusted_ptr_` | none |
| 108 | `mem_or_null` | none |
| 70 | `rdonly_*mem*` | none |
| 57 | `percpu_ptr_` (trusted per-cpu) | none |
| 23 | `ptr_` / `ptr_or_null_` | none |
| 6 | `map_value` | none |
| 3 | `fp` | none |

By the failing opcode: `0f` (`rX += rY`) 771, `1f` (`rX -= rY`) 108,
`2f` (`rX *= rY`) 10, `5f` (`rX &= rY`) 3.

The 10 multiplication rows show the third shape: `ilookup` computes
`7: (2f) r3 *= r6` where `r3` is `untrusted_ptr_super_block` - the lowering
multiplies a pointer as if it were an integer in a hash. Same category as
`struct fd`: the pointer type exists only in source syntax.

## The trusted half is the real remaining relaxation

375 rows are a *trusted* pointer taking a scalar offset whose `smin` is
`S64_MIN`. `check_reg_sane_offset_scalar` refuses `smin == S64_MIN` because
an unknown-sign offset could leave the object. The honest fix is in
`scalar_min_max_sub`/`add`: a difference of two kernel words keeps the
difference arm of the range instead of collapsing to `S64_MIN`, so a later
`scalar += pointer` has a bound.

**Measured refutation of the precision route (16:32 UTC):** of the 376
trusted rows, the failing `+=`/`-=` prints a bound for either operand on
only 8; 337 print none, so the scalar is fully `scalar()` - not a range
that Z3 failed to tighten, but one with no information at all. Two sampled
shapes confirm it: `sysfs_kf_read` has `R8=scalar(smax=4094,umin=1)` yet
`smin` still `S64_MIN` (the one shape a 32->64 or sign deduction could
explain, 8 rows at most), while `pidfs_add_pid` and the 183 `<<=` rows
have a genuinely unbounded scalar.

So a `smin` tightening moves at most 8 rows. The real mechanism for the
trusted half is the same one fix 4 used for untrusted pointers: the offset
is a word the source read out of kernel memory, and its loads already carry
a fault fixup - but for a *trusted* pointer the verifier must also keep the
object bound, so the relaxation is a different, less obvious one. It stays
open, with the 8-row precision route explicitly not worth taking.

## Counted again over 15 batches (17:15 UTC)

The family is 1,079 rows at 15 of 17 batches, by pointer name in the
refusal:

| Pointer named | Rows | Covered by |
|---|---:|---|
| `percpu_untrusted_ptr_or_null_` + `percpu_untrusted_ptr_` | 417 | fix 4 (+ fix 7 for the type) |
| `trusted_ptr_` | 116 | **open** |
| `untrusted_ptr_` | 111 | fix 4 |
| `untrusted_ptr_or_null_` | 110 | fix 4 |
| `mem_or_null` | 72 | **open** |
| `rdonly_mem` | 56 | **open** |
| `mem` | 55 | **open** |
| `percpu_ptr_` | 38 | **open** |
| `ptr_` / `ptr_or_null_` | 20 | **open** |

So 638 of 1,079 are the untrusted shape fix 4 already answers; 441 are
trusted pointers and stay open. The open part needs a rule that keeps the
object bound while permitting an unknown-sign word - not the 8-row
precision fix.
