# Admission prerequisite for twenty frequently executed kernel functions

Question: can the current compiler supply JIT cycle comparisons for the twenty
most frequent functions in the retained canonical native trace?

Setup: rank `/workspaces/canonical/20261006-2d3e88d9f/canonical-executed.tsv`
by recorded function-entry events, then compile exactly those twenty named
canonical bodies using the saved LLVM 18.1.3 passes. Offer all seven emitted
standalone objects to the canonical stock `2d3e88d9f` guest in real KVM. No
whole-image batch, new native profiling run, native callee replacement or entry
execution. The original trace has 107,384 events over 1,012 functions and zero
reported dropped/overrun events. Frequency is workload-specific; it is not
measured CPU time.

Result: **7/20 compile, 0/20 complete loads, 0/20 named own-body admissions,
0 executed timing comparisons**. Twelve fail assembly lowering and
`kmem_cache_alloc_noprof` fails LLVM opcode 22. All seven emitted objects stop
at unresolved real callee bodies before the verifier is invoked. The requested
twenty-function cycle comparison remains blocked on compilation and complete
linking; recording native-only timings would not supply the missing JIT costs.

| Function | Native trace entries | BPF instructions / first obstacle |
|---|---:|---|
| `vm_normal_page` | 4,597 | 43; unresolved `print_bad_page_map` |
| `next_uptodate_folio` | 4,324 | 160; unresolved `folio_wake_bit` |
| `folio_remove_rmap_ptes` | 4,318 | 66; unresolved `mod_node_page_state` |
| `_raw_spin_unlock` | 4,270 | CPU storage binding |
| `__tlb_remove_folio_pages_size` | 4,240 | 61; unresolved `get_free_pages_noprof` |
| `_raw_spin_unlock_irqrestore` | 4,201 | STI lowering |
| `_raw_spin_lock_irqsave` | 4,196 | CLI lowering |
| `folio_mark_accessed` | 4,025 | CPU storage binding |
| `set_pte_range` | 4,022 | 115; unresolved `folio_add_new_anon_rmap` |
| `folio_add_file_rmap_ptes` | 4,008 | 100; unresolved `mod_node_page_state` |
| `_raw_spin_lock` | 3,734 | CPU storage binding |
| `___slab_alloc` | 2,381 | CLI lowering |
| `slab_alloc_node` | 2,066 | CPU storage binding |
| `alloc_from_pcs` | 2,066 | CPU storage binding |
| `__pte_offset_map` | 1,259 | CPU storage binding |
| `free_to_partial_list` | 1,163 | OR8mi lowering |
| `kmem_cache_alloc_noprof` | 1,089 | LLVM unimplemented opcode 22 |
| `slab_free` | 1,087 | 68; unresolved `free_to_pcs` |
| `free_to_pcs` | 1,087 | CPU storage binding |
| `mod_node_page_state` | 1,086 | CPU storage binding |

What it teaches: the functions covering 59,219 (55.1%) of this trace's entries
are memory management, allocation and locking; instruction count alone cannot
predict their performance while their executable closures are unavailable.
The [hex-conversion control](../code-quality/README.md) remains an actual scalar
code-quality measurement, with a different and explicitly narrower scope.
This prototype reports compiler/load evidence and does not fix WK failures.

Raw: `results/proto-hot-twenty-admission-20261010/`, compressed profile selection,
rows, boundary data, compiler logs, and `kvm/0.tar.gz` / serial. Full retained
native trace remains at its canonical path and was not copied.

```sh
python3 archive/experiments/proto/archive/performance/hot-twenty-admission/run.py \
  --compiler .build/wk-whole-kernel/20261010T001808Z \
  --inventory results/wk-20261010T001808Z/functions.tsv.gz \
  --boundaries .build/proto-core-verifier-size/boundaries \
  --out results/proto-hot-twenty-repeat
```
