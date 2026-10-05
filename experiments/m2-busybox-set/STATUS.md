# BusyBox end-to-end measurement

**Canonical cohort:** 1,031 matching-image executed functions, 109,968 traced calls; Linux `f696333e3`, LLVM 18.1.3. [Function table](canonical-executed.tsv), [persistent inputs](canonical.json): `/workspaces/canonical/20261004-f696333e3/`. The original image and IR remain pinned there; each unified round records its actual guest and compiler inputs.

<!-- UNIFIED_ROUND_BEGIN -->
**End-to-end running: not yet measured.** Stock-load checkpoint only.

| First end-to-end stage | Leading failure classes | Functions |
| --- | --- | ---: |
| resolve | missing_extern_function_btf (549); missing_extern_variable_btf (158); extern_btf_type_mismatch (4) | 711 |
| codegen | <inline asm>:1:2: error: invalid register/token name (40); call_argument_limit (29); native_entry_stack_arguments (23); … | 205 |
| load | typed_container_offset (42); native_readonly_access (5); btf_argument_type_incomplete (4); … | 67 |
| entry | native_btf_function_count_0 (18); native_argument_count (16); native_parameter_type (4); … | 40 |
| lower | opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11112.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11120.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
| Pending substitution | Stock loaded; not yet substituted | 6 |

| Blocking callee | Roots affected | Form class |
| --- | ---: | --- |
| bpf_ebpfos_component_fault | 546 | missing_extern_function_btf |
| __fentry__ | 3 | missing_extern_function_btf |
| bpf_ebpfos_effect_atomic_and8 | 1 | native_kfunc_permission |
| bpf_ebpfos_effect_time_real_ts64 | 1 | native_kfunc_permission |

Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-unified-typed-load-20261005/report/import-hubs.tsv`.

Native kfunc permission rejections: 2 load cases.

Stock-load checkpoint `46662a6d0f20`; raw `results/m2-unified-typed-load-20261005/report`. No completed KVM BusyBox oracle. Stock loads measured; substitution and execution are unmeasured.

Compared with `results/m2-unified-export-open-20261005/r-current/report`: compiler candidates 784 → 784 (gained 0, lost 0); running not comparable; execution unmeasured in at least one report. Changed known first outcomes 784; roots pending comparison 0; raw `results/m2-unified-typed-load-20261005/report/changes.tsv`.

Python restoration snapshot: 0/82 deleted paths present. Presence does not establish product use; raw `results/m2-unified-typed-load-20261005/report/python/restored.tsv`.
Full classes and per-function outcomes: `results/m2-unified-typed-load-20261005/report/summary.json`, `results/m2-unified-typed-load-20261005/report/end-to-end.tsv`.
Arena compat provides isolation, not verification.
<!-- UNIFIED_ROUND_END -->

Works: all 784 exact typed-export objects loaded once in pinned four-vCPU KVM: six stock loads, 711 BTF-resolution failures, 67 verifier rejections. Compiled stays 784; admission was previously unknown, so no admission delta is claimed. Six await substitution. Resolve-stage/import-hub reporting, 31 tests and full-table assertions pass; raw `results/m2-unified-typed-load-20261005/`.

Next: align the compiler/runtime fault interface (missing `bpf_ebpfos_component_fault` blocks 546 roots), then load/publish all accepted objects together and run the BusyBox oracle. Later compiler landings are queued. Running and its delta remain unmeasured. [Python findings](PRODUCT-PYTHON.md).
