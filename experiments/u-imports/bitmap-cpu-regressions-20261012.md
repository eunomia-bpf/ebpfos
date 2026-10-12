# Source cursor masks recover ten focused bitmap admissions

The completed WK `210138Z` baseline loses sixteen own-body admissions.
Fourteen remaining CPU-scan regressions are checked here, after the earlier
`llc_count_cores` repair. **Ten original bodies newly admit in a paired KVM
check; thirteen of fourteen admit after the rule.** All real source callees
and generated read helpers remain. Full loads improve **2 to 12 of 14**;
these are focused results, **next containing WK measurement pending**.

The compiler already proves that filtering a word with all-ones shifted by
the cursor makes its least set bit at least the cursor. Adding one advances
it. A low-bit cursor mask must preserve that sum. The earlier rule required
seven retained bits for every machine word. It now uses LLVM's known zero
bits of the **filtered word**: AND 255 limits the next cursor to eight, which
AND 15 preserves. AND 7 would wrap eight to zero and remains refused. An
unrestricted 64-bit word still needs a mask retaining 64. The source zero exit
and unsigned backedge limit remain required; the iteration condition is
redundant, including when the word changes between visits. No source effect,
exit, bound, pointer contract, kernel rule or verifier budget changes.

| Focused original | Before / after own-body admission |
| --- | --- |
| `percpu_is_read_locked`, `srcu_readers_active` | Reject / admit |
| `ring_buffer_overruns`, `ring_buffer_entries` | Reject / admit |
| `bpf_prog_get_stats`, `bpf_map_sum_elem_count` | Reject / admit |
| `zone_reclaimable_pages`, `mnt_get_count`, `mnt_get_writers` | Reject / admit |
| `hybrid_set_capacity_of_cpus` | Reject / admit; real `hybrid_set_cpu_capacity` still rejects scalar memory, so the complete load fails |
| `get_total_entries`, `cppc_perf_ctrs_in_pcc` | Admit / admit with the earlier bitmap rule already present |
| `bp_constraints_is_locked` | Own body admits in both; fixing its real `percpu_is_read_locked` callee makes the complete load admit |
| `dma_get_required_mask` | Not checked in both: its actual `dma_direct_get_required_mask` callee reaches 8,193 jumps; no gain claimed |

**Fifteen host controls pass**, retaining the volatile source effect and
refusing wrapping, wrong-direction, signed-exit, missing-zero-proof and
reintroduced-low-bit cases. The narrowed-cursor C control executes in KVM:
**2,048/2,048** ordered traces and five unchanged packet guards match a
separate native Linux guest, including every eight-bit mask and eight high-word
patterns. Expected traces are also checked independently. Original kernel
functions are load-only; native CPU counters, mount state, tracing state and
zone reclaim do not execute. Annotations **0 added / 1 total**.

Paired products differ only in `cttz.so`. LLVM 18.1.3, four CPUs / 1 GiB;
fixture-free L1 **35c68d729**, image `1d1d9af62b94`, BTF `ed0d10932447`;
separate native image `b068d04e3e74`. This is a same-image compiler pair,
not an isolated attribution for WK's older 3fde image/context delta.
Canonical IR is read in place, selecting only fourteen originals and four
real callees. WK's completed prepared file has retired; the failed path lookup
is recorded before selecting the canonical source. No whole-image batch or
canonical IR/BTF/image copy ran. `lcm`'s unmeasured call context remains to
classify, and the DMA complexity regression remains open.

Raw: `results/u-bitmap-cpu-regressions-20261012/`, compressed exact source,
frozen relative compiler dependencies, both products, real linked callees,
all 28 full verifier logs and both execution guests.
[55-row extract](bitmap-cpu-regressions-20261012.csv). WK alone accepts
full-image movement; `235356Z` began before this new cursor-mask patch.
