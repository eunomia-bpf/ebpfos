# Matching-library image: completed compiler checkpoint

The compiler phase of `results/wk-20261011T175901Z/` has joined every terminal row: **17,638/20,965 original bodies emitted**, plus **440/516 auxiliary bodies**. Relative to the completed `wk-20261011T145603Z` compiler table, **13 originals gain compilation and none loses it**. Own-body admission and closure-complete for this run remain pending; the last completed full result is 17,625 compiled / 2,978 own-body admitted / 2,753 closure-complete. This checkpoint is host compilation evidence, not a KVM admission or boot result. Test entries are never executed.

Raw readback: `results/wk-20261011T175901Z/compiler-delta/`. The adjacent [CSV](wk-20261011T175901Z-compiler-delta.csv) contains 395 data rows, 46,672 bytes: named before/after causes, the complete cause-only ranking, source dependency counts, the top 25 overlapping blocker ranks, changed artifacts and actual compile-cache operations. `readback.json.gz`, `changed-originals.json.gz`, both saved identities, `control.py.gz` and `observer-clock.json.gz` retain the executed readback and its inputs. The original compressed compiler table, frozen source graph and terminal compiler logs remain in the parent run.

## Named compilation delta

All 13 gains previously stopped at `assembly: typed CPU/context storage binding required`:

`__ftrace_trace_stack`, `__lapic_update_tsc_freq`, `acpi_processor_get_throttling_ptc`, `acpi_processor_set_throttling_ptc`, `amd_fill_cpuid4_info`, `bpf_event_output`, `bpf_get_stack_raw_tp`, `bpf_get_stackid_raw_tp`, `bpf_perf_event_output`, `bpf_perf_event_output_raw_tp`, `bpf_perf_event_output_tp`, `bpf_try_get_buffers`, `trace_event_buffer_lock_reserve`.

CPU/context first failures fall **117→102 (−15)**. Two removed stops still fail compilation: `__const_udelay` now requires `MUL32r` semantics or a KOperation; `hlt_play_dead` now requires the `VERWm` memory lowering. Those cause counts rise 0→1 and 6→7 respectively. Every other original compiler-cause count is unchanged; original failures reconcile **3,340→3,327**. The leading cause-only rows are unresolved indirect targets 2,189, inline assembly TRAP 306, inline assembly STAC 150, and CPU/context binding 102. The CSV explicitly displays **codegen: unimplemented opcode 0** outside the observed failure partition; unsupported LLVM opcode remains a separate observed row of 7. Idiom combinations are not causal rank keys.

## Real dependency obligations

Of the 13 newly emitted originals, **12 still reach uncompiled source bodies**; only `amd_fill_cpuid4_info` has a complete recorded source graph. That graph result does not establish loaded-ELF readiness, own-body admission or closure-complete. Globally, **12,527 compiled originals reach uncompiled source bodies**, versus 12,517 in the previous compiler checkpoint (+10). Dependency-not-compiled is a source-obligation count, separate from the 3,327 first compiler failures; these counts cannot be summed into a rejection partition.

| Uncompiled callee or unavailable binding | Compiled originals blocked | Recorded first barrier |
|---|---:|---|
| `_copy_from_user` | 12302 | inline assembly STAC |
| `copy_from_kernel_nofault` | 12277 | unbound incoming ABI register 8 |
| `__ebpfos_bound_apic_call_read` | 12275 | unavailable body or binding |
| `__ebpfos_bound_apic_call_write` | 12274 | unavailable body or binding |
| `__mod_zone_page_state` | 12271 | CPU/context storage binding |

These overlapping counts use compiled original roots and the frozen original-plus-auxiliary source graph. An independent reverse-edge traversal reproduced all top 25 counts. The full verifier rejection partition and its ranks in STATUS still describe the previous completed run. The live load stage requires actual compiled callee bodies as global subprograms and attributes successes/failures to their named bodies; it uses no placeholders.

## Measurement boundary and checks

Canonical original IR (`d391012a6ba4…`) and source BTF (`2148e80a7b61…`) match the previous run. Compiler artifacts changed: `bindings.so`, `driver`, `field-tool`, `kop-bindings.so`, `linker`, `loader`, `loop-counts.so`, `types.so`, `units`; verifier image/full descriptor BTF also changed. This is a descriptive compiler/image-context comparison, with no isolated compiler-rule or kernel-effect attribution. The matching L1 image is `2cb639d4f871…`, full descriptor BTF `f1a04c508003…`, and actual loader `34ab875dc7d3…`; configuration delta is zero and limits remain unchanged. [The handoff analysis/CSV](wk-20261011T175901Z-start.md) records the actual matching-library field-authority setter.

All **21,481 terminal compiler lookups executed, zero reused** in the changed descriptor/compiler context. The controller's checkpoint clock is **2,309.117477825843 seconds (38.49 minutes)** through setup and compiler aggregation, before preparation, KVM, reporting and audit; it is not isolated pass time or an incremental speedup. The saved-output observer took **5.534899676218629 seconds**, with zero compiler/KVM calls. The later [P9 lowering context repair](wk-20261011T175901Z-lowering-context.md) is not credited to this frozen run's compiler timing.

The observer joined original names against the frozen original inventory, reconciled both compiled counts and every normalized cause, reparsed **all 3,403 original-plus-auxiliary failed compiler logs** (nonzero, nontransient returns), and checked exact recorded stages/diagnostics. Every emitted row has a positive named instruction count and an actual compressed object and unit. Publication verification checks the CSV against raw readback, STATUS limits, links and the sole live watcher; its executed recipe/log are compressed alongside the readback. The initial retention selector mistakenly included four old diagnostic stock cohorts; the actual failed recipe/return remain in `publication-verification.initial.{py,log}.gz`. The corrected check uses canonical timestamped full-run names and `diagnostic=false`: exactly two completed full raw roots (`115921`, `145603`), while this third run is active. No raw directories or active load objects/units are retired by this checkpoint publication.
